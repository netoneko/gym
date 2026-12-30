#include "llama.h"
#include "ggml-backend.h"
#include "ggml-cpu.h"
#include "revision.h"

#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <limits>
#include <memory>

extern "C" int sage_backend_init() noexcept {
    try {
        if (!sage_matching_revision()) return -1;
        llama_backend_init();
        return 0;
    } catch (...) {
        return -1;
    }
}

namespace {
constexpr int32_t shim_error = std::numeric_limits<int32_t>::min();

using pool_ptr = std::unique_ptr<ggml_threadpool, decltype(&ggml_threadpool_free)>;

struct residual {
    char name[32]{};
    std::vector<float> row;
    bool seen = false;
};

struct session {
    bool capture = false;
    size_t blocks = 0;
    std::array<residual, 8> states;

    // Members are destroyed in reverse order. The context borrows both pools.
    pool_ptr pool{nullptr, nullptr};
    pool_ptr batch_pool{nullptr, nullptr};
    std::unique_ptr<llama_context, decltype(&llama_free)> ctx{nullptr, llama_free};
    std::unique_ptr<llama_batch_ext, decltype(&llama_batch_ext_free)> batch{nullptr, llama_batch_ext_free};
};

// Values inside the feed-forward part, after the gate: one per neuron.
constexpr const char * neuron_prefix = "ffn_swiglu-";

int32_t feed_forward_width(const llama_model * model) {
    char arch[64], key[128], value[32];
    if (llama_model_meta_val_str(model, "general.architecture", arch, sizeof(arch)) <= 0) return 0;
    std::snprintf(key, sizeof(key), "%s.feed_forward_length", arch);
    if (llama_model_meta_val_str(model, key, value, sizeof(value)) <= 0) return 0;
    return std::atoi(value);
}

bool read_residual(ggml_tensor * tensor, bool ask, void * data) noexcept {
    auto & s = *static_cast<session *>(data);
    if (!s.capture || (std::strncmp(tensor->name, "l_out-", 6) != 0 &&
                       std::strncmp(tensor->name, neuron_prefix, std::strlen(neuron_prefix)) != 0)) return false;
    for (size_t i = 0; i < s.blocks; ++i) {
        auto & state = s.states[i];
        if (std::strcmp(tensor->name, state.name) != 0) continue;
        if (ask) return true;
        state.seen = false;
        if (tensor->type == GGML_TYPE_F32 && ggml_is_contiguous(tensor) &&
            tensor->ne[0] == static_cast<int64_t>(state.row.size()) &&
            tensor->ne[1] > 0 && tensor->ne[2] == 1 && tensor->ne[3] == 1) {
            // Single sequence, in token order. If there are several microbatches
            // in this decode, each overwrites the row left by the previous one.
            ggml_backend_tensor_get(tensor, state.row.data(),
                                    (tensor->ne[1] - 1) * tensor->nb[1],
                                    state.row.size() * sizeof(float));
            state.seen = true;
        }
        return true;
    }
    return false;
}
}

extern "C" llama_model * sage_model_load(const char * path, int32_t gpu_layers) noexcept {
    try {
        auto params = llama_model_default_params();
        params.n_gpu_layers = gpu_layers;
        std::unique_ptr<llama_model, decltype(&llama_model_free)> model(
            llama_model_load_from_file(path, params), llama_model_free);
        if (!model || llama_model_has_encoder(model.get()) || !llama_model_has_decoder(model.get())) {
            return nullptr;
        }
        return model.release();
    } catch (...) {
        return nullptr;
    }
}

extern "C" void sage_model_free(llama_model * model) noexcept {
    try { llama_model_free(model); } catch (...) {}
}

extern "C" int32_t sage_vocab_size(const llama_model * model) noexcept {
    try {
        const auto * vocab = llama_model_get_vocab(model);
        return vocab ? llama_vocab_n_tokens(vocab) : 0;
    } catch (...) {
        return 0;
    }
}

extern "C" int32_t sage_tokenize(const llama_model * model, const char * text, int32_t len,
                                  int32_t * tokens, int32_t cap, int32_t add, int32_t special) noexcept {
    try {
        return llama_tokenize(llama_model_get_vocab(model), text, len, tokens, cap, add != 0, special != 0);
    } catch (...) {
        return shim_error;
    }
}

extern "C" int32_t sage_detokenize(const llama_model * model, const int32_t * tokens, int32_t len,
                                    char * text, int32_t cap, int32_t remove, int32_t special) noexcept {
    try {
        return llama_detokenize(llama_model_get_vocab(model), tokens, len, text, cap, remove != 0, special != 0);
    } catch (...) {
        return shim_error;
    }
}

extern "C" int32_t sage_is_eog(const llama_model * model, int32_t token) noexcept {
    try {
        return llama_vocab_is_eog(llama_model_get_vocab(model), token) ? 1 : 0;
    } catch (...) {
        return shim_error;
    }
}

