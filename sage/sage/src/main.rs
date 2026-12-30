#![forbid(unsafe_code)]

use sage::{
    stats::{LinearReadout, Point, Reporter, TokenStats, TurnStats},
    Config, FlashAttention, Model, Session, Token,
};
use serde_json::{json, Value};
use std::{
    collections::BTreeMap,
    env,
    error::Error,
    fs,
    io::{self, BufRead, BufWriter, Write},
    path::PathBuf,
    time::{Duration, Instant},
};

const USAGE: &str =
    "Usage: sage MODEL (--ids | --text | --turns) [--count N] [--ctx N] [--batch N] \
[--ubatch N] [--threads N] [--batch-threads N] [--flash-attn auto|off|on] \
[--gpu-layers N] [--ignore-eog] [--stats] [--blocks 15,19] [--neurons] \
[--think-end ID] [--raw-states FILE] [--readouts FILE]\n\
Read a JSON array of token IDs, an array of ID batches, or UTF-8 text from stdin. \
Print a JSON array of generated IDs \
followed by one JSON object with timings and peak RSS. --stats adds one statistics line. \
--turns reads teacher-forced JSONL and emits statistics only.";

#[derive(Clone, Copy)]
enum Input {
    Text,
    Ids,
    Turns,
}

struct Args {
    model: PathBuf,
    input: Input,
    stats: bool,
    blocks: Vec<u32>,
    neurons: bool,
    think_end: Option<Token>,
    raw: Option<PathBuf>,
    readouts: Option<PathBuf>,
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
    let mut input = None;
    let mut stats = false;
    let mut blocks = Vec::new();
    let mut neurons = false;
    let mut think_end = None;
    let mut raw = None;
    let mut readouts = None;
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
            "--ids" if input.is_none() => input = Some(Input::Ids),
            "--text" if input.is_none() => input = Some(Input::Text),
            "--turns" if input.is_none() => {
                input = Some(Input::Turns);
                stats = true;
            }
            "--stats" => stats = true,
            "--blocks" => {
                blocks = value()?
                    .split(',')
                    .map(str::parse)
                    .collect::<Result<_, _>>()?
            }
            "--neurons" => neurons = true,
            "--think-end" => think_end = Some(value()?.parse()?),
            "--raw-states" => raw = Some(value()?.into()),
            "--readouts" => readouts = Some(value()?.into()),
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
    if !stats && (!blocks.is_empty() || think_end.is_some() || raw.is_some() || readouts.is_some())
    {
        return Err("state options require --stats or --turns".into());
    }
    if blocks.is_empty() && (neurons || raw.is_some() || readouts.is_some() || think_end.is_some())
    {
        return Err("state options require --blocks".into());
    }
    Ok(Some(Args {
        model: model.into(),
        input: input.ok_or(USAGE)?,
        stats,
        blocks,
        neurons,
        think_end,
        raw,
        readouts,
        count,
        config,
        gpu_layers,
        ignore_eog,
    }))
}

const MAX_READOUT_FILE: u64 = 8 * 1024 * 1024;

fn readouts(path: Option<&PathBuf>) -> Result<BTreeMap<String, LinearReadout>, Box<dyn Error>> {
    let Some(path) = path else {
        return Ok(BTreeMap::new());
    };
    let input = io::read_to_string(io::Read::take(fs::File::open(path)?, MAX_READOUT_FILE + 1))?;
    if input.len() as u64 > MAX_READOUT_FILE {
        return Err("readouts file exceeds 8 MiB".into());
    }
    serde_json::from_str::<BTreeMap<String, Value>>(&input)?
        .into_iter()
        .map(|(name, entry)| {
            let bias = match entry.get("bias") {
                Some(value) => value.as_f64().ok_or("invalid readout bias")?,
                None => 0.,
            };
            Ok((
                name,
                LinearReadout {
                    block: serde_json::from_value(entry["block"].clone())?,
                    weights: serde_json::from_value(entry["weights"].clone())?,
                    bias,
                },
            ))
        })
        .collect()
}

fn observe(
    turn: &mut TurnStats,
    session: &Session<'_>,
    token: Token,
) -> Result<(), Box<dyn Error>> {
    turn.observe_token(session.logits()?, token)
        .ok_or("could not measure logit row")?;
    Ok(())
}

