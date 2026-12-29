mod akuma;
#[cfg(feature = "probe")]
mod experiment;
use anyhow::{bail, ensure, Result};
use std::{env, fs, process::Command};
mod agent;
mod inference;
#[cfg(feature = "probe")]
mod inference_workload;
#[cfg(feature = "probe")]
mod probe;
mod weights;

fn prepare(repo: &str) -> Result<()> {
    let git = |args: &[&str]| -> Result<String> {
        let o = Command::new("git").args(["-C", repo]).args(args).output()?;
        ensure!(o.status.success(), "{}", String::from_utf8_lossy(&o.stderr));
        Ok(String::from_utf8(o.stdout)?)
    };
    let rev = git(&["rev-parse", "HEAD"])?;
    let rows = git(&["show", &format!("{}:userspace/box/README.md", rev.trim())])?;
    let examples = rows
        .lines()
        .filter(|s| s.starts_with("box "))
        .take(9)
        .collect::<Vec<_>>();
    let mut hints = String::new();
    for row in rows.lines().filter(|s| s.starts_with("| `box ")) {
        let cmd = row.split('`').nth(1).unwrap();
        if matches!(
            cmd.split_whitespace().nth(1),
            Some("images" | "show" | "use" | "build" | "open")
        ) {
            hints += &format!("{} # {}\n", cmd, row.rsplit('|').nth(1).unwrap().trim());
        }
    }
    ensure!(
        examples.len() == 9 && hints.lines().count() == 5,
        "unexpected Akuma README"
    );
    fs::write("examples.txt", examples.join("\n") + "\n")?;
    fs::write("hints.txt", hints)?;
    print!("{rev}");
    Ok(())
}
fn main() -> Result<()> {
    let args = env::args().skip(1).collect::<Vec<_>>();
    let a = args.iter().map(String::as_str).collect::<Vec<_>>();
    #[cfg(feature = "probe")]
    if matches!(a.as_slice(), ["probe" | "experiment" | "retry", ..] | ["speed", _, ..] if a[0] != "speed" || a[1] != "--backend")
    {
        probe::backend()?;
    }
    match a.as_slice(){
 ["prepare"]=>prepare("../akuma"),["prepare",path]=>prepare(path),
 ["agent",tasks @ ..] if !tasks.is_empty()=>agent::interactive(tasks),
 ["bench",label,split,mode]=>agent::bench(label,split,mode),
 ["replay"]=>agent::replay(),
 ["akuma-grade",input]=>akuma::grade(input),
 ["plan","-f",file]=>weights::run(file,None),
 ["build","-f",file,"-o",out]=>weights::run(file,Some(out)),
 #[cfg(feature="probe")]
 ["probe",model,prompt]=>probe::run(model,prompt),
 #[cfg(feature="probe")]
 ["probe-gaps",model,prompt,deltas]=>probe::gaps(model,prompt,deltas),
 #[cfg(feature="probe")]
 ["speed",model,n]=>probe::speed(model,n,None),
 #[cfg(feature="probe")]
 ["speed",model,n,batch]=>probe::speed(model,n,Some(batch)),
 #[cfg(feature="probe")]
 ["experiment",model,dir]=>experiment::run(model,dir,false),
 #[cfg(feature="probe")]
 ["experiment",model,dir,"examples"]=>experiment::run(model,dir,true),
 #[cfg(feature="probe")]
 ["retry",model,dir,input,mode,variant]=>experiment::retry(model,dir,input,mode,variant),
 ["speed","--backend",engine,model,n]=>inference::run(engine,model,n,None),
 ["infer","--backend",engine,model,n,prompts]=>inference::run(engine,model,n,Some(prompts)),
 ["inspect",model]=>weights::inspect(model),
 _=>bail!("gym prepare [repo] | agent TASK... | bench LABEL dev|test plain|docs|route | replay | akuma-grade PREDICTIONS | speed MODEL THREADS [PROMPT_THREADS] | speed --backend llama|cera MODEL THREADS | infer --backend llama|cera MODEL THREADS PROMPTS | inspect MODEL | plan -f FILE | build -f FILE -o OUTPUT | probe MODEL PROMPT | probe-gaps MODEL PROMPT DELTAS | experiment MODEL TASK_DIR [examples] | retry MODEL TASK_DIR SCORES feedback|blind examples|plain (feature probe)")
 }
}
