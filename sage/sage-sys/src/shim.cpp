#include "llama.h"
#include "ggml-backend.h"
#include "ggml-cpu.h"
#include "revision.h"

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <limits>
#include <memory>
#include <string>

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

struct tap {
    std::string name;
    std::vector<float> row;
    bool seen = false;
};

// A change to the last token's row, made after the row is computed and before
// anything reads it.
struct edit {
    size_t tap, start;
    bool scale;
    float factor;
    std::vector<float> values, before;
    bool applied = false;
};

struct session {
    bool capture = false;
    bool watched = false;
    std::vector<tap> taps;
    std::vector<edit> edits;
    // While set, every named node is described here and none is read.
    std::string * listing = nullptr;

    // Members are destroyed in reverse order. The context borrows both pools.
    pool_ptr pool{nullptr, nullptr};
    pool_ptr batch_pool{nullptr, nullptr};
    std::unique_ptr<llama_context, decltype(&llama_free)> ctx{nullptr, llama_free};
    std::unique_ptr<llama_batch_ext, decltype(&llama_batch_ext_free)> batch{nullptr, llama_batch_ext_free};
};

bool read_tap(ggml_tensor * tensor, bool ask, void * data) noexcept {
    auto & s = *static_cast<session *>(data);
    if (s.listing) {
        if (ask) {
            try {
                char line[256];
                std::snprintf(line, sizeof(line), "%s\t%s\t%d\t%lld,%lld,%lld,%lld\n", tensor->name,
                              ggml_type_name(tensor->type), ggml_is_contiguous(tensor) ? 1 : 0,
                              (long long) tensor->ne[0], (long long) tensor->ne[1],
                              (long long) tensor->ne[2], (long long) tensor->ne[3]);
                *s.listing += line;
            } catch (...) {}
        }
        return false;
    }
    if (!s.capture) return false;
    for (auto & tap : s.taps) {
        if (tap.name != tensor->name) continue;
        if (ask) return true;
        tap.seen = false;
        // One row of ne[0] values for each token, in token order. With several
        // microbatches in this decode, each overwrites the row left by the previous one.
        if (tensor->type == GGML_TYPE_F32 && ggml_is_contiguous(tensor) &&
            tensor->ne[0] > 0 && tensor->ne[1] > 0 && tensor->ne[2] == 1 && tensor->ne[3] == 1) {
            try { tap.row.resize(tensor->ne[0]); } catch (...) { return true; }
            ggml_backend_tensor_get(tensor, tap.row.data(), (tensor->ne[1] - 1) * tensor->nb[1],
                                    tap.row.size() * sizeof(float));
            tap.seen = true;
            const size_t index = &tap - s.taps.data();
            for (auto & e : s.edits) {
                if (e.tap != index || e.start + e.values.size() > tap.row.size()) continue;
                auto * at = tap.row.data() + e.start;
                std::copy_n(at, e.values.size(), e.before.data());
                for (size_t i = 0; i < e.values.size(); ++i) at[i] = e.scale ? at[i] * e.factor : e.values[i];
                ggml_backend_tensor_set(tensor, at, (tensor->ne[1] - 1) * tensor->nb[1] + e.start * sizeof(float),
                                        e.values.size() * sizeof(float));
                e.applied = true;
            }
        }
        return true;
    }
    return false;
}
}

extern "C" llama_model * sage_model_load(const char * path, int32_t gpu_layers, bool mapped) noexcept {
    try {
        auto params = llama_model_default_params();
        params.n_gpu_layers = gpu_layers;
        if (!mapped) params.load_mode = LLAMA_LOAD_MODE_NONE;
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
                                      const char * const * taps, size_t n_taps) noexcept {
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
        if (n_taps) {
            result->taps.resize(n_taps);
            for (size_t i = 0; i < n_taps; ++i) result->taps[i].name = taps[i];
            result->watched = true;
            params.cb_eval = read_tap;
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
        s->capture = capture && !s->taps.empty();
        if (s->capture) {
            for (auto & tap : s->taps) tap.seen = false;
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

extern "C" const float * sage_tap(const session * s, size_t index, size_t * width) noexcept {
    if (index >= s->taps.size() || !s->taps[index].seen) return nullptr;
    const auto & row = s->taps[index].row;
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

// Decodes the tokens and describes every node of the graph on the way: name, type,
// contiguous, shape. Returns the length needed; writes only what fits.
extern "C" size_t sage_describe(session * s, const int32_t * tokens, int32_t len, int32_t position,
                                char * text, size_t cap) noexcept {
    try {
        std::string lines;
        s->listing = &lines;
        const int32_t status = sage_decode(s, tokens, len, position, nullptr, 0, false);
        s->listing = nullptr;
        if (status != 0) return 0;
        std::copy_n(lines.data(), std::min(cap, lines.size()), text);
        return lines.size();
    } catch (...) {
        s->listing = nullptr;
        return 0;
    }
}

// Choose other values to read. Only for a session made with taps: the callback is
// fixed when the context is created.
extern "C" bool sage_set_taps(session * s, const char * const * taps, size_t n_taps) noexcept {
    try {
        if (!s->watched) return false;
        std::vector<tap> next(n_taps);
        for (size_t i = 0; i < n_taps; ++i) next[i].name = taps[i];
        s->taps = std::move(next);
        s->edits.clear();
        return true;
    } catch (...) {
        return false;
    }
}

extern "C" void sage_clear_edits(session * s) noexcept { s->edits.clear(); }

// With values, set them; without, multiply len values by factor.
extern "C" bool sage_add_edit(session * s, size_t tap, size_t start, const float * values, size_t len, float factor) noexcept {
    try {
        if (tap >= s->taps.size() || len == 0) return false;
        edit e{tap, start, values == nullptr, factor, std::vector<float>(len), std::vector<float>(len)};
        if (values) std::copy_n(values, len, e.values.data());
        s->edits.push_back(std::move(e));
        return true;
    } catch (...) {
        return false;
    }
}

// The values found before the change, or null if it was not made.
extern "C" const float * sage_edit_before(const session * s, size_t index) noexcept {
    if (index >= s->edits.size() || !s->edits[index].applied) return nullptr;
    return s->edits[index].before.data();
}
