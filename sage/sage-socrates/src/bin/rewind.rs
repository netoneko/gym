#![forbid(unsafe_code)]
//! In: `{"id": .., "prompt": [ids], "output": [ids], "at": [0, 12, ..], "seeds": [from, to]}` a line. Out: a line for each try.

use sage::{Config, Model};
use sage_socrates::rewind::Rewind;
use serde_json::Value;
use std::{
    env,
    io::{self, BufRead, Write},
};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = env::args().skip(1);
    let path = args
        .next()
        .ok_or("Usage: rewind MODEL [--gpu-layers N] [--threads N] [--no-mmap]")?;
    let (mut layers, mut mapped) = (0, true);
    let mut config = Config {
        context: 4096,
        ..Config::default()
    };
    while let Some(flag) = args.next() {
        let mut value = || args.next().ok_or_else(|| format!("{flag} needs a value"));
        match flag.as_str() {
            "--no-mmap" => mapped = false,
            "--gpu-layers" => layers = value()?.parse()?,
            "--threads" => {
                config.threads = value()?.parse()?;
                config.batch_threads = config.threads;
            }
            _ => return Err(format!("unknown option {flag}").into()),
        }
    }
    let load = if mapped {
        Model::load
    } else {
        Model::load_unmapped
    };
    let model = load(path.as_ref(), layers)?;
    let mut rewind = Rewind::new(&model, config)?;
    for line in io::stdin().lock().lines() {
        let row: Value = serde_json::from_str(&line?)?;
        let ids = |k: &str| serde_json::from_value::<Vec<i32>>(row[k].clone());
        let (prompt, output) = (ids("prompt")?, ids("output")?);
        let [from, to]: [u64; 2] = serde_json::from_value(row["seeds"].clone())?;
        for at in serde_json::from_value::<Vec<usize>>(row["at"].clone())? {
            for mut one in rewind.from(&prompt, &output, at, from..to)? {
                one["id"] = row["id"].clone();
                println!("{one}");
            }
            io::stdout().flush()?;
        }
    }
    Ok(())
}
