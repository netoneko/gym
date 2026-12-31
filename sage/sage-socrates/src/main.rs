#![forbid(unsafe_code)]
//! The prompt `socrates>`: reads commands, prints what comes back, and keeps a journal of everything.

use sage::{debug::Reuse, Config, Model};
use sage_socrates::{listing, Command, Socrates};
use serde_json::{json, Value};
use std::{
    env,
    error::Error,
    fs,
    io::{self, BufRead, IsTerminal, Write},
    process,
    time::{Instant, SystemTime, UNIX_EPOCH},
};

const USAGE: &str = "Usage: socrates MODEL TRACES [--journal FILE] [--json] [--again JOURNAL] [--gpu-layers N] [--threads N] [--ctx N] [--no-hash] [--no-mmap] [--reuse off|exact|aligned] [--reuse-mb N] [--digest]\n\
Commands come from the terminal or standard input. --again repeats a journal's commands and compares every result.\n\
The states of places it has been to are kept, in --reuse-mb of memory (1024): --reuse aligned, also for texts that begin the same, unless exact or off is asked for. --digest adds a number for the whole state to every row, for comparing.";

/// Results without times, which differ from run to run, and without the path, which follows from the calls and is not in older journals.
fn plain(mut v: Value) -> Value {
    fn strip(v: &mut Value) {
        match v {
            Value::Object(m) => {
                m.remove("seconds");
                m.remove("listing");
                m.remove("path");
                m.values_mut().for_each(strip);
            }
            Value::Array(a) => a.iter_mut().for_each(strip),
            _ => {}
        }
    }
    strip(&mut v);
    v
}

fn short(v: &Value) -> String {
    let s = v.as_str().map_or_else(|| v.to_string(), str::to_owned);
    if s.chars().count() > 2000 {
        format!("{} ...", s.chars().take(2000).collect::<String>())
    } else {
        s
    }
}

fn branch(v: &Value, mark: &str) -> String {
    let mut out = format!("{mark}action: {}", short(&v["action"]));
    for c in v["calls"].as_array().into_iter().flatten() {
        out += &format!(
            "\n{mark}  {} {} -> {}",
            short(&c["op"]),
            c["args"],
            short(&c["receipt"])
        );
    }
    if v["action"] == "reply" {
        out += &format!("\n{mark}  {}", short(&v["text"]));
    }
    for a in v["applied"].as_array().into_iter().flatten() {
        out += &format!("\n{mark}  changed {}", listing::change(a));
    }
    if let Some(at) = v["paused"]["stops_at"].as_str() {
        out += &format!("\n{mark}  breakpoint {}: {at}", v["paused"]["breakpoint"]);
        if let Some(word) = v["paused"]["before"].as_str() {
            out += &format!(", before {word:?} is read");
        }
        let value = &v["paused"]["value"];
        if let Some(is) = value["is"].as_f64() {
            out += &value["index"].as_u64().map_or_else(
                || format!(", size {is:.4}"),
                |i| format!(", [{i}] = {is:.4}"),
            );
        }
        for b in value["best"].as_array().into_iter().flatten() {
            out += &format!(
                "\n{mark}    {:>5.1}% {:?}",
                100. * b[1].as_f64().unwrap_or(0.),
                b[0].as_str().unwrap_or("")
            );
        }
    }
    let steps = v["path"]["steps"]
        .as_array()
        .into_iter()
        .flatten()
        .map(|s| {
            let mut one = short(&s["event"]);
            if let Some(id) = s["task"].as_u64() {
                one += &format!(" {id}");
            }
            for odd in ["step", "flag"] {
                if let Some(odd) = s[odd].as_str() {
                    one += &format!(" ({odd})");
                }
            }
            one
        });
    out += &format!("\n{mark}  path: {}", steps.collect::<Vec<_>>().join(", "));
    out + &format!(
        "\n{mark}  {} words, {:.1} s, {}, stopped at: {}",
        v["words"].as_array().map_or(0, Vec::len),
        v["seconds"].as_f64().unwrap_or(0.),
        v["choice"],
        short(&v["stopped"])
    )
}

fn print(command: &Command, v: &Value) -> String {
    match command {
        Command::Help => short(&v["help"]),
        Command::Runs(_) => {
            let names = v["names"].as_array().into_iter().flatten().map(short).collect::<Vec<_>>();
            let more = v["runs"].as_u64().unwrap_or(0) - names.len() as u64;
            let rest = if more > 0 { format!("\nand {more} more; `runs TEXT` for fewer") } else { String::new() };
            format!("{}{rest}", names.join("\n"))
        }
        Command::Show => v["listing"].as_str().unwrap_or_default().to_owned(),
        Command::Run(_) | Command::RunAll | Command::Next | Command::Answer(_) => format!("written: {}\n{}", short(&v["written"]), branch(v, "")),
        Command::Compare => format!(
            "{}\n{}\nsame words: {}{}, same calls: {}, same tasks: {}, first word's odds {:.4} bits apart",
            branch(&v["branch"], "branch  "), branch(&v["stock"], "stock   "), v["same_words"],
            v["first_difference"].as_u64().map_or(String::new(), |n| format!(" (differ from word {n})")), v["same_calls"], v["same_state"], v["distance_bits"].as_f64().unwrap_or(0.)
        ),
        _ => v.as_object().map_or_else(String::new, |m| m.iter().filter(|(_, v)| !v.is_null()).map(|(k, v)| format!("{k}: {}", short(v))).collect::<Vec<_>>().join("\n")),
    }
}

fn sha(path: &str) -> Option<String> {
    let out = process::Command::new("sha256sum")
        .arg("--")
        .arg(path)
        .output()
        .ok()?;
    String::from_utf8(out.stdout)
        .ok()?
        .split_whitespace()
        .next()
        .map(str::to_owned)
}

