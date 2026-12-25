// pin MASK cmd...: set this thread's CPU affinity to hex MASK, then exec cmd (threads inherit it).
#define _GNU_SOURCE
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: pin HEXMASK cmd...\n"); return 2; }
    unsigned long m = strtoul(argv[1], 0, 16);
    cpu_set_t s; CPU_ZERO(&s);
    for (int i = 0; i < 64; i++) if (m >> i & 1) CPU_SET(i, &s);
    if (sched_setaffinity(0, sizeof s, &s)) { perror("sched_setaffinity"); return 1; }
    cpu_set_t g; sched_getaffinity(0, sizeof g, &g);
    fprintf(stderr, "pin: mask %lx, %d cpus\n", m, CPU_COUNT(&g));
    execvp(argv[2], argv + 2); perror("execvp"); return 127;
}
