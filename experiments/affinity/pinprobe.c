// pinprobe: each OpenMP thread spins ~2 s, sampling sched_getcpu(); prints, per thread, its affinity
// mask (sched_getaffinity) and the CPUs it was seen on. Run with and without GOMP_CPU_AFFINITY.
#define _GNU_SOURCE
#include <omp.h>
#include <sched.h>
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
int main(void) {
    static int seen[64][64];
    static unsigned long mask[64];
    int n = 0;
    #pragma omp parallel
    {
        int me = omp_get_thread_num();
        #pragma omp single
        n = omp_get_num_threads();
        if (getenv("SELFPIN")) {  // each thread pins itself to CPU me+1, without libgomp
            cpu_set_t p; CPU_ZERO(&p); CPU_SET(me + 1, &p);
            if (sched_setaffinity(0, sizeof p, &p) != 0) perror("sched_setaffinity");
        }
        cpu_set_t s; CPU_ZERO(&s);
        if (sched_getaffinity(0, sizeof s, &s) == 0)
            for (int c = 0; c < 64; c++) if (CPU_ISSET(c, &s)) mask[me] |= 1UL << c;
        double end = now() + 2.0;
        volatile unsigned long x = 0;
        while (now() < end) {
            for (int i = 0; i < 20000; i++) x += i;
            int c = sched_getcpu();
            if (c >= 0 && c < 64) seen[me][c]++;
        }
    }
    for (int t = 0; t < n; t++) {
        printf("thread %2d mask=0x%03lx seen:", t, mask[t]);
        for (int c = 0; c < 64; c++) if (seen[t][c]) printf(" cpu%d=%d", c, seen[t][c]);
        printf("\n");
    }
    return 0;
}