fn emit(
    reporter: &mut Reporter,
    turn: TurnStats,
    prompt_tokens: usize,
    times: (Duration, Duration),
    mode: &str,
    raw: &mut Option<BufWriter<fs::File>>,
    diagnostics: Option<Value>,
) -> Result<(), Box<dyn Error>> {
    let mut row = reporter.finish(
        turn,
        prompt_tokens,
        times.0,
        times.1,
        mode,
        raw.as_mut().map(|w| w as &mut dyn Write),
    )?;
    if let Some(raw) = raw {
        raw.flush()?;
    }
    if let Some(diagnostics) = diagnostics {
        row["diagnostics"] = diagnostics;
    }
    let mut stdout = io::stdout().lock();
    writeln!(stdout, "{row}")?;
    stdout.flush()?;
    Ok(())
}

fn inspect(session: &Session<'_>, ids: &[Token]) -> Result<Value, Box<dyn Error>> {
    if ids.len() > 16 {
        return Err("inspect accepts at most 16 token IDs".into());
    }
    let top = session.greedy(false)?;
    let logits = session.logits()?;
    let peak = f64::from(logits[top as usize]);
    let relative = ids
        .iter()
        .map(|&id| {
            let logit = *logits
                .get(usize::try_from(id)?)
                .ok_or("invalid inspect ID")?;
            Ok((id, f64::from(logit) - peak))
        })
        .collect::<Result<Vec<_>, Box<dyn Error>>>()?;
    let stats = TokenStats::measure(logits, top).ok_or("could not measure checkpoint logits")?;
    Ok(json!({
        "top": top, "relative": relative, "entropy": stats.entropy,
        "margin": stats.margin, "top_probability": stats.probability,
    }))
}

fn replay(
    model: &Model,
    session: &mut Session<'_>,
    reporter: &mut Reporter,
    args: &Args,
    raw: &mut Option<BufWriter<fs::File>>,
) -> Result<(), Box<dyn Error>> {
    let stdin = io::stdin();
    let mut position = 0usize;
    // Limit each request before allocation, including JSON whitespace and syntax.
    let max_line = 256 + 32 * u64::from(args.config.context);
    let mut input = stdin.lock();
    loop {
        let mut line = String::new();
        if io::Read::take(&mut input, max_line).read_line(&mut line)? == 0 {
            break;
        }
        if line.len() as u64 == max_line {
            return Err("turn request exceeds size limit".into());
        }
        let row: Value = serde_json::from_str(&line)?;
        let prompt: Vec<Token> = serde_json::from_value(row["prompt"].clone())?;
        let output: Vec<Token> = serde_json::from_value(row["output"].clone())?;
        let flag = |key| -> Result<bool, Box<dyn Error>> {
            match row.get(key) {
                Some(v) => v
                    .as_bool()
                    .ok_or_else(|| format!("{key} must be a boolean").into()),
                None => Ok(false),
            }
        };
        let new_run = flag("new_run")?;
        if flag("reset")? || new_run {
            session.reset()?;
            position = 0;
        }
        if new_run {
            reporter.new_run();
        }
        let prompt_tokens = position + prompt.len();
        if prompt_tokens.saturating_add(output.len()) > args.config.context as usize {
            return Err("replay turn exceeds context capacity".into());
        }
        let mut turn = TurnStats::default();
        let start = Instant::now();
        if reporter.blocks().is_empty() {
            session.advance(&prompt)?;
        } else {
            session.advance_captured(&[&prompt])?;
            turn.capture(session, reporter, Point::Prompt)?;
        }
        let prefill = start.elapsed();
        let mut diagnostics = None;
        if let Some(ids) = row.get("inspect") {
            diagnostics = Some(inspect(
                session,
                &serde_json::from_value::<Vec<Token>>(ids.clone())?,
            )?);
        }
        if let Some(text) = row.get("check_text") {
            let text = text.as_str().ok_or("check_text must be a string")?;
            let actual = model.tokenize(text, false, true)?;
            let mut report = diagnostics.take().unwrap_or_else(|| json!({}));
            report["tokenizer"] = json!({
                "tokens": actual.len(),
                "exact": position == 0 && actual == prompt,
            });
            diagnostics = Some(report);
        }
        let start = Instant::now();
        let mut thinking = false;
        for (i, &token) in output.iter().enumerate() {
            observe(&mut turn, session, token)?;
            let close = !thinking && args.think_end == Some(token);
            let end = i + 1 == output.len();
            if !reporter.blocks().is_empty() && (close || end) {
                session.advance_captured(&[&[token]])?;
                if close {
                    turn.capture(session, reporter, Point::Thinking)?;
                    thinking = true;
                }
                if end {
                    turn.capture(session, reporter, Point::End)?;
                }
            } else {
                session.advance(&[token])?;
            }
        }
        position = prompt_tokens + output.len();
        emit(
            reporter,
            turn,
            prompt_tokens,
            (prefill, start.elapsed()),
            "teacher_forced",
            raw,
            diagnostics,
        )?;
    }
    Ok(())
}

