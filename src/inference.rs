#[cfg(feature = "probe")]
use crate::inference_workload::{self, Engine, CONTEXT};
use anyhow::{bail, ensure, Context, Result};
use std::{env, process::Command};

pub fn run(backend: &str, model: &str, threads: &str, prompts: Option<&str>) -> Result<()> {
    match backend {
        "cera" => {
            let adapter =
                env::var_os("GYM_CERA_BIN").context("set GYM_CERA_BIN to the Gym Cera adapter")?;
            let mut command = Command::new(adapter);
            let status = command
                .args([model, threads])
                .args(prompts)
                .env("CERA_THREADS", threads)
                .env("CERA_PREFILL_THREADS", threads)
                .env("CERA_DECODE_THREADS", threads)
                .env("RAYON_NUM_THREADS", threads)
                .env("CERA_PIN", "0")
                .status()
                .context("start Gym Cera adapter")?;
            ensure!(status.success(), "Gym Cera adapter failed ({status})");
            Ok(())
        }
        "llama" => {
            #[cfg(feature = "probe")]
            return llama::run(model, threads, prompts);
            #[cfg(not(feature = "probe"))]
            bail!("the llama backend requires the probe feature");
        }
        _ => bail!("unknown backend {backend}; use llama or cera"),
    }
}

#[cfg(feature = "probe")]
mod llama {
    use super::*;
    use std::{
        ffi::{c_char, c_void, CString},
        ptr::NonNull,
        slice,
        time::Instant,
    };

    extern "C" {
        fn gym_inference_open(path: *const c_char) -> *mut c_void;
        fn gym_inference_close(state: *mut c_void);
        fn gym_inference_init(state: *mut c_void, threads: i32, context: i32) -> bool;
        fn gym_inference_reset(state: *mut c_void);
        fn gym_inference_vocab(state: *const c_void) -> i32;
        fn gym_inference_tokenize(
            state: *const c_void,
            text: *const c_char,
            len: i32,
            ids: *mut u32,
            cap: i32,
        ) -> i32;
        fn gym_inference_piece(state: *const c_void, token: i32, out: *mut u8, cap: i32) -> i32;
        fn gym_inference_forward(state: *mut c_void, tokens: *const u32, len: i32) -> *const f32;
    }

    struct Llama(NonNull<c_void>);

    impl Drop for Llama {
        fn drop(&mut self) {
            unsafe { gym_inference_close(self.0.as_ptr()) };
        }
    }

    impl Engine for Llama {
        fn reset(&mut self) {
            unsafe { gym_inference_reset(self.0.as_ptr()) };
        }

        fn tokenize(&self, text: &str) -> Result<Vec<u32>> {
            let mut tokens = vec![0; CONTEXT];
            let len = i32::try_from(text.len())?;
            let count = unsafe {
                gym_inference_tokenize(
                    self.0.as_ptr(),
                    text.as_ptr().cast(),
                    len,
                    tokens.as_mut_ptr(),
                    CONTEXT as i32,
                )
            };
            ensure!(
                count >= 0 && count as usize <= CONTEXT,
                "prompt too long or tokenization failed"
            );
            tokens.truncate(count as usize);
            Ok(tokens)
        }

        fn text(&self, tokens: &[u32]) -> Result<String> {
            let mut output = Vec::new();
            let mut piece = vec![0; 128];
            for &token in tokens {
                let write_piece = |piece: &mut [u8]| unsafe {
                    gym_inference_piece(
                        self.0.as_ptr(),
                        token as i32,
                        piece.as_mut_ptr(),
                        piece.len() as i32,
                    )
                };
                let mut len = write_piece(&mut piece);
                if len < 0 {
                    piece.resize(len.unsigned_abs() as usize, 0);
                    len = write_piece(&mut piece);
                }
                ensure!(
                    len >= 0 && len as usize <= piece.len(),
                    "token piece lookup failed"
                );
                output.extend_from_slice(&piece[..len as usize]);
            }
            Ok(String::from_utf8_lossy(&output).into_owned())
        }

        fn forward(&mut self, tokens: &[u32]) -> Result<&[f32]> {
            let len = i32::try_from(tokens.len())?;
            let out = unsafe { gym_inference_forward(self.0.as_ptr(), tokens.as_ptr(), len) };
            ensure!(!out.is_null(), "llama.cpp decode failed");
            let vocab = usize::try_from(unsafe { gym_inference_vocab(self.0.as_ptr()) })?;
            // llama owns this row until the next decode, reset, or context destruction.
            Ok(unsafe { slice::from_raw_parts(out, vocab) })
        }
    }

    pub fn run(path: &str, threads: &str, prompts: Option<&str>) -> Result<()> {
        crate::probe::backend()?;
        let threads = inference_workload::thread_count(threads)?;
        let path = CString::new(path)?;
        let start = Instant::now();
        let mut engine = Llama(
            NonNull::new(unsafe { gym_inference_open(path.as_ptr()) })
                .context("load llama.cpp model")?,
        );
        let load_s = start.elapsed().as_secs_f64();
        let start = Instant::now();
        ensure!(
            unsafe { gym_inference_init(engine.0.as_ptr(), threads as i32, CONTEXT as i32) },
            "initialize llama.cpp context"
        );
        let context_s = start.elapsed().as_secs_f64();
        inference_workload::workload(&mut engine, "llama", threads, load_s, context_s, prompts)
    }
}
