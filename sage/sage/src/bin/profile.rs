//! Replays exact token IDs and writes down what named parts of the model hold.
//!
//! In: a JSON object a line, `{"id": .., "prompt": [ids], "output": [ids], "at": [0, 4, ..]}`. `at` counts consumed output tokens; 0 is the end of the
//! prompt; without `at` every token is read. A line starts from an empty session.
//! Out: a header line, then a line for each input line. The values go to `--raw`: little-endian F32, by place and then by tap.
#![forbid(unsafe_code)]

use sage::{Config, Model, Session, Token};
use serde_json::{json, Value};
use std::{
    env,
    error::Error,
    fs,
    io::{self, BufRead, BufWriter, Write},
    time::Instant,
};

const USAGE: &str =
    "Usage: sage-profile MODEL [--taps l_out,ffn_swiglu] [--layers all|0,5] [--watch FILE] \
[--raw FILE] [--max-mib N] [--ctx N] [--threads N] [--gpu-layers N] [--no-mmap] [--list]\n\
--watch reads only chosen coordinates: a JSON array of [\"ffn_swiglu-23\", 9261]. --list prints the graph's named nodes.";

struct Args {
    model: String,
    taps: Vec<String>,
    watch: Vec<(usize, usize)>,
    raw: Option<String>,
    budget: u64,
    config: Config,
    gpu_layers: i32,
    list: bool,
    mapped: bool,
}

fn args() -> Result<Args, Box<dyn Error>> {
    let mut args = env::args().skip(1);
    let model = args.next().filter(|a| !a.starts_with('-')).ok_or(USAGE)?;
    let (mut parts, mut layers, mut watched) = (String::new(), String::from("all"), None);
    let mut a = Args {
        model,
        taps: Vec::new(),
        watch: Vec::new(),
        raw: None,
        budget: 1024 << 20,
        config: Config::default(),
        gpu_layers: 0,
        list: false,
        mapped: true,
    };
    a.config.context = 8192;
    while let Some(flag) = args.next() {
        if flag == "--no-mmap" {
            a.mapped = false;
            continue;
        }
        if flag == "--list" {
            a.list = true;
            continue;
        }
        let value = args
            .next()
            .ok_or_else(|| format!("{flag} needs a value\n{USAGE}"))?;
        match flag.as_str() {
            "--taps" => parts = value,
            "--layers" => layers = value,
            "--watch" => watched = Some(value),
            "--raw" => a.raw = Some(value),
            "--max-mib" => a.budget = value.parse::<u64>()?.saturating_mul(1 << 20),
            "--ctx" => a.config.context = value.parse()?,
            "--threads" => {
                a.config.threads = value.parse()?;
                a.config.batch_threads = a.config.threads;
            }
            "--gpu-layers" => a.gpu_layers = value.parse()?,
            _ => return Err(format!("unknown option {flag}\n{USAGE}").into()),
        }
    }
    if let Some(path) = watched {
        if !parts.is_empty() {
            return Err("--watch and --taps exclude each other".into());
        }
        for (name, index) in
            serde_json::from_str::<Vec<(String, usize)>>(&fs::read_to_string(path)?)?
        {
            let tap = a.taps.iter().position(|t| *t == name).unwrap_or_else(|| {
                a.taps.push(name);
                a.taps.len() - 1
            });
            a.watch.push((tap, index));
        }
    } else if !parts.is_empty() {
        a.taps = parts.split(',').map(str::to_owned).collect();
        if layers == "all" {
            // Which layers have the part is only known from the graph.
            a.taps.iter_mut().for_each(|t| t.push_str("-*"));
        } else {
            let layers = layers
                .split(',')
                .map(str::parse)
                .collect::<Result<Vec<u32>, _>>()?;
            a.taps = a
                .taps
                .iter()
                .flat_map(|t| layers.iter().map(move |l| format!("{t}-{l}")))
                .collect();
        }
    }
    if a.taps.is_empty() != a.raw.is_none() && !a.list {
        return Err("taps and --raw belong together".into());
    }
    Ok(a)
}

/// A node of the graph: name, type, contiguous, shape.
type Node = (String, String, bool, String);

fn nodes(model: &Model, config: Config) -> Result<Vec<Node>, Box<dyn Error>> {
    let probe = Session::with_taps(model, config, &["none".to_owned()])?;
    let ids = model.tokenize("One two three four.", true, false)?;
    Ok(probe
        .describe(&ids)?
        .lines()
        .filter_map(|line| {
            let mut f = line.split('\t');
            Some((
                f.next()?.into(),
                f.next()?.into(),
                f.next()? == "1",
                f.next()?.into(),
            ))
        })
        .collect())
}

