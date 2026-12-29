#include "llama.h"
#include "ggml-backend.h"
#include <string.h>
#include <stdlib.h>

// Keep by-value llama structs on the C side of the ABI.
typedef void (*emit_fn)(const char *, const float *, size_t);
struct capture { emit_fn emit; int count; bool tools; };

static bool capture(struct ggml_tensor *t, bool ask, void *data) {
    struct capture *cap = data;
    if (ask) {
        return t->type == GGML_TYPE_F32 && ggml_is_contiguous(t) &&
            (!strncmp(t->name, "l_out-", 6) || !strncmp(t->name, "ffn_out-", 8) ||
             !strncmp(t->name, "attn_residual-", 14) ||
             (cap->tools && (!strncmp(t->name, "kqv_out-", 8) ||
                             !strncmp(t->name, "ffn_inp-", 8))));
    }
    size_t bytes = t->ne[0] * sizeof(float);
    float *row = malloc(bytes);
    if (!row) return false;
    ggml_backend_tensor_get(t, row, ggml_nbytes(t) - bytes, bytes);
    cap->emit(t->name, row, t->ne[0]);
    cap->count++;
    free(row);
    return true;
}

int gym_probe(const char *path, const char *prompt, emit_fn emit) {
    llama_backend_init();
    struct llama_model_params mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    struct llama_model *m = llama_model_load_from_file(path, mp);
    if (!m) { llama_backend_free(); return -1; }
    struct capture cap = {emit, 0, getenv("GYM_PROBE_TOOLS") != NULL};
    struct llama_context_params cp = llama_context_default_params();
    cp.n_ctx = cp.n_batch = cp.n_ubatch = 512;
    cp.n_threads = cp.n_threads_batch = cap.tools ? 2 : 4;
    if (cap.tools) cp.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_DISABLED;
    cp.cb_eval = capture;
    cp.cb_eval_user_data = &cap;
    struct llama_context *ctx = llama_init_from_model(m, cp);
    int rc = -2;
    if (ctx) {
        llama_token tokens[512];
        int n = llama_tokenize(llama_model_get_vocab(m), prompt, strlen(prompt), tokens, 512, true, true);
        rc = -3;
        if (n > 0 && n <= 512) {
            struct llama_batch_ext *batch = llama_batch_ext_init(ctx);
            if (batch) {
                int i = 0;
                for (; i < n; ++i) {
                    llama_pos pos = i;
                    if (llama_batch_ext_add_token(batch, 0, tokens[i]) < 0 ||
                        !llama_batch_ext_set_pos(batch, i, &pos)) break;
                }
                if (i == n && llama_batch_ext_set_output_logits(batch, n-1, true) &&
                    llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch) == 0) {
                    rc = cap.count;
                    if (cap.tools) {
                        const float *logits = llama_get_logits_ith(ctx, -1);
                        int best = 0;
                        rc = -5;
                        const int vocab = llama_vocab_n_tokens(llama_model_get_vocab(m));
                        if (logits && vocab > 9) {
                            for (int j = 1; j < vocab; ++j)
                                if (logits[j] > logits[best]) best = j;
                            const float stats[] = {n, tokens[n-1], best, logits[9], logits[2]};
                            emit("probe_stats", stats, sizeof(stats)/sizeof(stats[0]));
                            rc = cap.count;
                        }
                    }
                } else {
                    rc = -4;
                }
                llama_batch_ext_free(batch);
            }
        }
        llama_free(ctx);
    }
    llama_model_free(m);
    llama_backend_free();
    return rc;
}

// Single-session experiment. Mutate only the last prompt row at the chosen layer.
// A route callback sees the unmodified row and returns the delta to add (or NULL),
// so routing and steering share one prompt pass.
typedef const float *(*route_fn)(void *, const float *);
struct session {
    struct llama_model *model;
    struct llama_context *ctx;
    float *row;
    float *scratch;
    const float *delta;
    route_fn route;
    void *user;
    int width;
    bool captured;
};

static bool steer(struct ggml_tensor *t, bool ask, void *data) {
    struct session *s = data;
    if (ask) return !s->captured && strcmp(t->name, "l_out-12") == 0;
    if (t->type != GGML_TYPE_F32 || !ggml_is_contiguous(t) || t->ne[0] != s->width)
        return false;
    size_t len = s->width * sizeof(float);
    size_t off = ggml_nbytes(t) - len;
    ggml_backend_tensor_get(t, s->row, off, len);
    const float *delta = s->route ? s->route(s->user, s->row) : s->delta;
    if (delta) {
        for (int i = 0; i < s->width; ++i) s->scratch[i] = s->row[i] + delta[i];
        ggml_backend_tensor_set(t, s->scratch, off, len);
    }
    s->captured = true;
    return true;
}