fn run() -> Result<(), Box<dyn Error>> {
    let Some(mut args) = parse_args()? else {
        println!("{USAGE}");
        return Ok(());
    };
    let input = if matches!(args.input, Input::Turns) {
        String::new()
    } else {
        io::read_to_string(io::stdin().lock())?
    };
    let mut reporter = Reporter::new(args.blocks.clone(), readouts(args.readouts.as_ref())?)?;
    let mut raw = args
        .raw
        .as_ref()
        .map(fs::File::create_new)
        .transpose()?
        .map(BufWriter::new);
    let start = Instant::now();
    let model = Model::load(&args.model, args.gpu_layers)?;
    let model_load = start.elapsed();
    let mut session = if args.neurons {
        Session::with_neurons(&model, args.config, reporter.blocks())?
    } else {
        Session::with_residuals(&model, args.config, reporter.blocks())?
    };
    if !reporter.blocks().is_empty() && args.think_end.is_none() {
        if let [id] = model.tokenize("</think>", false, true)?.as_slice() {
            args.think_end = Some(*id);
        }
    }
    if let Some(end) = args.think_end {
        model.is_eog(end)?;
    }
    if matches!(args.input, Input::Turns) {
        return replay(&model, &mut session, &mut reporter, &args, &mut raw);
    }
    let ready = start.elapsed();
    let batches: Vec<Vec<Token>> = if matches!(args.input, Input::Ids) {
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
    let mut turn = TurnStats::default();
    if reporter.blocks().is_empty() {
        session.advance_batches(&batches)?;
    } else {
        session.advance_captured(&batches)?;
        turn.capture(&session, &reporter, Point::Prompt)?;
    }
    let prefill = start.elapsed();
    let mut token = session.greedy(args.ignore_eog)?;
    let ttft = start.elapsed();
    let decode_start = Instant::now();
    let mut output = Vec::new();
    let mut decode_steps = 0;
    let mut forward = Duration::ZERO;
    let mut sampling = Duration::ZERO;
    let mut thinking = false;
    for step in 0..args.count {
        output.push(token);
        if args.stats {
            observe(&mut turn, &session, token)?;
        }
        let end = step + 1 == args.count || (!args.ignore_eog && model.is_eog(token)?);
        let close = !thinking && args.think_end == Some(token);
        let capture = !reporter.blocks().is_empty()
            && (close || end)
            && prompt_tokens + step < args.config.context as usize;
        if end && !capture {
            break;
        }
        let step_start = Instant::now();
        if capture {
            session.advance_captured(&[&[token]])?;
            if close {
                turn.capture(&session, &reporter, Point::Thinking)?;
                thinking = true;
            }
            if end {
                turn.capture(&session, &reporter, Point::End)?;
            }
        } else {
            session.advance(&[token])?;
        }
        if end {
            break;
        }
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
    if args.stats {
        emit(
            &mut reporter,
            turn,
            prompt_tokens,
            (prefill, decode),
            "greedy",
            &mut raw,
            None,
        )?;
    }
    Ok(())
}

fn main() {
    if let Err(error) = run() {
        eprintln!("sage: {error}");
        std::process::exit(1);
    }
}
