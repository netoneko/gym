use std::{
    env,
    path::{Path, PathBuf},
    process::Command,
};

const REV: &str = "a5c906e234dd896beff7882dd406ca8f42b6b5a9";

fn checked(command: &mut Command) {
    let status = command
        .status()
        .unwrap_or_else(|err| panic!("{command:?}: {err}"));
    assert!(status.success(), "{command:?} exited with {status}");
}

fn main() {
    for key in ["SAGE_LLAMA_DIR", "SAGE_LLAMA_LIB"] {
        println!("cargo:rerun-if-env-changed={key}");
    }
    println!("cargo:rerun-if-changed=src/shim.cpp");
    println!("cargo:rerun-if-changed=src/revision.h");
    let source = PathBuf::from(
        env::var_os("SAGE_LLAMA_DIR").expect("set SAGE_LLAMA_DIR to the pinned llama.cpp checkout"),
    )
    .canonicalize()
    .expect("SAGE_LLAMA_DIR must name an existing checkout");
    let git = || {
        let mut cmd = Command::new("git");
        cmd.env("GIT_OPTIONAL_LOCKS", "0").arg("-C").arg(&source);
        cmd
    };
    let head = git().args(["rev-parse", "HEAD"]).output().expect("run git");
    assert!(
        head.status.success() && String::from_utf8_lossy(&head.stdout).trim() == REV,
        "SAGE_LLAMA_DIR must be at {REV}, found {}",
        String::from_utf8_lossy(&head.stdout).trim()
    );
    for path in ["CMakeLists.txt", "cmake", "include", "src", "ggml"] {
        println!("cargo:rerun-if-changed={}", source.join(path).display());
    }
    let dot_git = source.join(".git");
    if dot_git.is_file() {
        println!("cargo:rerun-if-changed={}", dot_git.display());
    }
    let head_ref = git()
        .args(["symbolic-ref", "--quiet", "HEAD"])
        .output()
        .expect("read llama.cpp HEAD reference");
    let mut git_paths = vec!["HEAD", "packed-refs"];
    let head_ref = String::from_utf8_lossy(&head_ref.stdout);
    if !head_ref.trim().is_empty() {
        git_paths.push(head_ref.trim());
    }
    for path in git_paths {
        let resolved = git()
            .args(["rev-parse", "--path-format=absolute", "--git-path", path])
            .output()
            .expect("locate llama.cpp Git metadata");
        let resolved = String::from_utf8_lossy(&resolved.stdout);
        let resolved = Path::new(resolved.trim());
        if resolved.is_file() {
            println!("cargo:rerun-if-changed={}", resolved.display());
        }
    }
    assert!(
        git()
            .args([
                "diff",
                "HEAD",
                "--quiet",
                "--",
                "include",
                "ggml",
                "src",
                "cmake",
                "CMakeLists.txt"
            ])
            .status()
            .is_ok_and(|status| status.success()),
        "llama.cpp source or headers differ from pinned revision {REV}"
    );

    let out = PathBuf::from(env::var_os("OUT_DIR").expect("Cargo OUT_DIR"));
    let vulkan = cfg!(feature = "vulkan");
    let hip = cfg!(feature = "hip");
    assert!(
        !(vulkan && hip),
        "select only one GPU backend: vulkan or hip"
    );
    let external = env::var_os("SAGE_LLAMA_LIB");
    let prebuilt = external.is_some();
    let compiler = cc::Build::new().cpp(true).get_compiler();
    let lib = match external {
        Some(path) => PathBuf::from(path)
            .canonicalize()
            .expect("SAGE_LLAMA_LIB must name the finished build's shared library directory"),
        None => {
            let build = out.join("llama");
            let on_off = |enabled| if enabled { "ON" } else { "OFF" };
            let cc = cc::Build::new().get_compiler();
            let mut cmake = Command::new("cmake");
            cmake
                .env("GIT_OPTIONAL_LOCKS", "0")
                .arg("-S")
                .arg(&source)
                .arg("-B")
                .arg(&build);
            cmake.args([
                "-DCMAKE_BUILD_TYPE=Release",
                "-DCMAKE_POSITION_INDEPENDENT_CODE=ON",
                "-DLLAMA_BUILD_COMMON=OFF",
                "-DLLAMA_BUILD_TOOLS=OFF",
                "-DLLAMA_BUILD_TESTS=OFF",
                "-DLLAMA_BUILD_EXAMPLES=OFF",
                "-DLLAMA_BUILD_SERVER=OFF",
                "-DLLAMA_BUILD_APP=OFF",
                "-DLLAMA_BUILD_MTMD=OFF",
                "-DGGML_CPU=ON",
                "-DGGML_NATIVE=OFF",
                "-DGGML_OPENMP=OFF",
                "-DGGML_BACKEND_DL=OFF",
            ]);
            cmake.arg(format!("-DLLAMA_BUILD_COMMIT={REV}"));
            cmake.arg(format!("-DCMAKE_C_COMPILER={}", cc.path().display()));
            cmake.arg(format!(
                "-DCMAKE_CXX_COMPILER={}",
                compiler.path().display()
            ));
            cmake.arg(format!("-DGGML_VULKAN={}", on_off(vulkan)));
            cmake.arg(format!("-DGGML_HIP={}", on_off(hip)));
            cmake.arg(format!("-DBUILD_SHARED_LIBS={}", on_off(vulkan || hip)));
            checked(&mut cmake);
            checked(Command::new("cmake").arg("--build").arg(&build).args([
                "--target",
                "llama",
                "--parallel",
                "3",
            ]));
            build
        }
    };

    let shared = prebuilt || vulkan || hip;
    let lib = if shared && !prebuilt {
        lib.join("bin")
    } else {
        lib
    };
    if shared {
        check_shared(&source, &out, &lib, &compiler);
    }

    cc::Build::new()
        .cpp(true)
        .std("c++17")
        .include(source.join("include"))
        .include(source.join("ggml/include"))
        .define("SAGE_LLAMA_REV", Some(format!("\"{REV}\"").as_str()))
        .file("src/shim.cpp")
        .cpp_link_stdlib(None)
        .compile("sage_shim");

    if shared {
        println!("cargo:rustc-link-search=native={}", lib.display());
        for name in ["llama", "ggml", "ggml-base"] {
            println!("cargo:rustc-link-lib=dylib={name}");
        }
    } else {
        for dir in ["src", "ggml/src", "ggml/src/ggml-cpu"] {
            println!("cargo:rustc-link-search=native={}", lib.join(dir).display());
        }
        for name in ["llama", "ggml", "ggml-cpu", "ggml-base"] {
            println!("cargo:rustc-link-lib=static={name}");
        }
    }
    println!("cargo:rustc-link-lib=dylib=stdc++");
    for name in ["m", "dl", "pthread"] {
        println!("cargo:rustc-link-lib={name}");
    }
}