void gym_close(struct session *s) {
    if (s->ctx) llama_free(s->ctx);
    if (s->model) llama_model_free(s->model);
    free(s->scratch);
    free(s);
    llama_backend_free();
}

static struct session *open_session(const char *path, int width, int threads, int batch_threads, bool tools) {
    struct session *s = calloc(1, sizeof(*s));
    if (!s) return NULL;
    llama_backend_init();
    struct llama_model_params mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    s->model = llama_model_load_from_file(path, mp);
    if (!s->model || llama_model_n_embd(s->model) != width) goto fail;
    s->width = width;
    s->scratch = malloc(width * sizeof(float));
    if (!s->scratch) goto fail;
    struct llama_context_params cp = llama_context_default_params();
    cp.n_ctx = cp.n_batch = cp.n_ubatch = 512;
    cp.n_threads = threads;
    cp.n_threads_batch = batch_threads;
    if (tools) cp.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_DISABLED;
    cp.cb_eval = steer;
    cp.cb_eval_user_data = s;
    s->ctx = llama_init_from_model(s->model, cp);
    if (s->ctx) return s;
fail:
    gym_close(s);
    return NULL;
}

struct session *gym_open(const char *path, int width, int threads, int batch_threads) {
    return open_session(path, width, threads, batch_threads, false);
}

int gym_infer(struct session *s, const char *prompt, float *row,
              const float *delta, route_fn route, void *user, char *out, int capacity) {
    const struct llama_vocab *v = llama_model_get_vocab(s->model);
    llama_token ids[448];
    int n = llama_tokenize(v, prompt, strlen(prompt), ids, 448, true, true);
    if (n <= 0 || n > 448) return -1;
    llama_memory_clear(llama_get_memory(s->ctx), true);
    s->captured = false;
    s->row = row;
    s->delta = delta;
    s->route = route;
    s->user = user;
    struct llama_batch_ext *b = llama_batch_ext_init(s->ctx);
    if (!b) return -2;
    int result = -3, used = 0; llama_pos pos = 0;
    for (int step = 0; step < 64; ++step) {
        llama_batch_ext_clear(b);
        for (int i = 0; i < n; ++i)
            {
                if (llama_batch_ext_add_token(b, 0, ids[i]) < 0 ||
                    !llama_batch_ext_set_pos(b, i, &pos)) goto done;
                ++pos;
            }
        if (!llama_batch_ext_set_output_logits(b, n-1, true)) goto done;
        if (llama_process(s->ctx, LLAMA_PROCESS_TYPE_DECODE, b) || !s->captured) goto done;
        if (!out) { result = 0; break; }
        const float *logits = llama_get_logits_ith(s->ctx, -1);
        if (!logits) goto done;
        int best = 0;
        for (int i = 1; i < llama_vocab_n_tokens(v); ++i)
            if (logits[i] > logits[best]) best = i;
        if (llama_vocab_is_eog(v, best)) { result = step; break; }
        int size = llama_token_to_piece(v, best, out+used, capacity-used-1, 0, false);
        if (size < 0) goto done;
        used += size;
        out[used] = 0;
        if (memchr(out, '\n', used)) { result = step+1; break; }
        n = 1;
        ids[0] = best;
        if (step == 63) result = 64;
    }
done:
    llama_batch_ext_free(b);
    s->delta = NULL;
    s->route = NULL;
    s->user = NULL;
    s->row = NULL;
    return result;
}

// Replay the same prefix with each delta. gym_infer resets the KV cache
// and clears its borrowed pointers on each invocation.
int gym_probe_gaps(const char *path, const char *prompt, int width,
                   const float *deltas, size_t trials, float *logits_out) {
    struct session *s = open_session(path, width, 4, 4, true);
    if (!s) return -1;
    float *row = malloc((size_t)width * sizeof(float));
    int rc = -2;
    if (!row || llama_vocab_n_tokens(llama_model_get_vocab(s->model)) <= 9) goto done;
    for (size_t i = 0; i < trials; ++i) {
        if (gym_infer(s, prompt, row, deltas + i*(size_t)width, NULL, NULL, NULL, 0))
            goto done;
        const float *logits = llama_get_logits_ith(s->ctx, -1);
        if (!logits) goto done;
        logits_out[2*i] = logits[9];
        logits_out[2*i+1] = logits[2];
    }
    rc = 0;
done:
    free(row);
    gym_close(s);
    return rc;
}

