#![forbid(unsafe_code)]

use sage::{Config, FlashAttention, Model, Session, Token};
use serde_json::json;
use std::{
    env,
    error::Error,
    fs, io,
    path::PathBuf,
    time::{Duration, Instant},
};

const USAGE: &str = "Usage: sage MODEL (--ids | --text) [--count N] [--ctx N] [--batch N] \
[--ubatch N] [--threads N] [--batch-threads N] [--flash-attn auto|off|on] \
[--gpu-layers N] [--ignore-eog]\n\
Read a JSON array of token IDs, an array of ID batches, or UTF-8 text from stdin. \
Print a JSON array of generated IDs \
followed by one JSON object with timings and peak RSS.";

struct Args {
    model: PathBuf,
    ids: bool,
    count: usize,
    config: Config,
    gpu_layers: i32,
    ignore_eog: bool,
}

fn parse_args() -> Result<Option<Args>, Box<dyn Error>> {
    let mut args = env::args_os().skip(1);
    let model = args.next().ok_or(USAGE)?;
    if model == "--help" || model == "-h" {
        return Ok(None);
    }
    let mut config = Config::default();
    let mut ids = None;
    let mut count = 64;
    let mut gpu_layers = 0;
    let mut ignore_eog = false;
    let mut batch_threads = None;
    while let Some(arg) = args.next() {
        let flag = arg.to_str().ok_or("option must be UTF-8")?;
        let mut value = || -> Result<String, Box<dyn Error>> {
            args.next()
                .and_then(|arg| arg.into_string().ok())
                .ok_or_else(|| format!("{flag} requires a value").into())
        };
        match flag {
            "--ids" | "--text" if ids.is_none() => ids = Some(flag == "--ids"),
            "--count" => count = value()?.parse()?,
            "--ctx" => config.context = value()?.parse()?,
            "--batch" => config.batch = value()?.parse()?,
            "--ubatch" => config.micro_batch = value()?.parse()?,
            "--threads" => config.threads = value()?.parse()?,
            "--batch-threads" => batch_threads = Some(value()?.parse()?),
            "--flash-attn" => {
                config.flash_attention = match value()?.as_str() {
                    "auto" => FlashAttention::Auto,
                    "off" => FlashAttention::Off,
                    "on" => FlashAttention::On,
                    _ => return Err("--flash-attn expects auto, off, or on".into()),
                };
            }
            "--gpu-layers" => gpu_layers = value()?.parse()?,
            "--ignore-eog" => ignore_eog = true,
            "--help" | "-h" => return Ok(None),
            _ => return Err(format!("unexpected option {flag}\n{USAGE}").into()),
        }
    }
    config.batch_threads = batch_threads.unwrap_or(config.threads);
    Ok(Some(Args {
        model: model.into(),
        ids: ids.ok_or(USAGE)?,
        count,
        config,
        gpu_layers,
        ignore_eog,
    }))
}

fn run() -> Result<(), Box<dyn Error>> {
    let Some(args) = parse_args()? else {
        println!("{USAGE}");
        return Ok(());
    };
    let input = io::read_to_string(io::stdin().lock())?;
    let start = Instant::now();
    let model = Model::load(&args.model, args.gpu_layers)?;
    let model_load = start.elapsed();
    let mut session = Session::new(&model, args.config)?;
    let ready = start.elapsed();
    let batches: Vec<Vec<Token>> = if args.ids {
        match serde_json::from_str::<Vec<Token>>(&input) {
            Ok(tokens) => vec![tokens],
            Err(_) => serde_json::from_str(&input)?,
        }
    } else {
        vec![model.tokenize(&input, true, false)?]
    };
    let prompt_tokens = batches.iter().map(Vec::len).sum::<usize>();
    if args.count == 0
        || prompt_tokens.saturating_add(args.count - 1) > args.config.context as usize
    {
        return Err("requested generation does not fit in the context or has zero length".into());
    }
    let batches: Vec<&[Token]> = batches.iter().map(Vec::as_slice).collect();
    let start = Instant::now();
    session.advance_batches(&batches)?;
    let prefill = start.elapsed();
    let mut token = session.greedy(args.ignore_eog)?;
    let ttft = start.elapsed();
    let decode_start = Instant::now();
    let mut output = Vec::new();
    let mut decode_steps = 0;
    let mut forward = Duration::ZERO;
    let mut sampling = Duration::ZERO;
    for step in 0..args.count {
        output.push(token);
        if step + 1 == args.count || (!args.ignore_eog && model.is_eog(token)?) {
            break;
        }
        let step_start = Instant::now();
        session.advance(&[token])?;
        let forward_end = Instant::now();
        token = session.greedy(args.ignore_eog)?;
        forward += forward_end - step_start;
        sampling += forward_end.elapsed();
        decode_steps += 1;
    }
    let decode = decode_start.elapsed();
    let peak_kib = fs::read_to_string("/proc/self/status")
        .ok()
        .and_then(|status| {
            status.lines().find_map(|line| {
                line.strip_prefix("VmHWM:")?
                    .split_whitespace()
                    .next()?
                    .parse::<u64>()
                    .ok()
            })
        });
    println!("{}", json!(output));
    println!(
        "{}",
        json!({
            "model_load_ms": model_load.as_secs_f64() * 1000.0,
            "load_ms": ready.as_secs_f64() * 1000.0,
            "prefill_ms": prefill.as_secs_f64() * 1000.0,
            "prefill_tokens_per_second": prompt_tokens as f64 / prefill.as_secs_f64(),
            "ttft_ms": ttft.as_secs_f64() * 1000.0,
            "decode_ms": decode.as_secs_f64() * 1000.0,
            "decode_forward_ms": forward.as_secs_f64() * 1000.0,
            "decode_sampling_ms": sampling.as_secs_f64() * 1000.0,
            "tokens_per_second": decode_steps as f64 / decode.as_secs_f64(),
            "prompt_tokens": prompt_tokens,
            "generated_tokens": output.len(),
            "decode_steps": decode_steps,
            "peak_rss_kib": peak_kib,
        })
    );
    Ok(())
}

fn main() {
    if let Err(error) = run() {
        eprintln!("sage: {error}");
        std::process::exit(1);
    }
}