fn check_shared(source: &Path, out: &Path, lib: &Path, compiler: &cc::Tool) {
    for name in ["llama", "ggml", "ggml-base"] {
        let file = lib.join(format!("lib{name}.so"));
        assert!(file.is_file(), "missing shared library {}", file.display());
        println!("cargo:rerun-if-changed={}", file.display());
    }
    let generated = lib.join("../src/llama-version.h");
    println!("cargo:rerun-if-changed={}", generated.display());
    let header = std::fs::read_to_string(&generated).expect(
        "SAGE_LLAMA_LIB must point to the CMake build's bin directory, beside src/llama-version.h",
    );
    let commit = header.lines().find_map(|line| {
        line.strip_prefix("#define LLAMA_COMMIT")?
            .trim()
            .strip_prefix('"')?
            .strip_suffix('"')
    });
    assert!(
        commit.is_some_and(|commit| commit.len() >= 8 && REV.starts_with(commit)),
        "{} must identify llama.cpp revision {REV}",
        generated.display()
    );
    assert_eq!(
        env::var_os("HOST"),
        env::var_os("TARGET"),
        "shared library revision verification requires a native build"
    );
    let check = out.join("check-revision.cpp");
    std::fs::write(
        &check,
        format!(
            r#"
#include "llama.h"
#define SAGE_LLAMA_REV "{REV}"
#include "revision.h"
int main() {{ return sage_matching_revision() ? 0 : 1; }}
"#
        ),
    )
    .expect("write revision check");
    let executable = out.join("check-revision");
    checked(
        compiler
            .to_command()
            .arg("-I")
            .arg(source.join("include"))
            .arg("-I")
            .arg(source.join("ggml/include"))
            .arg("-I")
            .arg("src")
            .arg(&check)
            .arg("-L")
            .arg(lib)
            .arg("-lllama")
            .arg("-lggml-base")
            .arg("-o")
            .arg(&executable),
    );
    let status = Command::new(executable)
        .env("LD_LIBRARY_PATH", lib)
        .status()
        .expect("run llama.cpp revision check");
    assert!(
        status.success(),
        "SAGE_LLAMA_LIB must contain llama.cpp and GGML built at {REV}"
    );
}