// Stock inference microbenchmark. No evaluation callback or steering.
#include <time.h>
static double seconds(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

int gym_backend(const char *path) {
    return ggml_backend_load(path) != NULL;
}

int gym_speed(const char *path, int threads, int batch_threads, double *metrics) {
    double start = seconds();
    llama_backend_init();
    struct llama_model_params mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    struct llama_model *m = llama_model_load_from_file(path, mp);
    if (!m) { llama_backend_free(); return -1; }
    metrics[0] = seconds() - start;
    struct llama_context_params cp = llama_context_default_params();
    cp.n_ctx = cp.n_batch = cp.n_ubatch = 512;
    cp.n_threads = threads;
    cp.n_threads_batch = batch_threads;
    struct llama_context *ctx = llama_init_from_model(m, cp);
    int rc = -2;
    if (!ctx) goto done;
    metrics[1] = seconds() - start - metrics[0];
    struct llama_batch_ext *batch = llama_batch_ext_init(ctx);
    if (!batch) goto done;
    const struct llama_vocab *vocab = llama_model_get_vocab(m);
    for (int run = 0; run < 4; run++) {
        llama_memory_clear(llama_get_memory(ctx), true);
        llama_pos pos = 0;
        int token = 42;
        start = seconds();
        for (int step = 0; step <= 32; step++) {
            llama_batch_ext_clear(batch);
            int count = step == 0 ? 128 : 1;
            for (int i = 0; i < count; i++, pos++) {
                if (llama_batch_ext_add_token(batch, 0, step ? token : 42 + i) < 0 ||
                    !llama_batch_ext_set_pos(batch, i, &pos)) goto cleanup;
            }
            if (!llama_batch_ext_set_output_logits(batch, count - 1, true) ||
                llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch)) goto cleanup;
            const float *logits = llama_get_logits_ith(ctx, -1);
            if (!logits) goto cleanup;
            token = 0;
            for (int j = 1; j < llama_vocab_n_tokens(vocab); j++)
                if (logits[j] > logits[token]) token = j;
            if (step == 0) {
                metrics[2 + 2*run] = seconds() - start;
                start = seconds();
            }
        }
        metrics[3 + 2*run] = seconds() - start;
    }
    rc = 0;
cleanup:
    llama_batch_ext_free(batch);
done:
    if (ctx) llama_free(ctx);
    llama_model_free(m);
    llama_backend_free();
    return rc;
}

struct gym_inference {
    struct llama_model *model;
    struct llama_context *ctx;
    struct llama_batch_ext *batch;
    llama_pos pos;
};

void gym_inference_close(struct gym_inference *s) {
    if (s->batch) llama_batch_ext_free(s->batch);
    if (s->ctx) llama_free(s->ctx);
    if (s->model) llama_model_free(s->model);
    free(s);
    llama_backend_free();
}

struct gym_inference *gym_inference_open(const char *path) {
    struct gym_inference *s = calloc(1, sizeof(*s));
    if (!s) return NULL;
    llama_backend_init();
    struct llama_model_params mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    s->model = llama_model_load_from_file(path, mp);
    if (!s->model) {
        gym_inference_close(s);
        return NULL;
    }
    return s;
}

bool gym_inference_init(struct gym_inference *s, int threads, int context) {
    struct llama_context_params cp = llama_context_default_params();
    cp.n_ctx = cp.n_batch = cp.n_ubatch = context;
    cp.n_threads = cp.n_threads_batch = threads;
    cp.type_k = cp.type_v = GGML_TYPE_F16;
    s->ctx = llama_init_from_model(s->model, cp);
    if (!s->ctx) return false;
    s->batch = llama_batch_ext_init(s->ctx);
    return s->batch != NULL;
}

void gym_inference_reset(struct gym_inference *s) {
    llama_memory_clear(llama_get_memory(s->ctx), true);
    s->pos = 0;
}

int gym_inference_vocab(const struct gym_inference *s) {
    return llama_vocab_n_tokens(llama_model_get_vocab(s->model));
}

int gym_inference_tokenize(const struct gym_inference *s, const char *text, int len, int32_t *ids, int cap) {
    return llama_tokenize(llama_model_get_vocab(s->model), text, len, ids, cap, true, false);
}

int gym_inference_piece(const struct gym_inference *s, int32_t token, char *buf, int len) {
    return llama_token_to_piece(llama_model_get_vocab(s->model), token, buf, len, 0, false);
}

const float *gym_inference_forward(struct gym_inference *s, const int32_t *tokens, int n) {
    llama_batch_ext_clear(s->batch);
    for (int i = 0; i < n; ++i, ++s->pos) {
        if (llama_batch_ext_add_token(s->batch, 0, tokens[i]) < 0 ||
            !llama_batch_ext_set_pos(s->batch, i, &s->pos)) return NULL;
    }
    if (!llama_batch_ext_set_output_logits(s->batch, n - 1, true) ||
        llama_process(s->ctx, LLAMA_PROCESS_TYPE_DECODE, s->batch)) return NULL;
    return llama_get_logits_ith(s->ctx, -1);
}
