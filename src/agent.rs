use anyhow::{bail, ensure, Context, Result};
use serde_json::{json, Value as V};
use std::{
    io::{self, Write},
    process::{Command, Stdio},
    time::{Duration, Instant},
};
const BASE:&str="Operate Akuma Linux via one /bin/bash command at a time.\nReturn JSON {\"command\":\"...\"} only. Execute the task directly. Use an empty command when done.\nEach command starts in the original directory. Never use sudo.\n";
const ROUTE:&str="Translate the request to the shortest correct Unix shell command. Output JSON {\"command\":\"...\"} only. Example: list files -> {\"command\":\"ls\"}. After successful execution return {\"command\":\"\"}.\n";
fn start(task: &str, mode: &str) -> Result<Vec<V>> {
    let mut s = match mode {
        "plain" | "docs" => BASE,
        "route" => ROUTE,
        _ => bail!("unknown mode"),
    }
    .to_owned();
    let routed = mode == "route"
        && ["box", "container", "image", "docker"]
            .iter()
            .any(|w| task.to_lowercase().contains(w));
    if mode == "docs" || routed {
        s += &std::fs::read_to_string("examples.txt")?;
    }
    if routed {
        s += &std::fs::read_to_string("hints.txt")?;
    }
    Ok(vec![
        json!({"role":"system","content":s}),
        json!({"role":"user","content":task}),
    ])
}
fn parse(response: &V) -> Result<String> {
    let choice = &response["choices"][0];
    ensure!(choice["finish_reason"] == "stop", "incomplete response");
    let obj: V = serde_json::from_str(
        choice["message"]["content"]
            .as_str()
            .context("missing content")?,
    )?;
    ensure!(
        obj.as_object().is_some_and(|o| o.len() == 1),
        "invalid action"
    );
    Ok(obj["command"]
        .as_str()
        .context("invalid command")?
        .to_owned())
}
fn step(messages: &mut Vec<V>) -> Result<(Result<String>, V)> {
    let body = json!({"messages":messages,"model":"local","temperature":0,"max_tokens":128,
 "chat_template_kwargs":{"enable_thinking":false},"response_format":{"type":"json_schema","json_schema":{"name":"bash","schema":{"type":"object","properties":{"command":{"type":"string"}},"required":["command"],"additionalProperties":false}}}});
    let res = ureq::post("http://127.0.0.1:8099/v1/chat/completions")
        .config()
        .timeout_global(Some(Duration::from_secs(90)))
        .build()
        .header("Content-Type", "application/json")
        .send(body.to_string())?
        .body_mut()
        .read_to_string()?;
    let r: V = serde_json::from_str(&res)?;
    messages.push(json!({"role":"assistant","content":r["choices"][0]["message"]["content"]}));
    Ok((parse(&r), r))
}
fn tasks() -> V {
    serde_json::from_str(include_str!("../tasks.json")).unwrap()
}
pub fn bench(label: &str, split: &str, mode: &str) -> Result<()> {
    ensure!(matches!(split, "dev" | "test"), "unknown split");
    let data = tasks();
    let cases = data[split].as_array().unwrap();
    let mut hits = 0;
    for row in cases {
        let t = Instant::now();
        let task = row[0].as_str().unwrap();
        let expected = &row[1];
        let (answer, r) = step(&mut start(task, mode)?)?;
        let command = answer.unwrap_or_else(|e| e.to_string());
        let hit = expected == command.trim();
        hits += usize::from(hit);
        println!(
            "{}",
            json!({"label":label,"split":split,"mode":mode,"task":task,"command":command,"expected":expected,"hit":hit,"seconds":t.elapsed().as_secs_f64(),"usage":r["usage"],"timings":r["timings"]})
        );
    }
    eprintln!("{label} {split} {mode} {hits}/{}", cases.len());
    Ok(())
}
fn run(tasks: &[&str], mut shell: impl FnMut(&str) -> Result<(i32, String)>) -> Result<()> {
    let sequence = tasks.len() > 1;
    let mut previous = String::new();
    for task in tasks {
        let mut m = start(task, "route")?;
        if sequence && task.to_lowercase().contains("previous output") && !previous.is_empty() {
            m[1]["content"] = json!(format!("{task}\nPrevious output:\n{previous}"));
        }
        for i in 0..5 {
            let cmd = step(&mut m)?.0?;
            if cmd.trim().is_empty() {
                ensure!(!sequence, "empty step");
                return Ok(());
            }
            let (status, out) = shell(&cmd)?;
            previous = out
                .chars()
                .skip(
                    out.chars()
                        .count()
                        .saturating_sub(if sequence { 500 } else { 800 }),
                )
                .collect();
            if sequence {
                ensure!(status == 0, "command failed");
                break;
            }
            m.push(json!({"role":"user","content":format!("exit {status}\n{previous}")}));
            ensure!(i < 4, "step limit");
        }
    }
    Ok(())
}
pub fn interactive(tasks: &[&str]) -> Result<()> {
    run(tasks, |cmd| {
        print!("{cmd:?}\nRun in this environment? [y/N] ");
        io::stdout().flush()?;
        let mut s = String::new();
        io::stdin().read_line(&mut s)?;
        ensure!(s.trim() == "y", "declined");
        let o = Command::new("timeout")
            .args(["20", "/bin/bash", "-c", cmd])
            .stdin(Stdio::null())
            .output()?;
        let output = String::from_utf8_lossy(&[o.stdout, o.stderr].concat()).into_owned();
        println!("{output:?}");
        Ok((o.status.code().unwrap_or(-1), output))
    })
}
pub fn replay() -> Result<()> {
    let data = tasks();
    for planned in [false, true] {
        for case in data["replay"].as_array().unwrap() {
            let prompts = if planned {
                case[1]
                    .as_array()
                    .unwrap()
                    .iter()
                    .map(|v| v.as_str().unwrap())
                    .collect()
            } else {
                vec![case[0][0].as_str().unwrap()]
            };
            let mut script = case[0][1].as_array().unwrap().iter();
            let result = run(&prompts, |cmd| {
                let pair = script.next().context("extra command")?;
                ensure!(pair[0] == cmd, "unexpected command {cmd:?}");
                Ok((0, pair[1].as_str().unwrap().into()))
            });
            println!(
                "{}",
                json!({"tasks":prompts,"pass":result.is_ok()&&script.len()==0,"error":result.err().map(|e|e.to_string())})
            );
        }
    }
    Ok(())
}
#[test]
fn reject_bad_actions() {
    for text in [r#"{"command":42}"#, r#"{"command":"ls","other":1}"#] {
        assert!(
            parse(&json!({"choices":[{"finish_reason":"stop","message":{"content":text}}]}))
                .is_err()
        );
    }
}
