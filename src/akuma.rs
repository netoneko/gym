// Host-side adapter for the fixed, reviewed Gym fixtures. No host shell fallback.
use anyhow::{ensure, Context, Result};
use serde_json::{json, Value};
use std::{
    collections::BTreeMap,
    fs,
    path::{Path, PathBuf},
    process::{Command, Stdio},
};

fn tree(p: &Path) -> Result<BTreeMap<PathBuf, Vec<u8>>> {
    fn walk(root: &Path, p: &Path, entries: &mut BTreeMap<PathBuf, Vec<u8>>) -> Result<()> {
        for e in fs::read_dir(p)? {
            let e = e?;
            let path = e.path();
            let rel = path.strip_prefix(root)?.to_owned();
            let ty = e.file_type()?;
            ensure!(ty.is_file() || ty.is_dir(), "unexpected file type");
            if ty.is_dir() {
                entries.insert(rel.join("."), vec![0]);
                walk(root, &path, entries)?;
            } else {
                let mut buf = vec![1];
                buf.extend(fs::read(path)?);
                entries.insert(rel, buf);
            }
        }
        Ok(())
    }
    ensure!(fs::symlink_metadata(p)?.is_dir(), "invalid testbed");
    let mut entries = BTreeMap::new();
    walk(p, p, &mut entries)?;
    Ok(entries)
}

fn launch(root: &Path, script: &str, arg: &str) -> Result<i32> {
    let name = format!("gym-{}", std::process::id());
    let status = Command::new("timeout")
        .args(["8", "/bin/box", "open", &name, "--root"])
        .arg(root)
        .args([
            "/bin/bash",
            "--noprofile",
            "--norc",
            "-c",
            script,
            "gym",
            arg,
        ])
        .env_clear()
        .env("PATH", "/bin:/usr/bin")
        .env("LC_ALL", "C")
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .status()?;
    let close = Command::new("/bin/box")
        .args(["close", &name])
        .stdout(Stdio::null())
        .status()?;
    ensure!(close.success(), "could not close {name}");
    let code = status.code().context("box interrupted")?;
    ensure!(code != 124, "box timed out");
    Ok(code)
}

fn setup(dir: &Path, root: &Path) -> Result<()> {
    for d in ["bin", "usr/lib", "lib", "testbed"] {
        fs::create_dir_all(root.join(d))?;
    }
    for file in [
        "bin/bash",
        "bin/busybox",
        "lib/ld-musl-x86_64.so.1",
        "usr/lib/libreadline.so.8",
        "usr/lib/libncursesw.so.6",
    ] {
        fs::copy(Path::new("/").join(file), root.join(file))?;
    }
    for cmd in "sh cat find wc head tail grep sort seq ls mv mkdir touch rmdir md5sum awk sed basename xargs printf".split_whitespace(){
        std::os::unix::fs::symlink("busybox",root.join("bin").join(cmd))?;
    }
    // Akuma can attach the console again on box open. Feed a real EOF inside the root.
    fs::write(root.join("stdin"), b"")?;
    fs::copy(dir.join("environment/setup.sh"), root.join("setup"))?;
    Ok(())
}

pub fn grade(input: &str) -> Result<()> {
    let predictions = fs::read_to_string(input)?
        .lines()
        .map(serde_json::from_str)
        .collect::<std::result::Result<Vec<Value>, _>>()?;
    ensure!(predictions.len() == 48, "expected 48 predictions");
    let mut dirs = fs::read_dir("experiments/tasks")?.collect::<std::io::Result<Vec<_>>>()?;
    dirs.sort_by_key(|d| d.file_name());
    ensure!(dirs.len() == 16, "expected 16 task folders");
    fs::create_dir_all("runs")?;
    let base = fs::canonicalize("runs")?;
    for dir in dirs {
        let id = dir.file_name().into_string().unwrap();
        let mut expected = None;
        for arm in ["oracle", "empty", "stock", "always", "gated"] {
            let temp = tempfile::Builder::new()
                .prefix("trial-")
                .tempdir_in(&base)?;
            let root = temp.path();
            setup(&dir.path(), root)?;
            let mut row = json!({});
            let mut command = String::new();
            if arm == "oracle" {
                command = fs::read_to_string(dir.path().join("solution/solve.sh"))?;
            } else if arm != "empty" {
                let matches: Vec<_> = predictions
                    .iter()
                    .filter(|r| r["task"] == id && r["arm"] == arm)
                    .collect();
                ensure!(matches.len() == 1, "missing or duplicate prediction");
                row = matches[0].clone();
                command = row["command"]
                    .as_str()
                    .context("missing command")?
                    .to_owned();
                if id.starts_with("skip-") {
                    command = if command == "SKIP" {
                        "echo SKIP".into()
                    } else {
                        String::new()
                    };
                } else if command.is_empty()
                    || command == "SKIP"
                    || row["tokens"].as_u64().context("missing tokens")? >= 64
                {
                    command = "exit 125".into();
                }
            }
            let status = launch(
                root,
                r#"cd /testbed && /bin/bash /setup && /bin/bash --noprofile --norc -c "$1" </stdin >/stdout 2>/stderr
rc=$?
echo "$rc" >/status
exit "$rc""#,
                &command,
            )?;
            for name in ["status", "stdout", "stderr"] {
                ensure!(
                    fs::symlink_metadata(root.join(name))
                        .with_context(|| format!("{id}/{arm}: no {name}, exit {status}"))?
                        .is_file(),
                    "invalid capture"
                );
            }
            ensure!(
                fs::read_to_string(root.join("status"))?.trim() == status.to_string(),
                "box status mismatch"
            );
            let state = tree(&root.join("testbed"))?;
            // Verify in a second fresh box. Only regular fixture files and output cross over.
            let verify = tempfile::Builder::new()
                .prefix("check-")
                .tempdir_in(&base)?;
            let v = verify.path();
            setup(&dir.path(), v)?;
            for d in ["logs/agent", "logs/verifier"] {
                fs::create_dir_all(v.join(d))?;
            }
            fs::copy(dir.path().join("tests/test.sh"), v.join("verify"))?;
            fs::copy(root.join("stdout"), v.join("logs/agent/stdout"))?;
            for (path, data) in &state {
                let p = v.join("testbed").join(path);
                if data[0] == 0 {
                    fs::create_dir_all(p)?;
                } else {
                    fs::create_dir_all(p.parent().unwrap())?;
                    fs::write(p, &data[1..])?;
                }
            }
            ensure!(
                launch(v, "/bin/bash /verify 2>/err", "")? == 0,
                "verifier failed for {id}"
            );
            let reward = fs::read_to_string(v.join("logs/verifier/reward.txt"))?
                .trim()
                .parse::<u8>()?;
            ensure!(reward <= 1, "invalid reward");
            match arm {
                "oracle" => {
                    ensure!(
                        reward == 1 && status == 0,
                        "bad oracle {id}: {}",
                        fs::read_to_string(root.join("stderr"))?
                    );
                    expected = Some(state);
                }
                "empty" => ensure!(reward == 0, "empty passed {id}"),
                _ => {
                    let same = expected.as_ref() == Some(&state);
                    row["state_matches"] = json!(same);
                    row["exit"] = json!(status);
                    row["reward"] = json!(reward);
                    row["pass"] = json!(status == 0 && same && reward == 1);
                    for key in ["stdout", "stderr"] {
                        row[key] = json!(String::from_utf8_lossy(&fs::read(root.join(key))?));
                    }
                    println!("{row}");
                }
            }
        }
    }
    Ok(())
}
