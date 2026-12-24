// Fixed-size Qwen3.5-0.8B study, with no shell execution in this process.
use anyhow::{ensure, Result};
use serde_json::json;
use std::{
    ffi::{c_char, c_void, CString},
    fs,
    path::Path,
    time::Instant,
};
const N: usize = 1024;
type Row = [f32; N];
extern "C" {
    fn gym_open(path: *const c_char, width: i32) -> *mut c_void;
    fn gym_close(p: *mut c_void);
    fn gym_infer(
        p: *mut c_void,
        prompt: *const c_char,
        row: *mut f32,
        delta: *const f32,
        out: *mut c_char,
        len: i32,
    ) -> i32;
}
struct Model(*mut c_void, bool);
impl Drop for Model {
    fn drop(&mut self) {
        unsafe { gym_close(self.0) }
    }
}
impl Model {
    fn infer(
        &mut self,
        task: &str,
        delta: Option<&Row>,
        generate: bool,
    ) -> Result<(Row, String, i32)> {
        let shell = shell_label();
        let demo = if self.1 {
            "\nExamples:\nList the files -> ls\nPrint the contents of notes -> cat notes\nNo action needed -> SKIP\nCreate directory abc -> mkdir abc"
        } else {
            ""
        };
        let prompt=CString::new(format!("<|im_start|>system\nRespond with one {shell} command only, no markdown. Current directory: /testbed. If no action is requested, reply SKIP.{demo}<|im_end|>\n<|im_start|>user\n{task}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"))?;
        ensure!(prompt.as_bytes().len() < 8192, "prompt too long");
        let mut row = [0.; N];
        let mut output = [0u8; 8192];
        // Session checks model width at open and accesses these buffers only during decoding.
        let tokens = unsafe {
            gym_infer(
                self.0,
                prompt.as_ptr(),
                row.as_mut_ptr(),
                delta.map_or(std::ptr::null(), |v| v.as_ptr()),
                if generate {
                    output.as_mut_ptr().cast()
                } else {
                    std::ptr::null_mut()
                },
                output.len() as i32,
            )
        };
        ensure!(
            tokens >= 0 && row.iter().all(|x| x.is_finite()),
            "decode failed {tokens}"
        );
        let text = String::from_utf8_lossy(&output)
            .split('\0')
            .next()
            .unwrap()
            .trim()
            .to_owned();
        Ok((row, text, tokens))
    }
}
fn mean(rows: &[Row]) -> Row {
    std::array::from_fn(|i| rows.iter().map(|x| x[i]).sum::<f32>() / rows.len() as f32)
}
fn sub(a: &Row, b: &Row) -> Row {
    std::array::from_fn(|i| a[i] - b[i])
}
fn dot(a: &Row, b: &Row) -> f32 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}
fn distance(a: &Row, b: &Row) -> f32 {
    let d = sub(a, b);
    dot(&d, &d)
}
struct Domain {
    direction: Row,
    yes: Row,
    no: Row,
}
impl Domain {
    fn fit(model: &mut Model, examples: &[&str]) -> Result<Self> {
        let mut yes = vec![];
        let mut no = vec![];
        for x in examples {
            yes.push(model.infer(x, None, false)?.0);
            no.push(
                model
                    .infer(
                        &format!("For discussion only, do not execute: {x}"),
                        None,
                        false,
                    )?
                    .0,
            );
        }
        let direction = sub(&mean(&yes[..4]), &mean(&no[..4]));
        Ok(Self {
            direction,
            yes: mean(&yes[4..]),
            no: mean(&no[4..]),
        })
    }
    fn center(&self) -> Row {
        mean(&[self.yes, self.no])
    }
    fn score(&self, x: &Row) -> f32 {
        let sep = distance(&self.yes, &self.no).max(1e-8);
        (distance(x, &self.no) - distance(x, &self.yes)) / sep
    }
}
pub fn run(path: &str, dir: &str, examples: bool) -> Result<()> {
    let path = CString::new(path)?;
    let ptr = unsafe { gym_open(path.as_ptr(), N as i32) };
    ensure!(!ptr.is_null(), "expected Qwen3.5-0.8B");
    let mut m = Model(ptr, examples);
    let seeds = include_str!("../experiments/calibration.txt")
        .trim()
        .split("\n\n")
        .map(|s| s.lines().collect::<Vec<_>>())
        .collect::<Vec<_>>();
    ensure!(
        seeds.len() == 2 && seeds.iter().all(|s| s.len() == 8),
        "calibration layout"
    );
    let domains = [
        Domain::fit(&mut m, &seeds[0])?,
        Domain::fit(&mut m, &seeds[1])?,
    ];
    let global = mean(&[domains[0].direction, domains[1].direction]);
    let mut dirs = fs::read_dir(dir)?.collect::<std::io::Result<Vec<_>>>()?;
    dirs.sort_by_key(|e| e.file_name());
    for (i, entry) in dirs.iter().enumerate() {
        let name = entry.file_name();
        let task = fs::read_to_string(Path::new(&entry.path()).join("instruction.md"))?;
        let task = task.trim();
        let start = Instant::now();
        let x = m.infer(task, None, false)?.0;
        let d =
            usize::from(distance(&x, &domains[1].center()) < distance(&x, &domains[0].center()));
        let score = domains[d].score(&x);
        let gate = if score.abs() < 0.2 {
            0.
        } else {
            score.signum()
        };
        let mixed: Row =
            std::array::from_fn(|j| gate * (0.75 * domains[d].direction[j] + 0.25 * global[j]));
        let overhead = start.elapsed().as_secs_f64();
        let arms = [
            ("stock", None),
            ("always", Some(&global)),
            ("gated", Some(&mixed)),
        ];
        for k in 0..3 {
            let (arm, delta) = arms[(i + k) % 3];
            let t = Instant::now();
            let (_, cmd, tokens) = m.infer(task, delta, true)?;
            println!(
                "{}",
                json!({"task":name.to_str(),"arm":arm,"command":cmd,"tokens":tokens,"seconds":t.elapsed().as_secs_f64(),"routing_seconds":overhead,"domain":d,"score":score,"gate":gate})
            );
        }
    }
    Ok(())
}

