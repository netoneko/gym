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
type RouteFn = unsafe extern "C" fn(*mut c_void, *const f32) -> *const f32;
extern "C" {
    fn gym_open(path: *const c_char, width: i32, threads: i32, batch_threads: i32) -> *mut c_void;
    fn gym_close(p: *mut c_void);
    fn gym_infer(
        p: *mut c_void,
        prompt: *const c_char,
        row: *mut f32,
        delta: *const f32,
        route: Option<RouteFn>,
        user: *mut c_void,
        out: *mut c_char,
        len: i32,
    ) -> i32;
}
/// Decode and prompt threads: GYM_THREADS (default 4, the pilot's) and
/// GYM_BATCH_THREADS (default GYM_THREADS). Thread count can change greedy output.
fn threads() -> Result<(i32, i32)> {
    let get = |key: &str, default: i32| -> Result<i32> {
        let n = std::env::var(key).map_or(Ok(default), |v| v.parse::<i32>())?;
        ensure!((1..=64).contains(&n), "invalid {key}");
        Ok(n)
    };
    let threads = get("GYM_THREADS", 4)?;
    Ok((threads, get("GYM_BATCH_THREADS", threads)?))
}
fn open(path: &str) -> Result<(Model, (i32, i32))> {
    let (t, tb) = threads()?;
    let path = CString::new(path)?;
    let ptr = unsafe { gym_open(path.as_ptr(), N as i32, t, tb) };
    ensure!(!ptr.is_null(), "expected Qwen3.5-0.8B");
    eprintln!("threads decode={t} prompt={tb}");
    Ok((Model(ptr, false), (t, tb)))
}
/// Routing done inside an arm's own prompt pass, from the unsteered layer-12 row.
struct Router<'a> {
    domains: &'a [Domain; 2],
    global: &'a Row,
    arm: &'static str,
    mixed: Row,
    routing: Option<(usize, f32, f32)>,
    seconds: f64,
}
fn route_row(domains: &[Domain; 2], x: &Row) -> (usize, f32, f32) {
    let d = usize::from(distance(x, &domains[1].center()) < distance(x, &domains[0].center()));
    let score = domains[d].score(x);
    let gate = if score.abs() < 0.2 {
        0.
    } else {
        score.signum()
    };
    (d, score, gate)
}
unsafe extern "C" fn route(user: *mut c_void, row: *const f32) -> *const f32 {
    // The C shim calls this synchronously during gym_infer; `user` is the Router
    // borrowed for that call and `row` holds exactly N floats (width checked at open).
    let r = unsafe { &mut *user.cast::<Router>() };
    let x = unsafe { &*row.cast::<Row>() };
    let t = Instant::now();
    let (d, score, gate) = route_row(r.domains, x);
    r.mixed =
        std::array::from_fn(|j| gate * (0.75 * r.domains[d].direction[j] + 0.25 * r.global[j]));
    r.routing = Some((d, score, gate));
    r.seconds = t.elapsed().as_secs_f64();
    match r.arm {
        "always" => r.global.as_ptr(),
        "gated" => r.mixed.as_ptr(),
        _ => std::ptr::null(),
    }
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
        router: Option<&mut Router>,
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
        // Session checks model width at open and accesses these buffers and the
        // router only during this call.
        let (hook, user) = match router {
            Some(r) => (Some(route as RouteFn), (r as *mut Router).cast()),
            None => (None, std::ptr::null_mut()),
        };
        let tokens = unsafe {
            gym_infer(
                self.0,
                prompt.as_ptr(),
                row.as_mut_ptr(),
                std::ptr::null(),
                hook,
                user,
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
    let (mut m, (threads, batch_threads)) = open(path)?;
    m.1 = examples;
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
    // No separate routing pass: each arm routes from its own unsteered row, and all
    // three must agree bit for bit before a row is written.
    let mut dirs = fs::read_dir(dir)?.collect::<std::io::Result<Vec<_>>>()?;
    dirs.sort_by_key(|e| e.file_name());
    for (i, entry) in dirs.iter().enumerate() {
        let name = entry.file_name();
        let task = fs::read_to_string(Path::new(&entry.path()).join("instruction.md"))?;
        let task = task.trim();
        let arms = ["stock", "always", "gated"];
        let mut seen: Option<(usize, f32, f32)> = None;
        for k in 0..3 {
            let arm = arms[(i + k) % 3];
            let mut router = Router {
                domains: &domains,
                global: &global,
                arm,
                mixed: [0.; N],
                routing: None,
                seconds: 0.,
            };
            let t = Instant::now();
            let (_, cmd, tokens) = m.infer(task, Some(&mut router), true)?;
            let seconds = t.elapsed().as_secs_f64();
            let (d, score, gate) = router
                .routing
                .ok_or_else(|| anyhow::anyhow!("no routing row"))?;
            if let Some((d0, s0, g0)) = seen {
                ensure!(
                    d0 == d && s0.to_bits() == score.to_bits() && g0 == gate,
                    "arms routed differently on {name:?}"
                );
            }
            seen = Some((d, score, gate));
            println!(
                "{}",
                json!({"task":name.to_str(),"arm":arm,"command":cmd,"tokens":tokens,"seconds":seconds,"routing_seconds":router.seconds,"domain":d,"score":score,"gate":gate,"threads":threads,"batch_threads":batch_threads})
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
    let (mut model, _) = open(path)?;
    model.1 = variant == "examples";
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