/// Replaces `part-*` by the part's layers, in order.
fn expand(taps: &[String], nodes: &[Node]) -> Result<Vec<String>, Box<dyn Error>> {
    let mut out = Vec::new();
    for tap in taps {
        let Some(part) = tap.strip_suffix('*') else {
            out.push(tap.clone());
            continue;
        };
        let mut layers: Vec<u32> = nodes
            .iter()
            .filter_map(|n| n.0.strip_prefix(part)?.parse().ok())
            .collect();
        layers.sort_unstable();
        layers.dedup();
        if layers.is_empty() {
            return Err(format!("this model has no {tap}").into());
        }
        out.extend(layers.iter().map(|l| format!("{part}{l}")));
    }
    Ok(out)
}

fn ids(row: &Value, key: &str) -> Result<Vec<Token>, Box<dyn Error>> {
    Ok(serde_json::from_value(row[key].clone())?)
}

fn main() -> Result<(), Box<dyn Error>> {
    let mut a = args()?;
    let load = if a.mapped {
        Model::load
    } else {
        Model::load_unmapped
    };
    let model = load(a.model.as_ref(), a.gpu_layers)?;
    if a.list || a.taps.iter().any(|t| t.ends_with('*')) {
        let nodes = nodes(&model, a.config)?;
        if a.list {
            for (name, kind, whole, shape) in nodes {
                println!(
                    "{name}\t{kind}\t{}\t{shape}",
                    if whole { "whole" } else { "strided" }
                );
            }
            return Ok(());
        }
        a.taps = expand(&a.taps, &nodes)?;
    }
    let mut session = Session::with_taps(&model, a.config, &a.taps)?;
    let mut raw = a
        .raw
        .as_ref()
        .map(fs::File::create_new)
        .transpose()?
        .map(BufWriter::new);
    let (mut written, mut widths) = (0u64, Vec::<usize>::new());
    let mut buffer = Vec::<u8>::new();
    let mut out = io::stdout().lock();
    let mut told = false;
    for line in io::stdin().lock().lines() {
        let row: Value = serde_json::from_str(&line?)?;
        let (prompt, output) = (ids(&row, "prompt")?, ids(&row, "output")?);
        let at: Option<Vec<usize>> = match row.get("at") {
            Some(v) => Some(serde_json::from_value(v.clone())?),
            None => None,
        };
        let wanted = |i: usize| !a.taps.is_empty() && at.as_ref().is_none_or(|at| at.contains(&i));
        session.reset()?;
        let (start, first) = (Instant::now(), written);
        let (mut places, mut tops, mut odds) = (Vec::new(), Vec::new(), Vec::new());
        let mut prefill = 0.;
        let mut stopped = false;
        for i in 0..=output.len() {
            let step: &[Token] = if i == 0 { &prompt } else { &output[i - 1..i] };
            if wanted(i) && !stopped {
                session.advance_captured(&[step])?;
                buffer.clear();
                if a.watch.is_empty() {
                    for t in 0..a.taps.len() {
                        buffer.extend(session.tap(t)?.iter().flat_map(|v| v.to_le_bytes()));
                    }
                } else {
                    for &(t, c) in &a.watch {
                        let v = session
                            .tap(t)?
                            .get(c)
                            .ok_or("a watched coordinate is out of range")?;
                        buffer.extend(v.to_le_bytes());
                    }
                }
                if widths.is_empty() {
                    widths = (0..a.taps.len())
                        .map(|t| session.tap(t).map(<[f32]>::len))
                        .collect::<Result<_, _>>()?;
                }
                if written + buffer.len() as u64 > a.budget {
                    stopped = true;
                } else if let Some(raw) = raw.as_mut() {
                    raw.write_all(&buffer)?;
                    written += buffer.len() as u64;
                    places.push(i);
                }
            } else {
                session.advance(step)?;
            }
            if i == 0 {
                prefill = start.elapsed().as_secs_f64() * 1000.;
            }
            let top = session.greedy(false)?;
            tops.push(top);
            odds.push(session.logits()?[top as usize]);
        }
        let decode = start.elapsed().as_secs_f64() * 1000. - prefill;
        if let Some(raw) = raw.as_mut() {
            raw.flush()?;
        }
        if !told {
            told = true;
            writeln!(
                out,
                "{}",
                json!({"sage_profile": 1, "model": a.model, "taps": a.taps, "widths": widths, "watch": a.watch, "dtype": "<f4",
                    "context": a.config.context, "micro_batch": a.config.micro_batch, "gpu_layers": a.gpu_layers})
            )?;
        }
        writeln!(
            out,
            "{}",
            json!({"id": row["id"], "prompt_tokens": prompt.len(), "output_tokens": output.len(), "at": places, "offset": first,
                "bytes": written - first, "budget_spent": stopped, "top": tops, "top_logit": odds, "prefill_ms": prefill, "decode_ms": decode})
        )?;
        out.flush()?;
    }
    Ok(())
}
