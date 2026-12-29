#include <cstdio>
#include <cstring>

static bool sage_matches(const char * rev) {
    if (!rev) return false;
    const size_t n = std::strlen(rev);
    return n >= 8 && n <= std::strlen(SAGE_LLAMA_REV) &&
        std::strncmp(rev, SAGE_LLAMA_REV, n) == 0;
}

static bool sage_matching_revision() {
    // This revision exports a version from llama and a commit from GGML.
    const char * version = llama_version();
    if (sage_matches(ggml_commit()) && version &&
        (std::strcmp(version, "1.2.0-dev") == 0 || std::strcmp(version, "1.2.0") == 0)) return true;
    std::fprintf(stderr, "Sage requires llama.cpp %s, found llama %s and GGML %s\n",
                 SAGE_LLAMA_REV, version ? version : "(null)", ggml_commit());
    return false;
}