fn main() -> Result<(), Box<dyn Error>> {
    let mut args = env::args().skip(1);
    let (Some(path), Some(traces)) = (args.next(), args.next()) else {
        return Err(USAGE.into());
    };
    let (mut journal, mut again, mut as_json, mut hash, mut layers) = (None, None, false, true, 0);
    let mut mapped = true;
    let (mut reuse, mut most, mut digest) = (Reuse::Aligned, 1024, false);
    let mut config = Config {
        context: 4096,
        ..Config::default()
    };
    while let Some(flag) = args.next() {
        let mut value = || args.next().ok_or_else(|| format!("{flag} needs a value"));
        match flag.as_str() {
            "--json" => as_json = true,
            "--no-hash" => hash = false,
            "--no-mmap" => mapped = false,
            "--digest" => digest = true,
            "--reuse-mb" => most = value()?.parse()?,
            "--reuse" => {
                reuse = match value()?.as_str() {
                    "off" => Reuse::Off,
                    "exact" => Reuse::Exact,
                    "aligned" => Reuse::Aligned,
                    other => return Err(format!("unknown way to reuse: {other}").into()),
                }
            }
            "--journal" => journal = Some(value()?),
            "--again" => again = Some(value()?),
            "--gpu-layers" => layers = value()?.parse()?,
            "--ctx" => config.context = value()?.parse()?,
            "--threads" => {
                config.threads = value()?.parse()?;
                config.batch_threads = config.threads;
            }
            _ => return Err(format!("unknown option {flag}\n{USAGE}").into()),
        }
    }
    // Read before the new journal is opened: it may be the same file.
    let old: Vec<Value> = match &again {
        Some(p) => fs::read_to_string(p)?
            .lines()
            .map(serde_json::from_str)
            .collect::<Result<_, _>>()?,
        None => Vec::new(),
    };
    let model_sha = if hash { sha(&path) } else { None };
    let mut journal = journal
        .map(|p| fs::OpenOptions::new().create(true).append(true).open(p))
        .transpose()?;
    let mut keep = |v: Value| -> io::Result<()> {
        if let Some(j) = journal.as_mut() {
            writeln!(j, "{v}")?;
            j.flush()?;
        }
        Ok(())
    };
    let load = if mapped {
        Model::load
    } else {
        Model::load_unmapped
    };
    let model = load(path.as_ref(), layers)?;
    let mut socrates = Socrates::new(&model, config, traces.into(), model_sha.clone())?;
    socrates.reuse(reuse, most << 20);
    let time = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs();
    keep(
        json!({"socrates": 1, "started": time, "model_sha256": model_sha, "version": env!("CARGO_PKG_VERSION"),
        "context": config.context, "micro_batch": config.micro_batch, "threads": config.threads, "gpu_layers": layers,
        "reuse": format!("{reuse:?}").to_lowercase(), "reuse_mb": most}),
    )?;

    let asked = old.iter().filter(|r| r["command"].is_string()).count();
    let (mut same, mut n) = (0, 0);
    let terminal = io::stdin().is_terminal() && again.is_none();
    let mut lines: Box<dyn Iterator<Item = io::Result<String>>> = if again.is_some() {
        Box::new(
            old.iter()
                .filter_map(|r| r["command"].as_str())
                .map(|s| Ok(s.to_owned()))
                .collect::<Vec<_>>()
                .into_iter(),
        )
    } else {
        Box::new(io::stdin().lock().lines())
    };
    loop {
        if terminal {
            print!("socrates> ");
            io::stdout().flush()?;
        }
        let Some(line) = lines.next().transpose()? else {
            break;
        };
        if line.trim().is_empty() || line.trim_start().starts_with('#') {
            continue;
        }
        let start = Instant::now();
        let read = Command::read(&line);
        let result = match &read {
            Ok(c) => socrates.ask(c).map_err(|e| e.to_string()),
            Err(e) => Err(e.clone()),
        };
        let took = start.elapsed().as_secs_f64();
        let mut row = match &result {
            Ok(v) => {
                json!({"n": n, "command": line.trim(), "result": v, "took": took})
            }
            Err(e) => {
                json!({"n": n, "command": line.trim(), "refused": e, "took": took})
            }
        };
        if reuse != Reuse::Off || again.is_some() {
            let s = socrates.spent();
            row["spent"] = json!({"asked": s.asked, "exact": s.exact, "partly": s.partly, "evicted": s.evicted, "words": s.words, "reading": s.reading,
                "saving": s.saving, "restoring": s.restoring, "kept": s.kept, "bytes": s.bytes, "most": s.most, "last": s.last});
        }
        if digest {
            row["digest"] = socrates.digest();
        }
        keep(row.clone())?;
        if let Some(before) = old.iter().filter(|r| r["command"].is_string()).nth(n) {
            let equal = plain(before["result"].clone()) == plain(row["result"].clone())
                && before["refused"] == row["refused"];
            same += usize::from(equal);
            println!("{} {line}", if equal { "same     " } else { "DIFFERENT" });
        } else if as_json {
            println!("{row}");
        } else {
            if !terminal {
                println!("socrates> {}", line.trim());
            }
            match (&read, &result) {
                (Ok(c), Ok(v)) => println!("{}", print(c, v)),
                (_, Err(e)) => println!("no: {e}"),
                _ => {}
            }
        }
        n += 1;
        if read == Ok(Command::Quit) {
            break;
        }
    }
    keep(json!({"ended": n}))?;
    if again.is_some() {
        println!("{same} of {asked} the same");
        if same != asked {
            process::exit(1);
        }
    }
    Ok(())
}