extern "C" session * sage_session_new(llama_model * model, uint32_t ctx, uint32_t batch, uint32_t ubatch,
                                      int32_t threads, int32_t batch_threads, int32_t flash,
                                      const uint32_t * blocks, size_t n_blocks, bool neurons) noexcept {
    try {
        auto result = std::make_unique<session>();
        auto params = llama_context_default_params();
        params.n_ctx = ctx;
        params.n_batch = batch;
        params.n_ubatch = ubatch;
        params.n_threads = threads;
        params.n_threads_batch = batch_threads;
        params.n_outputs_max = params.n_outputs_max_per_seq = 1;
        params.swa_full = false;
        params.flash_attn_type = static_cast<llama_flash_attn_type>(flash);
        if (n_blocks > result->states.size()) return nullptr;
        if (n_blocks) {
            const auto width = neurons ? feed_forward_width(model) : llama_model_n_embd(model);
            if (width <= 0) return nullptr;
            for (size_t i = 0; i < n_blocks; ++i) {
                if (blocks[i] >= static_cast<uint32_t>(llama_model_n_layer(model))) return nullptr;
                auto & state = result->states[i];
                std::snprintf(state.name, sizeof(state.name), "%s%u", neurons ? neuron_prefix : "l_out-", blocks[i]);
                state.row.resize(width);
            }
            result->blocks = n_blocks;
            params.cb_eval = read_residual;
            params.cb_eval_user_data = result.get();
        }
        result->ctx.reset(llama_init_from_model(model, params));
        if (!result->ctx || !llama_get_memory(result->ctx.get())) return nullptr;
        result->batch.reset(llama_batch_ext_init(result->ctx.get()));
        if (!result->batch) return nullptr;

        auto * cpu = ggml_backend_dev_by_type(GGML_BACKEND_DEVICE_TYPE_CPU);
        if (!cpu) return nullptr;
        auto * reg = ggml_backend_dev_backend_reg(cpu);
        if (!reg) return nullptr;
        auto create_pool = reinterpret_cast<decltype(&ggml_threadpool_new)>(
            ggml_backend_reg_get_proc_address(reg, "ggml_threadpool_new"));
        auto free_pool = reinterpret_cast<decltype(&ggml_threadpool_free)>(
            ggml_backend_reg_get_proc_address(reg, "ggml_threadpool_free"));
        if (!create_pool || !free_pool) return nullptr;

        auto compute = ggml_threadpool_params_default(threads);
        if (threads != batch_threads) {
            auto prefill = ggml_threadpool_params_default(batch_threads);
            result->batch_pool = pool_ptr(create_pool(&prefill), free_pool);
            if (!result->batch_pool) return nullptr;
            compute.paused = true;
        }
        result->pool = pool_ptr(create_pool(&compute), free_pool);
        if (!result->pool) return nullptr;
        llama_attach_threadpool(result->ctx.get(), result->pool.get(), result->batch_pool.get());
        return result.release();
    } catch (...) {
        return nullptr;
    }
}

extern "C" void sage_session_free(session * s) noexcept {
    try { llama_synchronize(s->ctx.get()); } catch (...) {}
    try { delete s; } catch (...) {}
}

extern "C" uint32_t sage_batch_size(const session * s) noexcept {
    try { return llama_n_batch(s->ctx.get()); } catch (...) { return 0; }
}

extern "C" int32_t sage_decode(session * s, const int32_t * tokens, int32_t len,
                               int32_t position, float * logits, int32_t vocab_size, bool capture) noexcept {
    try {
        auto * batch = s->batch.get();
        auto * ctx = s->ctx.get();
        llama_batch_ext_clear(batch);
        for (int32_t i = 0; i < len; ++i) {
            const llama_pos pos = position + i;
            if (llama_batch_ext_add_token(batch, 0, tokens[i]) < 0 ||
                !llama_batch_ext_set_pos(batch, i, &pos)) return shim_error;
        }
        if (logits && !llama_batch_ext_set_output_logits(batch, len - 1, true)) return shim_error;
        s->capture = capture && s->blocks;
        if (s->capture) {
            for (size_t i = 0; i < s->blocks; ++i) s->states[i].seen = false;
        }
        const int32_t status = llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch);
        s->capture = false;
        if (status != 0) return status;
        if (logits) {
            const auto * row = llama_get_logits_ith(ctx, -1);
            if (!row) return shim_error;
            std::copy_n(row, vocab_size, logits);
        }
        return 0;
    } catch (...) {
        return shim_error;
    }
}

extern "C" size_t sage_state_size(session * s) noexcept {
    try {
        llama_synchronize(s->ctx.get());
        return llama_state_get_size(s->ctx.get());
    } catch (...) {
        return 0;
    }
}

extern "C" size_t sage_state_save(session * s, uint8_t * bytes, size_t size) noexcept {
    try { return llama_state_get_data(s->ctx.get(), bytes, size); } catch (...) { return 0; }
}

extern "C" size_t sage_state_restore(session * s, const uint8_t * bytes, size_t size) noexcept {
    try { return llama_state_set_data(s->ctx.get(), bytes, size); } catch (...) { return 0; }
}

extern "C" const float * sage_residual(const session * s, size_t index, size_t * width) noexcept {
    if (index >= s->blocks || !s->states[index].seen) return nullptr;
    const auto & row = s->states[index].row;
    *width = row.size();
    return row.data();
}

extern "C" bool sage_reset(session * s) noexcept {
    try {
        llama_synchronize(s->ctx.get());
        llama_memory_clear(llama_get_memory(s->ctx.get()), true);
        return true;
    } catch (...) {
        return false;
    }
}
