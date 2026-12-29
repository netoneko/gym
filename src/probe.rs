use anyhow::{ensure, Result};
use std::{
    ffi::{c_char, CStr, CString},
    io::Write,
};
extern "C" {
    fn gym_probe(
        path: *const c_char,
        prompt: *const c_char,
        emit: unsafe extern "C" fn(*const c_char, *const f32, usize),
    ) -> i32;
}
unsafe extern "C" fn emit(name: *const c_char, p: *const f32, n: usize) {
    // The C shim owns both buffers for this synchronous call only.
    let name = unsafe { CStr::from_ptr(name) }.to_string_lossy();
    let values = unsafe { std::slice::from_raw_parts(p, n) };
    let norm = values
        .iter()
        .map(|&v| f64::from(v).powi(2))
        .sum::<f64>()
        .sqrt();
    let _ = writeln!(
        std::io::stdout(),
        "{}",
        serde_json::json!({"name":name,"norm":norm,"values":values})
    );
}
pub fn run(model: &str, text: &str) -> Result<()> {
    ensure!(text.len() < i32::MAX as usize, "prompt too long");
    let model = CString::new(model)?;
    let text = CString::new(text)?;
    // Both strings outlive decoding. The callback never retains tensor pointers.
    let count = unsafe { gym_probe(model.as_ptr(), text.as_ptr(), emit) };
    ensure!(
        count > 0,
        "probe failed ({count}), check model, prompt length and tensor names"
    );
    eprintln!("captured {count} rows");
    Ok(())
}

extern "C" {
    fn gym_probe_gaps(
        path: *const c_char,
        prompt: *const c_char,
        width: i32,
        deltas: *const f32,
        trials: usize,
        logits: *mut f32,
    ) -> i32;
}

pub fn gaps(path: &str, prompt: &str, delta_path: &str) -> Result<()> {
    const WIDTH: usize = 3072;
    let path = CString::new(path)?;
    ensure!(prompt.len() < i32::MAX as usize, "prompt too long");
    let prompt = CString::new(prompt)?;
    let input = std::fs::read(delta_path)?;
    let (words, tail) = input.as_chunks::<4>();
    let deltas: Vec<_> = words.iter().copied().map(f32::from_le_bytes).collect();
    let (_, extra) = deltas.as_chunks::<WIDTH>();
    let trials = deltas.len() / WIDTH;
    ensure!(
        tail.is_empty()
            && extra.is_empty()
            && (1..=32).contains(&trials)
            && deltas.iter().all(|x| x.is_finite()),
        "expected one to 32 finite, 3072-wide F32 deltas"
    );
    let mut logits = vec![0f32; 2 * trials];
    // Native replay borrows each buffer only until this call returns.
    let rc = unsafe {
        gym_probe_gaps(
            path.as_ptr(),
            prompt.as_ptr(),
            WIDTH as i32,
            deltas.as_ptr(),
            trials,
            logits.as_mut_ptr(),
        )
    };
    ensure!(
        rc == 0 && logits.iter().all(|x| x.is_finite()),
        "probe-gaps failed ({rc})"
    );
    for [call, end] in logits.as_chunks::<2>().0 {
        println!("{}", serde_json::json!({"call":call, "end":end}));
    }
    Ok(())
}

extern "C" {
    fn gym_backend(path: *const c_char) -> i32;
    fn gym_speed(path: *const c_char, threads: i32, batch_threads: i32, metrics: *mut f64) -> i32;
}
pub fn backend() -> Result<()> {
    if let Ok(path) = std::env::var("GYM_CPU_BACKEND") {
        let path = CString::new(path)?;
        ensure!(
            unsafe { gym_backend(path.as_ptr()) } == 1,
            "failed to load CPU backend"
        );
    }
    Ok(())
}
/// Decode with `n` threads and prompt processing with `batch` (default `n`).
pub fn speed(path: &str, n: &str, batch: Option<&str>) -> Result<()> {
    let threads = n.parse::<i32>()?;
    let batch_threads = batch.map_or(Ok(threads), str::parse::<i32>)?;
    ensure!(
        (1..=64).contains(&threads) && (1..=64).contains(&batch_threads),
        "invalid thread count"
    );
    let path = CString::new(path)?;
    // Native function writes two setup timings and four prefill/decode pairs.
    let mut times = [0f64; 10];
    let rc = unsafe { gym_speed(path.as_ptr(), threads, batch_threads, times.as_mut_ptr()) };
    ensure!(
        rc == 0 && times.iter().all(|x| *x > 0.),
        "speed benchmark failed {rc}"
    );
    for (run, pair) in times[2..].as_chunks::<2>().0.iter().enumerate() {
        println!(
            "{}",
            serde_json::json!({"threads":threads,"batch_threads":batch_threads,"run":run,"warmup":run==0,
        "load_s":times[0],"context_s":times[1],"prefill_128_s":pair[0],"decode_32_s":pair[1],
        "prefill_tps":128./pair[0],"decode_tps":32./pair[1]})
        );
    }
    Ok(())
}