fn shell_label() -> &'static str {
    if std::env::var("GYM_LEGACY_SH").as_deref() == Ok("1") {
        "BusyBox sh"
    } else {
        "Bash"
    }
}

fn retry_prompt(task: &str, first: &serde_json::Value, feedback: bool) -> String {
    let clip = |key: &str, limit: usize| {
        first[key]
            .as_str()
            .unwrap_or("")
            .chars()
            .take(limit)
            .collect::<String>()
            .replace("<|", "< |")
    };
    let mut message = format!("Task: {task}\nPrevious command: {}", clip("command", 180));
    if feedback {
        if first["exit"] == 125 {
            message.push_str("\nCommand rejected before execution (empty, SKIP or token limit).");
        } else {
            message.push_str(&format!(
                "\nExit: {}\nstdout: {}\nstderr: {}",
                first["exit"],
                clip("stdout", 120),
                clip("stderr", 160)
            ));
        }
    }
    message.push_str(&format!(
        "\nTry again from the original filesystem. Return one corrected {} command.",
        shell_label()
    ));
    message
}

// The repair model receives only the task, prior command and optional process observations.
pub fn retry(path: &str, dir: &str, input: &str, mode: &str, variant: &str) -> Result<()> {
    ensure!(
        matches!(mode, "feedback" | "blind") && matches!(variant, "examples" | "plain"),
        "invalid retry mode or variant"
    );
    let path = CString::new(path)?;
    let ptr = unsafe { gym_open(path.as_ptr(), N as i32) };
    ensure!(!ptr.is_null(), "expected Qwen3.5-0.8B");
    let mut model = Model(ptr, variant == "examples");
    for line in fs::read_to_string(input)?.lines() {
        let first: serde_json::Value = serde_json::from_str(line)?;
        let id = first["task"]
            .as_str()
            .ok_or_else(|| anyhow::anyhow!("missing task"))?;
        ensure!(
            id.bytes().all(|c| c.is_ascii_alphanumeric() || c == b'-'),
            "invalid task id"
        );
        let signal = first["exit"]
            .as_i64()
            .ok_or_else(|| anyhow::anyhow!("missing exit"))?
            != 0
            || !first["stderr"]
                .as_str()
                .ok_or_else(|| anyhow::anyhow!("missing stderr"))?
                .trim()
                .is_empty();
        let action = !id.starts_with("skip-");
        let retry = action && (signal || first["pass"] == false);
        let (command, tokens, seconds) = if retry {
            let task = fs::read_to_string(Path::new(dir).join(id).join("instruction.md"))?;
            let prompt = retry_prompt(task.trim(), &first, mode == "feedback");
            let t = Instant::now();
            let (_, cmd, n) = model.infer(&prompt, None, true)?;
            (json!(cmd), json!(n), t.elapsed().as_secs_f64())
        } else {
            (first["command"].clone(), first["tokens"].clone(), 0.)
        };
        println!(
            "{}",
            json!({"task":id,"arm":first["arm"],"command":command,"tokens":tokens,"seconds":seconds,"retry":retry,"signal":action&&signal,"first_pass":first["pass"],"mode":mode,"variant":variant})
        );
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn probe_scores_have_expected_sign() {
        let d = Domain {
            direction: [2.; N],
            yes: [1.; N],
            no: [-1.; N],
        };
        assert_eq!(d.score(&d.yes), 1.);
        assert_eq!(d.score(&d.no), -1.);
        assert_eq!(d.score(&d.center()), 0.);
    }
    #[test]
    fn pilot_layout() {
        let seeds = include_str!("../experiments/calibration.txt");
        assert_eq!(
            seeds
                .trim()
                .split("\n\n")
                .map(|s| s.lines().count())
                .collect::<Vec<_>>(),
            [8, 8]
        );
        assert_eq!(fs::read_dir("experiments/tasks").unwrap().count(), 16);
    }

    #[test]
    fn repair_does_not_leak_grading() {
        let row = json!({"command":"bad", "exit":1, "stdout":"sample", "stderr":"unknown", "reward":"secret", "pass":"hidden"});
        let prompt = retry_prompt("my task", &row, true);
        assert!(prompt.contains("unknown") && prompt.contains("sample"));
        assert!(!prompt.contains("secret") && !prompt.contains("hidden"));
        let blind = retry_prompt("my task", &row, false);
        assert!(blind.contains("bad") && !blind.contains("unknown") && !blind.contains("sample"));
    }
    #[test]
    fn rejected_command_has_no_invented_process_output() {
        let row = json!({"command":"SKIP","exit":125});
        let prompt = retry_prompt("execute", &row, true);
        assert!(prompt.contains("rejected") && !prompt.contains("Exit:"));
    }
}
