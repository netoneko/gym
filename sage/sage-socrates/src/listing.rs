//! The path as a listing in the manner of a disassembler. For reading only: nothing takes it as input.

use serde_json::Value;
use std::fmt::Write;

/// `0.1344`, or `4096 values, 0.0624 0.3474 -2.2805 -0.3294 ...`.
fn values(v: &Value) -> String {
    let some = |v: &Value| {
        let v = v.as_array().into_iter().flatten().filter_map(Value::as_f64);
        v.map(|v| format!("{v:.4}")).collect::<Vec<_>>().join(" ")
    };
    match v["count"].as_u64() {
        Some(n) => format!("{n} values, {} ...", some(&v["first"])),
        None => some(v),
    }
}

/// One change that was made, in a line.
pub fn change(a: &Value) -> String {
    let (first, last) = (&a["words"][0], &a["words"][1]);
    let word = if first == last {
        format!("word {first}")
    } else {
        format!("words {first} to {last}")
    };
    format!(
        "{} at {word}: {} -> {}",
        a["what"].as_str().unwrap_or(""),
        values(&a["before"]),
        values(&a["after"])
    )
}

fn call(
    out: &mut String,
    n: &mut usize,
    op: &Value,
    args: &Value,
    receipt: &Value,
    ok: &Value,
    changed: bool,
) {
    let mut line = |what: &str, rest: String| {
        let _ = writeln!(out, "  {n:04}  {what:<11} {rest}");
        *n += 1;
    };
    line(
        "CALL",
        format!("{} {args}", op.as_str().unwrap_or("unknown")),
    );
    line(
        "RECEIVE",
        format!("{receipt}{}", if ok == true { "" } else { "  ; refused" }),
    );
    line(
        "TRANSITION",
        if changed {
            "tasks or page changed"
        } else {
            "none"
        }
        .into(),
    );
}

/// The recorded turn up to its end, then the branch, if there is one. Only what was measured.
pub fn path(
    name: &str,
    run: &Value,
    turn: usize,
    at: usize,
    points: &Value,
    branch: Option<&Value>,
) -> String {
    let mut out = format!(".path {name}\n");
    let _ = writeln!(
        out,
        "  ; recorded: case {}, seed {}, tool names {}",
        run["case"], run["seed"], run["names"]
    );
    let t = &run["turns"][turn];
    let mut n = 0;
    let mut line = |out: &mut String, what: &str, rest: String| {
        let _ = writeln!(out, "  {n:04}  {what:<11} {rest}");
        n += 1;
    };
    for (point, i) in points.as_object().into_iter().flatten() {
        line(
            &mut out,
            "OBSERVE",
            format!(
                "{point:<15} word {i}{}",
                if *i == at { "   ; <- here" } else { "" }
            ),
        );
    }
    line(
        &mut out,
        "DECODE",
        format!(
            "{} words, {:.1} s",
            t["output_ids"].as_array().map_or(0, Vec::len),
            t["seconds"].as_f64().unwrap_or(0.)
        ),
    );
    let mut before = &t["before"];
    let events = t["events"].as_array();
    if events.is_none_or(Vec::is_empty) {
        line(&mut out, "RETURN", t["message"]["content"].to_string());
    }
    for e in events.into_iter().flatten() {
        call(
            &mut out,
            &mut n,
            &e["op"],
            &e["args"],
            &e["receipt"],
            &e["ok"],
            e["after"] != *before,
        );
        before = &e["after"];
    }
    if let Some(b) = branch {
        let _ = writeln!(out, ".branch from word {at}, {}", b["choice"]);
        let mut n = 0;
        let mut line = |out: &mut String, what: &str, rest: String| {
            let _ = writeln!(out, "  {n:04}  {what:<11} {rest}");
            n += 1;
        };
        for a in b["applied"].as_array().into_iter().flatten() {
            line(&mut out, "PATCH", change(a));
        }
        line(
            &mut out,
            "DECODE",
            format!(
                "{} words, {:.1} s",
                b["words"].as_array().map_or(0, Vec::len),
                b["seconds"].as_f64().unwrap_or(0.)
            ),
        );
        let calls = b["calls"].as_array();
        if calls.is_none_or(Vec::is_empty) {
            line(
                &mut out,
                if b["action"] == "reply" {
                    "RETURN"
                } else {
                    "STOP"
                },
                if b["action"] == "reply" {
                    b["text"].to_string()
                } else {
                    b["action"].to_string()
                },
            );
        }
        for c in calls.into_iter().flatten() {
            call(
                &mut out,
                &mut n,
                &c["op"],
                &c["args"],
                &c["receipt"],
                &c["ok"],
                c["changed"] == true,
            );
        }
    }
    out.push_str(".end");
    out
}
