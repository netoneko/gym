// Effective core clock without OS help: a dependent add chain retires about one
// add per cycle, so adds per second approximates GHz on Zen. Runs THREADS copies
// at once (default 1) and prints each copy's estimate. Same binary on Akuma and
// Linux:  gcc -O2 -static -pthread -o clock experiments/clock.c
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define ITERS 2000000000L

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static void *chain(void *arg) {
    double *ghz = arg;
    unsigned long x = 0;
    double t = now();
    for (long i = 0; i < ITERS; i++) __asm__ volatile("add $1, %0" : "+r"(x));
    *ghz = ITERS / (now() - t) / 1e9;
    return NULL;
}

int main(int argc, char **argv) {
    int n = argc > 1 ? atoi(argv[1]) : 1;
    if (n < 1 || n > 256) return 2;
    pthread_t *tid = calloc(n, sizeof *tid);
    double *ghz = calloc(n, sizeof *ghz);
    for (int i = 0; i < n; i++) pthread_create(&tid[i], NULL, chain, &ghz[i]);
    double sum = 0, lo = 1e9, hi = 0;
    for (int i = 0; i < n; i++) {
        pthread_join(tid[i], NULL);
        sum += ghz[i];
        lo = ghz[i] < lo ? ghz[i] : lo;
        hi = ghz[i] > hi ? ghz[i] : hi;
    }
    printf("threads=%d mean_ghz=%.3f min=%.3f max=%.3f\n", n, sum / n, lo, hi);
    return 0;
}
