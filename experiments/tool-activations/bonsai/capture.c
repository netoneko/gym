// Last-row states of a llama.cpp model, and the effect of adding a vector to one of them.
//   capture MODEL cap WATCH < prompts > states
//   capture MODEL steer WATCH LAYER DELTAS GENERATE < prompts > results
//   capture MODEL points WATCH < sequences > states
// sequences: records of `u32 n, n token ids, u32 m, m ascending lengths`: the states of the last token of each of these prefixes, as cap writes
// them, from one pass over the ids. prompts: records of `u32 length, bytes`. WATCH: comma-separated token ids whose logits are reported.
// The prompt runs without its last token first, so every hook of the second pass has one row.
// points also reads CAPTURE_CTX (4096; up to 16384) and CAPTURE_SITES, a comma-separated list of the hooks to write (all of them).
// steer: each prompt restarts from the saved state for every F32 row of DELTAS, which is added to l_out-LAYER of the last
// token. GENERATE > 0: then at most so many greedy tokens, `</think>` forced after them, and the logits that follow it.
#include "llama.h"
#include "ggml-backend.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static struct { int armed, steer, count; const float *delta; char site[32]; float *row; int width; } cap;
static int watch[16], n_watch;
static const char *sites;

static bool wanted(const char *name) {
    size_t n = strlen(name);
    for (const char *p = sites; p && *p; p = strchr(p, ',') ? strchr(p, ',') + 1 : NULL)
        if (!strncmp(p, name, n) && (p[n] == ',' || !p[n])) return true;
    return !sites;
}

static void put(const void *p, size_t n) { if (fwrite(p, 1, n, stdout) != n) exit(9); }
static void put32(int32_t v) { put(&v, 4); }

static bool hook(struct ggml_tensor *t, bool ask, void *user) {
    (void) user;
    if (ask) {
        // the linear layers use the name attn_output for an inner tensor; every fourth layer is full attention
        if (!cap.armed || t->type != GGML_TYPE_F32) return false;
        if (cap.steer) return cap.delta && !strcmp(t->name, cap.site);
        if (sites) return wanted(t->name);
        return !strncmp(t->name, "l_out-", 6) || !strncmp(t->name, "ffn_out-", 8) || !strncmp(t->name, "attn_residual-", 14) ||
               (!strncmp(t->name, "attn_output-", 12) && atoi(t->name + 12) % 4 == 3) || !strncmp(t->name, "linear_attn_out-", 16) || !strcmp(t->name, "result_norm");
    }
    if (ggml_nelements(t) != cap.width) { fprintf(stderr, "%s has %ld values\n", t->name, (long) ggml_nelements(t)); exit(8); }
    ggml_backend_tensor_get(t, cap.row, 0, cap.width * 4);
    if (cap.steer) {
        for (int i = 0; i < cap.width; ++i) cap.row[i] += cap.delta[i];
        ggml_backend_tensor_set(t, cap.row, 0, cap.width * 4);
    } else {
        char name[32] = {0}; strncpy(name, t->name, 31);
        put(name, 32); put(cap.row, cap.width * 4);
    }
    cap.count++;
    return true;
}

static struct llama_context *ctx;
static struct llama_batch_ext *batch;
static const struct llama_vocab *vocab;
static int n_vocab;

static const float *run(const llama_token *ids, int n, llama_pos pos, bool armed) {
    const float *out = NULL;
    for (int i = 0; i < n; i += 512) {
        int m = n - i < 512 ? n - i : 512;
        llama_batch_ext_clear(batch);
        for (int j = 0; j < m; ++j, ++pos)
            if (llama_batch_ext_add_token(batch, 0, ids[i + j]) < 0 || !llama_batch_ext_set_pos(batch, j, &pos)) exit(5);
        if (!llama_batch_ext_set_output_logits(batch, m - 1, true)) exit(5);
        cap.armed = armed;
        if (llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch)) { fprintf(stderr, "decode failed\n"); exit(6); }
        out = llama_get_logits_ith(ctx, -1);
        cap.armed = 0;
    }
    if (!out) exit(6);
    return out;
}

static int best(const float *l) { int b = 0; for (int i = 1; i < n_vocab; ++i) if (l[i] > l[b]) b = i; return b; }

// watched logits, then the five best tokens with theirs
static void report(const float *l) {
    for (int i = 0; i < n_watch; ++i) put(&l[watch[i]], 4);
    int top[5]; int n = 0;
    for (int i = 0; i < n_vocab; ++i) {
        int j = n < 5 ? n++ : 5;
        for (; j > 0 && l[i] > l[top[j - 1]]; --j) if (j < 5) top[j] = top[j - 1];
        if (j < 5) top[j] = i;
    }
    for (int i = 0; i < 5; ++i) { put32(top[i]); put(&l[top[i]], 4); }
}

