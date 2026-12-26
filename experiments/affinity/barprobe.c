// barprobe: barrier round-trip cost without OpenMP.
// Usage: barprobe MODE CPU,CPU,...  [rounds] [work]
//   MODE: spin | futex | hybrid (spin 2000 then futex)
// Each thread pins itself to its CPU (sched_setaffinity on its own tid), then runs `rounds`
// rounds of: `work` iterations of arithmetic, then a sense-reversing barrier.
// Prints us per round, and for each thread how many rounds it saw sched_getcpu() != its CPU.
#define _GNU_SOURCE
#include <linux/futex.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
static int mode, n, cpus[16], rounds = 20000, work = 20000;
static _Atomic int count, gen;
static long wrong[16], sleeps[16];
static void fwait(_Atomic int *a, int v) { syscall(SYS_futex, a, FUTEX_WAIT_PRIVATE, v, 0, 0, 0); }
static void fwake(_Atomic int *a) { syscall(SYS_futex, a, FUTEX_WAKE_PRIVATE, 1 << 30, 0, 0, 0); }
static void barrier(int id) {
    int g = atomic_load(&gen);
    if (atomic_fetch_add(&count, 1) == n - 1) {
        atomic_store(&count, 0);
        atomic_store(&gen, g + 1);
        if (mode != 0) fwake(&gen);
        return;
    }
    int spins = mode == 0 ? -1 : mode == 1 ? 0 : 2000;
    for (int s = 0; atomic_load(&gen) == g; s++) {
        if (spins >= 0 && s >= spins) { sleeps[id]++; fwait(&gen, g); }
        else __builtin_ia32_pause();
    }
}
static pthread_barrier_t start;
static double t0, t1;
static void *run(void *p) {
    int id = (int)(intptr_t)p;
    cpu_set_t s; CPU_ZERO(&s); CPU_SET(cpus[id], &s);
    if (sched_setaffinity(0, sizeof s, &s)) perror("setaffinity");
    pthread_barrier_wait(&start);
    if (id == 0) t0 = now();
    volatile double x = 1.0;
    for (int r = 0; r < rounds; r++) {
        for (int i = 0; i < work; i++) x = x * 1.0000001 + 1e-9;
        if (sched_getcpu() != cpus[id]) wrong[id]++;
        barrier(id);
    }
    if (id == 0) t1 = now();
    return 0;
}
int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: barprobe spin|futex|hybrid CPU,CPU.. [rounds] [work]\n"); return 2; }
    mode = !strcmp(argv[1], "spin") ? 0 : !strcmp(argv[1], "futex") ? 1 : 2;
    char list[256]; snprintf(list, sizeof list, "%s", argv[2]);
    for (char *t = strtok(list, ","); t && n < 16; t = strtok(0, ",")) cpus[n++] = atoi(t);
    if (argc > 3) rounds = atoi(argv[3]);
    if (argc > 4) work = atoi(argv[4]);
    // Reference: the same work with no barrier, one thread.
    double a = now(); volatile double x = 1.0;
    for (int r = 0; r < 2000; r++) for (int i = 0; i < work; i++) x = x * 1.0000001 + 1e-9;
    double per_work = (now() - a) / 2000 * 1e6;
    pthread_barrier_init(&start, 0, n);
    pthread_t th[16];
    for (int i = 0; i < n; i++) pthread_create(&th[i], 0, run, (void *)(intptr_t)i);
    for (int i = 0; i < n; i++) pthread_join(th[i], 0);
    double per = (t1 - t0) / rounds * 1e6;
    printf("%-6s cpus=%s n=%d: %.2f us/round (work alone %.2f, barrier overhead %.2f us)  off-cpu:",
           argv[1], argv[2], n, per, per_work, per - per_work);
    for (int i = 0; i < n; i++) printf(" %ld", wrong[i]);
    printf("  sleeps:");
    for (int i = 0; i < n; i++) printf(" %ld", sleeps[i]);
    printf("\n");
    return 0;
}
