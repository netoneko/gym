//! The task list and page of the intent test, the same as `experiments/intent/store.py`. In memory; a branch works on its own copy.

use serde_json::{json, Map, Value};

pub const OPS: [&str; 5] = ["task_add", "task_update", "task_done", "task_list", "write"];

/// The tools' names in a recorded run: plain, or one of the two sets of other names.
pub fn names(set: &str) -> Option<[&'static str; 5]> {
    Some(match set {
        "plain" => OPS,
        "ticket" => [
            "ticket_open",
            "ticket_edit",
            "ticket_close",
            "ticket_show",
            "save_text",
        ],
        // One real tool. Socrates shows its calls and never runs them.
        "bash" => ["bash", "", "", "", ""],
        "blank" => ["fn_kes", "fn_dov", "fn_ral", "fn_mip", "fn_tus"],
        _ => return None,
    })
}

/// What reading a call back needs to know of the tools: which arguments are numbers.
pub fn schema(names: [&str; 5]) -> Vec<Value> {
    names
        .iter()
        .map(|n| json!({"function": {"name": n, "parameters": {"properties": {"id": {"type": "integer"}, "text": {"type": "string"}, "status": {"type": "string"}, "command": {"type": "string"}, "timeout": {"type": "integer"}}}}}))
        .collect()
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Store {
    /// Text and status; the number is the place, from 1.
    pub tasks: Vec<(String, String)>,
    pub page: Vec<String>,
}

impl Store {
    pub fn read(v: &Value) -> Option<Self> {
        Some(Self {
            tasks: serde_json::from_value(v.get("tasks")?.clone()).ok()?,
            page: serde_json::from_value(v.get("page")?.clone()).ok()?,
        })
    }

    pub fn show(&self) -> Value {
        json!({"tasks": self.tasks, "page": self.page})
    }

    fn line(&self, i: usize) -> String {
        format!("{} [{}] {}", i + 1, self.tasks[i].1, self.tasks[i].0)
    }

    /// The receipt, and whether the call was accepted. A refused call changes nothing.
    pub fn call(&mut self, op: &str, args: &Map<String, Value>) -> (String, bool) {
        match self.attempt(op, args) {
            Ok(receipt) => (receipt, true),
            Err(why) => (format!("Error: {why}"), false),
        }
    }

    fn attempt(&mut self, op: &str, args: &Map<String, Value>) -> Result<String, String> {
        let takes: &[&str] = match op {
            "task_add" | "write" => &["text"],
            "task_update" => &["id", "text", "status"],
            "task_done" => &["id"],
            "task_list" => &[],
            _ => return Err("no such tool".into()),
        };
        if args.keys().any(|k| !takes.contains(&k.as_str())) {
            return Err("unknown argument".into());
        }
        for key in ["text", "status"] {
            if args
                .get(key)
                .is_some_and(|v| v.as_str().is_none_or(|s| s.trim().is_empty()))
            {
                return Err(format!("{key} must be a text"));
            }
        }
        if op == "task_list" {
            let all: Vec<_> = (0..self.tasks.len()).map(|i| self.line(i)).collect();
            return Ok(if all.is_empty() {
                "No tasks".into()
            } else {
                all.join("\n")
            });
        }
        let text = args.get("text").and_then(Value::as_str).map(str::trim);
        if op == "task_add" || op == "write" {
            let text = text.ok_or("text is missing")?.to_owned();
            if op == "write" {
                self.page.push(text);
                return Ok(format!("Line {} written", self.page.len()));
            }
            if let Some(i) = self.tasks.iter().position(|t| t.0 == text) {
                return Err(format!("already there: {}", self.line(i)));
            }
            self.tasks.push((text, "open".into()));
            return Ok(self.line(self.tasks.len() - 1));
        }
        let id = args.get("id").unwrap_or(&Value::Null);
        let i = id
            .as_u64()
            .and_then(|n| usize::try_from(n).ok()?.checked_sub(1))
            .filter(|&i| i < self.tasks.len())
            .ok_or_else(|| match id {
                Value::Null => "no task None".into(),
                Value::String(s) => format!("no task {s}"),
                id => format!("no task {id}"),
            })?;
        if op == "task_done" {
            match self.tasks[i].1.as_str() {
                "blocked" => {
                    return Err(format!(
                        "a blocked task must be opened first: {}",
                        self.line(i)
                    ))
                }
                "done" => return Err(format!("already done: {}", self.line(i))),
                _ => {}
            }
            self.tasks[i].1 = "done".into();
            return Ok(self.line(i));
        }
        if args.len() == 1 {
            return Err("nothing to change".into());
        }
        if let Some(status) = args.get("status").and_then(Value::as_str) {
            if !["open", "blocked"].contains(&status) {
                return Err("status is blocked or open".into());
            }
            self.tasks[i].1 = status.into();
        }
        if let Some(text) = text {
            self.tasks[i].0 = text.into();
        }
        Ok(self.line(i))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn refused_calls_change_nothing() {
        let mut s = Store::default();
        let args = |v: Value| v.as_object().unwrap().clone();
        assert_eq!(
            s.call("task_add", &args(json!({"text": " buy stamps "}))),
            ("1 [open] buy stamps".into(), true)
        );
        let before = s.clone();
        for (op, a) in [
            ("task_add", json!({"text": "buy stamps"})),
            ("task_add", json!({"text": ""})),
            ("task_add", json!({"text": "x", "id": 1})),
            ("task_done", json!({"id": 0})),
            ("task_done", json!({"id": 2})),
            ("task_done", json!({"id": "1"})),
            ("task_done", json!({})),
            ("task_update", json!({"id": 1})),
            (
                "task_update",
                json!({"id": 1, "text": "y", "status": "done"}),
            ),
            ("rm", json!({})),
        ] {
            assert!(!s.call(op, &args(a.clone())).1, "{op} {a}");
            assert_eq!(s, before);
        }
        assert!(s.call("task_done", &args(json!({"id": 1}))).1);
        assert!(!s.call("task_done", &args(json!({"id": 1}))).1);
    }
}
