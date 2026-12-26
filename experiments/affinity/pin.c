// pin MASK CMD [ARGS]: set this process's CPU mask (hex), then exec CMD; threads it creates inherit the mask.
#define _GNU_SOURCE
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: pin MASK CMD [ARGS]\n"); return 2; }
    unsigned long m = strtoul(argv[1], 0, 16);
    cpu_set_t s; CPU_ZERO(&s);
    for (int c = 0; c < 64; c++) if (m >> c & 1) CPU_SET(c, &s);
    if (sched_setaffinity(0, sizeof s, &s) != 0) { perror("sched_setaffinity"); return 1; }
    execvp(argv[2], argv + 2);
    perror("execvp");
    return 127;
}
