fn main() {
    #[cfg(feature = "probe")]
    {
        println!("cargo:rerun-if-env-changed=LLAMA_DIR");
        println!("cargo:rerun-if-env-changed=LLAMA_LIB");
        let root =
            std::path::PathBuf::from(std::env::var("LLAMA_DIR").unwrap_or("../llama.cpp".into()));
        let lib = std::env::var("LLAMA_LIB")
            .unwrap_or_else(|_| root.join("build/bin").display().to_string());
        println!("cargo:rerun-if-changed=src/probe.c");
        for dir in ["include", "ggml/include"] {
            println!("cargo:rerun-if-changed={}", root.join(dir).display());
        }
        cc::Build::new()
            .file("src/probe.c")
            .include(root.join("include"))
            .include(root.join("ggml/include"))
            .compile("gym_probe");
        println!("cargo:rustc-link-search=native={lib}");
        println!("cargo:rustc-link-lib=llama");
        println!("cargo:rustc-link-lib=ggml-base");
        println!("cargo:rustc-link-lib=ggml");
    }
}
