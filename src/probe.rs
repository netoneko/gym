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
