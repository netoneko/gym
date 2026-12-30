#![forbid(unsafe_code)]
//! Recorded events go in, transitions come out: `watch SESSION.ebnf TASK.ebnf [--quiet] [--time N] < events.jsonl > transitions.jsonl`
//! In: `{"run", "there": [[id, open]], ..}` begins a run, `{"event", "task", ..}` follow, `{"end": why}` closes it (experiments/grammar/events.py).
//! Every line goes out as it came, with what the grammar makes of it added. An event nobody knows goes out as `foreign`.

use sage_observer::{Cursor, Event, Flag, Grammar, Place, Step, Watch};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{
    env, fs,
    io::{self, Write},
    time::Instant,
};

/// The tasks that were there, and what happened with which task.
type Run = (Vec<(u32, bool)>, Vec<(Event, Option<u32>)>);

fn paths(g: &Grammar, at: Cursor) -> Vec<&str> {
    g.places(at).map(|p: &Place| p.path.as_str()).collect()
}

const fn word(s: Step) -> &'static str {
    match s {
        Step::Follows => "follows",
        Step::Strays => "strays",
        Step::Foreign => "foreign",
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = env::args().skip(1);
    let mut read = || -> Result<Grammar, Box<dyn std::error::Error>> {
        let path = args
            .next()
            .ok_or("Usage: watch SESSION.ebnf TASK.ebnf [--quiet] [--time N]")?;
        Ok(Grammar::read(&fs::read_to_string(&path)?).map_err(|e| format!("{path}: {e}"))?)
    };
    let (session, task) = (read()?, read()?);
    let (mut quiet, mut times) = (false, 0u32);
    while let Some(a) = args.next() {
        match a.as_str() {
            "--quiet" => quiet = true,
            "--time" => times = args.next().ok_or("--time needs a number")?.parse()?,
            _ => return Err(format!("unknown option {a}").into()),
        }
    }
    let lines: Vec<Value> = io::stdin()
        .lines()
        .map(|l| Ok(serde_json::from_str(&l?)?))
        .collect::<Result<_, io::Error>>()?;
    let there = |v: &Value| serde_json::from_value::<Vec<(u32, bool)>>(v["there"].clone());
    let id = |v: &Value| v["task"].as_u64().and_then(|n| u32::try_from(n).ok());
    if times > 0 {
        // The same events, read before the clock starts; with the observer and without.
        let mut runs: Vec<Run> = Vec::new();
        for v in &lines {
            if v.get("run").is_some() {
                runs.push((there(v)?, Vec::new()));
            } else if let (Some(e), Some(run)) =
                (v["event"].as_str().and_then(Event::read), runs.last_mut())
            {
                run.1.push((e, id(v)));
            }
        }
        let n = runs.iter().map(|r| r.1.len()).sum::<usize>();
        let mut seconds = [0.; 2];
        for (on, s) in [false, true].into_iter().zip(&mut seconds) {
            let t = Instant::now();
            for _ in 0..times {
                for (there, events) in &runs {
                    let mut w = on.then(|| Watch::new(&session, &task, there));
                    for &(e, id) in events {
                        std::hint::black_box((e, w.as_mut().map(|w| w.advance(e, id))));
                    }
                }
            }
            *s = t.elapsed().as_secs_f64();
        }
        let each =
            |s: f64| s * 1e9 / (f64::from(times) * f64::from(u32::try_from(n).unwrap_or(u32::MAX)));
        eprintln!(
            "{} runs, {n} events: {:.1} ns an event off, {:.1} ns on",
            runs.len(),
            each(seconds[0]),
            each(seconds[1])
        );
        return Ok(());
    }
    let hash = |g: &Grammar| {
        Sha256::digest(&g.source)
            .iter()
            .fold(String::new(), |s, b| format!("{s}{b:02x}"))
    };
    let mut out = io::BufWriter::new(io::stdout().lock());
    let mut watch = Watch::new(&session, &task, &[]);
    for mut v in lines {
        if v.get("run").is_some() {
            watch = Watch::new(&session, &task, &there(&v)?);
            v["schema"] = "transitions/1".into();
            v["grammar"] = json!({"session": hash(&session), "task": hash(&task)});
        } else if v.get("end").is_some() {
            let (run, tasks) = watch.may_end();
            v["may_end"] = json!({"session": run, "tasks": tasks});
            v["open"] = watch.open().into();
        } else {
            v["allowed"] = watch.expected().map(Event::name).collect();
            let from = watch.at();
            v["from"] = json!(paths(&session, from));
            match v["event"].as_str().and_then(Event::read) {
                None => v["step"] = word(Step::Foreign).into(),
                Some(e) => {
                    let note = watch.advance(e, id(&v));
                    v["to"] = json!(paths(&session, note.to));
                    v["step"] = word(note.run).into();
                    v["task_step"] = json!(note.task.map(word));
                    v["flag"] = json!(note.flag.map(Flag::name));
                }
            }
        }
        if !quiet
            || v.get("event").is_none()
            || v["step"] != "follows"
            || !v["flag"].is_null()
            || v["task_step"] == "strays"
        {
            writeln!(out, "{v}")?;
        }
    }
    Ok(())
}
