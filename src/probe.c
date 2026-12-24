#include "llama.h"
#include "ggml-backend.h"
#include <string.h>
#include <stdlib.h>

// Keep by-value llama structs on the C side of the ABI.
typedef void (*emit_fn)(const char *, const float *, size_t);
struct capture { emit_fn emit; int count; };

static bool capture(struct ggml_tensor *t, bool ask, void *data) {
    if (ask) {
        return t->type == GGML_TYPE_F32 && ggml_is_contiguous(t) &&
            (!strncmp(t->name, "l_out-", 6) || !strncmp(t->name, "ffn_out-", 8) ||
             !strncmp(t->name, "attn_residual-", 14));
    }
    struct capture *cap = data;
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
    struct capture cap = {emit, 0};
    struct llama_context_params cp = llama_context_default_params();
    cp.n_ctx = cp.n_batch = cp.n_ubatch = 512;
    cp.n_threads = cp.n_threads_batch = 4;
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
                while (i < n && llama_batch_ext_add_token(batch, 0, tokens[i]) >= 0) i++;
                rc = i == n && llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch) == 0 ? cap.count : -4;
                llama_batch_ext_free(batch);
            }
        }
        llama_free(ctx);
    }
    llama_model_free(m);
    llama_backend_free();
    return rc;
}
