use anyhow::{ensure, Result};
use serde_json::{json, Value};
use std::{fs, time::Instant};

pub const CONTEXT: usize = 512;
const STEPS: usize = 32;

pub trait Engine {
    fn reset(&mut self);
    fn tokenize(&self, text: &str) -> Result<Vec<u32>>;
    fn text(&self, tokens: &[u32]) -> Result<String>;
    fn forward(&mut self, tokens: &[u32]) -> Result<&[f32]>;
}

pub fn workload(
    engine: &mut impl Engine,
    backend: &str,
    threads: usize,
    load_s: f64,
    context_s: f64,
    prompts: Option<&str>,
) -> Result<()> {
    let rows = match prompts {
        Some(path) => correctness(engine, &fs::read_to_string(path)?)?,
        None => speed(engine)?,
    };
    for mut row in rows {
        row["backend"] = json!(backend);
        row["threads"] = json!(threads);
        row["batch_threads"] = json!(threads);
        row["load_s"] = json!(load_s);
        row["context_s"] = json!(context_s);
        println!("{row}");
    }
    Ok(())
}

pub fn thread_count(n: &str) -> Result<usize> {
    let n = n.parse::<usize>()?;
    ensure!((1..=64).contains(&n), "invalid thread count");
    Ok(n)
}

// Both engines use the same greedy decision, breaking ties by lowest token ID.
fn greedy(logits: &[f32]) -> Result<(u32, f32)> {
    ensure!(!logits.is_empty(), "missing logits");
    let mut best = 0;
    let mut runner_up = f32::NEG_INFINITY;
    for (i, &logit) in logits.iter().enumerate() {
        if logit > logits[best] {
            runner_up = logits[best];
            best = i;
        } else if i != best && logit > runner_up {
            runner_up = logit;
        }
    }
    ensure!(
        logits[best].is_finite() && runner_up.is_finite(),
        "invalid logits"
    );
    Ok((best as u32, logits[best] - runner_up))
}

fn speed(engine: &mut impl Engine) -> Result<Vec<Value>> {
    let prompt = (42..170).collect::<Vec<u32>>();
    let mut rows = Vec::new();
    for run in 0..4 {
        engine.reset();
        let start = Instant::now();
        let (mut token, _) = greedy(engine.forward(&prompt)?)?;
        let ttft = start.elapsed().as_secs_f64();
        let first_token = token;
        let start = Instant::now();
        let mut decode_ids = Vec::new();
        for _ in 0..STEPS {
            (token, _) = greedy(engine.forward(&[token])?)?;
            decode_ids.push(token);
        }
        let decode = start.elapsed().as_secs_f64();
        rows.push(json!({
            "run": run, "warmup": run == 0, "ttft_s": ttft,
            "prefill_128_s": ttft, "decode_32_s": decode,
            "prefill_tps": prompt.len() as f64 / ttft, "decode_tps": STEPS as f64 / decode,
            "first_token": first_token, "decode_ids": decode_ids,
        }));
    }
    Ok(rows)
}

fn correctness(engine: &mut impl Engine, text: &str) -> Result<Vec<Value>> {
    let mut rows = Vec::new();
    for (i, prompt) in text.lines().enumerate() {
        let ids = engine.tokenize(prompt)?;
        ensure!(
            (2..=CONTEXT - STEPS).contains(&ids.len()),
            "invalid token count for prompt {}",
            i + 1
        );
        engine.reset();
        let mut nll = 0.;
        for pair in ids.windows(2) {
            let logits = engine.forward(&pair[..1])?;
            let (best, _) = greedy(logits)?;
            let max = f64::from(logits[best as usize]);
            let target = f64::from(logits[pair[1] as usize]);
            let partition: f64 = logits
                .iter()
                .map(|&logit| (f64::from(logit) - max).exp())
                .sum();
            nll += max - target + partition.ln();
        }
        ensure!(nll.is_finite(), "non-finite NLL");
        engine.reset();
        let mut logits = engine.forward(&ids)?;
        let mut output = Vec::new();
        let mut margins = Vec::new();
        for step in 0..STEPS {
            let (token, margin) = greedy(logits)?;
            output.push(token);
            margins.push(margin);
            if step + 1 < STEPS {
                logits = engine.forward(&[token])?;
            }
        }
        rows.push(json!({
            "case": i + 1, "prompt_ids": ids, "generated_ids": output,
            "generated_text": engine.text(&output)?, "top1_margins": margins,
            "scored_tokens": ids.len()-1, "nll": nll,
            "perplexity": (nll / (ids.len()-1) as f64).exp(),
        }));
    }
    ensure!(!rows.is_empty(), "empty prompt file");
    Ok(rows)
}
