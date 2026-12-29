// Test-only interposer. Capture one raw row from an isolated CPU replay.
#include "llama.h"
#include <cstdio>
#include <cstdlib>
#include <dlfcn.h>

extern "C" float * llama_get_logits_ith(llama_context * ctx, int32_t index) {
    static const auto get = reinterpret_cast<decltype(&llama_get_logits_ith)>(
        dlsym(RTLD_NEXT, "llama_get_logits_ith"));
    static const char * path = std::getenv("SAGE_TRACE_ROW_PATH");
    static const char * target = std::getenv("SAGE_TRACE_ROW_INDEX");
    static long next = 0;
    if (!get) std::abort();
    float * row = get(ctx, index);
    if (row && path && target && next++ == std::strtol(target, nullptr, 10)) {
        const auto * vocab = llama_model_get_vocab(llama_get_model(ctx));
        const auto count = static_cast<size_t>(llama_vocab_n_tokens(vocab));
        std::FILE * file = std::fopen(path, "wb");
        if (!file) std::abort();
        const auto written = std::fwrite(row, sizeof(float), count, file);
        if (std::fclose(file) != 0 || written != count) std::abort();
    }
    return row;
}