int main(int argc, char **argv) {
    if (argc < 4) return 2;
    cap.steer = !strcmp(argv[2], "steer");
    for (char *p = strtok(argv[3], ","); p && n_watch < 16; p = strtok(NULL, ",")) watch[n_watch++] = atoi(p);
    const char *close_think = "\n</think>\n\n";
    llama_backend_init();
    struct llama_model_params mp = llama_model_default_params();
    mp.n_gpu_layers = getenv("CAPTURE_CPU") ? 0 : 99;
    mp.load_mode = llama_load_mode_from_str("none");
    struct llama_model *m = llama_model_load_from_file(argv[1], mp);
    if (!m) return 3;
    cap.width = llama_model_n_embd(m); cap.row = malloc(cap.width * 4);
    vocab = llama_model_get_vocab(m); n_vocab = llama_vocab_n_tokens(vocab);
    struct llama_context_params cp = llama_context_default_params();
    int n_ctx = getenv("CAPTURE_CTX") ? atoi(getenv("CAPTURE_CTX")) : 4096;
    if (n_ctx < 512 || n_ctx > 16384) return 2;
    sites = getenv("CAPTURE_SITES");
    cp.n_ctx = n_ctx; cp.n_batch = cp.n_ubatch = 512; cp.n_threads = cp.n_threads_batch = 6;
    cp.cb_eval = hook;
    ctx = llama_init_from_model(m, cp);
    if (!ctx) return 4;
    batch = llama_batch_ext_init(ctx);

    float *deltas = NULL; int trials = 0, generate = 0;
    if (cap.steer) {
        snprintf(cap.site, sizeof cap.site, "l_out-%s", argv[4]); generate = atoi(argv[6]);
        FILE *f = fopen(argv[5], "rb"); fseek(f, 0, SEEK_END); long size = ftell(f); rewind(f);
        deltas = malloc(size); if (fread(deltas, 1, size, f) != (size_t) size) return 5;
        trials = size / 4 / cap.width;
    }
    static llama_token ids[16384], end[16];
    int n_end = llama_tokenize(vocab, close_think, strlen(close_think), end, 16, false, true);
    put32(cap.width); put32(n_watch); put32(trials); put32(generate);
    uint32_t len;
    for (int k = 0; !strcmp(argv[2], "points") && fread(&len, 4, 1, stdin) == 1; ++k) {
        static uint32_t at[512]; uint32_t m; int done = 0;
        if (len < 2 || len > (uint32_t) n_ctx || fread(ids, 4, len, stdin) != len || fread(&m, 4, 1, stdin) != 1 || m > 512 || fread(at, 4, m, stdin) != m) return 5;
        for (uint32_t i = 0; i < len; ++i) if (ids[i] < 0 || ids[i] >= n_vocab) return 5;
        llama_memory_clear(llama_get_memory(ctx), true);
        for (uint32_t i = 0; i < m; ++i) {
            int n = at[i];
            if (n <= done || n > (int) len) return 5;
            if (n - 1 > done) run(ids + done, n - 1 - done, done, false);
            put32(n); put32(ids[n - 1]);
            cap.count = 0;
            const float *l = run(ids + n - 1, 1, n - 1, true);
            put32(-cap.count);
            report(l);
            done = n;
        }
        fflush(stdout);
        fprintf(stderr, "sequence %d: %u tokens, %u points\n", k, len, m);
    }
    for (int k = 0; strcmp(argv[2], "points") && fread(&len, 4, 1, stdin) == 1; ++k) {
        char *text = malloc(len);
        if (fread(text, 1, len, stdin) != len) return 5;
        int n = llama_tokenize(vocab, text, len, ids, 4000, false, true);
        free(text);
        if (n < 2) return 5;
        llama_memory_clear(llama_get_memory(ctx), true);
        run(ids, n - 1, 0, false);
        put32(n); put32(ids[n - 1]);
        if (!cap.steer) {
            cap.count = 0;
            const float *l = run(ids + n - 1, 1, n - 1, true);
            put32(-cap.count); // ends the hooks
            report(l);
        } else {
            size_t size = llama_state_seq_get_size(ctx, 0);
            uint8_t *state = malloc(size);
            if (llama_state_seq_get_data(ctx, state, size, 0) != size) return 7;
            for (int t = 0; t < trials; ++t) {
                llama_memory_clear(llama_get_memory(ctx), true);
                if (llama_state_seq_set_data(ctx, state, size, 0) != size) return 7;
                cap.delta = deltas + (size_t) t * cap.width; cap.count = 0;
                const float *l = run(ids + n - 1, 1, n - 1, true);
                if (cap.count != 1) { fprintf(stderr, "steered %d times\n", cap.count); return 7; }
                report(l);
                if (generate) {
                    llama_token out[256]; int used = 0; llama_pos pos = n;
                    while (used < generate) {
                        llama_token id = best(l);
                        if (id == end[1] || llama_vocab_is_eog(vocab, id)) break;
                        out[used++] = id;
                        l = run(&id, 1, pos++, false);
                    }
                    report(run(end, n_end, pos, false));
                    put32(used); put(out, used * 4);
                }
            }
            free(state);
        }
        fflush(stdout);
        fprintf(stderr, "prompt %d: %d tokens\n", k, n);
    }
    put32(-1);
    llama_free(ctx); llama_model_free(m);
    return 0;
}
