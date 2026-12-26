// membw: (1) streaming read bandwidth, N threads pinned to CPUs from a list, each over its own 256 MiB;
// (2) single-thread random pointer chase over 1 GiB (TLB-miss bound: page-walk cost), ns per step.
// Usage: membw CPU[,CPU...]   e.g. membw 2,3,4,5
#define _GNU_SOURCE
#include <pthread.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <immintrin.h>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
static void pin(int c) { cpu_set_t s; CPU_ZERO(&s); CPU_SET(c, &s); sched_setaffinity(0, sizeof s, &s); }
#define PER (256u << 20)
static int cpus[16], n;
static pthread_barrier_t bar;
static double gbs[16];
static void *reader(void *p) {
    int i = (int)(intptr_t)p; pin(cpus[i]);
    __m256i *buf = aligned_alloc(64, PER); memset(buf, i + 1, PER);
    pthread_barrier_wait(&bar);
    __m256i acc = _mm256_setzero_si256(); size_t words = PER / 32; int reps = 8;
    double t0 = now();
    for (int r = 0; r < reps; r++)
        for (size_t w = 0; w < words; w += 4) {
            acc = _mm256_add_epi64(acc, _mm256_load_si256(buf + w));
            acc = _mm256_add_epi64(acc, _mm256_load_si256(buf + w + 1));
            acc = _mm256_add_epi64(acc, _mm256_load_si256(buf + w + 2));
            acc = _mm256_add_epi64(acc, _mm256_load_si256(buf + w + 3));
        }
    double t = now() - t0;
    volatile long sink = _mm256_extract_epi64(acc, 0); (void)sink;
    gbs[i] = (double)PER * reps / t / 1e9;
    free(buf);
    return 0;
}
static void file_read(const char *path, int cpu) {
    pin(cpu);
    int fd = open(path, O_RDONLY); struct stat st; if (fd < 0 || fstat(fd, &st)) { perror(path); return; }
    size_t len = st.st_size & ~(size_t)127;
    const __m256i *b = mmap(0, len, PROT_READ, MAP_PRIVATE, fd, 0);
    if (b == MAP_FAILED) { perror("mmap"); return; }
    __m256i acc = _mm256_setzero_si256();
    for (int pass = 0; pass < 3; pass++) {
        double t0 = now();
        for (size_t w = 0; w < len / 32; w += 4) {
            acc = _mm256_add_epi64(acc, _mm256_loadu_si256(b + w));
            acc = _mm256_add_epi64(acc, _mm256_loadu_si256(b + w + 1));
            acc = _mm256_add_epi64(acc, _mm256_loadu_si256(b + w + 2));
            acc = _mm256_add_epi64(acc, _mm256_loadu_si256(b + w + 3));
        }
        double t = now() - t0;
        printf("file mmap read pass %d on cpu%d: %.1f GB/s\n", pass, cpu, len / t / 1e9);
    }
    volatile long sink = _mm256_extract_epi64(acc, 0); (void)sink;
    munmap((void *)b, len); close(fd);
}
int main(int argc, char **argv) {
    if (argc > 2) { file_read(argv[2], atoi(argv[1])); return 0; }
    char *s = argc > 1 ? argv[1] : "0";
    for (char *t = strtok(s, ","); t && n < 16; t = strtok(0, ",")) cpus[n++] = atoi(t);
    pthread_barrier_init(&bar, 0, n);
    pthread_t th[16];
    for (int i = 0; i < n; i++) pthread_create(&th[i], 0, reader, (void *)(intptr_t)i);
    double tot = 0;
    for (int i = 0; i < n; i++) { pthread_join(th[i], 0); tot += gbs[i]; }
    printf("stream read, %d threads: %.1f GB/s total (", n, tot);
    for (int i = 0; i < n; i++) printf("%s%.1f", i ? " " : "", gbs[i]);
    printf(")\n");
    // Pointer chase: a random cyclic permutation of 1 GiB in 64-byte lines.
    pin(cpus[0]);
    size_t lines = (1u << 30) / 64;
    uint64_t *m = aligned_alloc(64, (size_t)1 << 30);
    uint32_t *perm = malloc(lines * 4);
    for (size_t i = 0; i < lines; i++) perm[i] = i;
    srand(1);
    for (size_t i = lines - 1; i > 0; i--) { size_t j = ((size_t)rand() * 65536 + rand()) % (i + 1); uint32_t x = perm[i]; perm[i] = perm[j]; perm[j] = x; }
    for (size_t i = 0; i < lines; i++) m[(size_t)perm[i] * 8] = (size_t)perm[(i + 1) % lines] * 8;
    free(perm);
    size_t p = 0, steps = 20000000;
    double t0 = now();
    for (size_t i = 0; i < steps; i++) p = m[p];
    double t = now() - t0;
    printf("pointer chase 1 GiB on cpu%d: %.1f ns/step (end %zu)\n", cpus[0], t / steps * 1e9, p);
    return 0;
}
