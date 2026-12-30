//! Bonsai's conversation format (the Qwen 3.5 template): messages to prompt text, and written text back to a reply.

use serde_json::{json, Map, Value};
use std::fmt::Write;

#[derive(Debug, PartialEq, Eq)]
pub enum Error {
    /// No user message to answer.
    NoRequest,
    /// A role or a content the template does not have.
    Message(usize),
}

const BEFORE_TOOLS: &str = "# Tools\n\nYou have access to the following functions:\n\n<tools>";
const AFTER_TOOLS: &str = "\n</tools>\n\nIf you choose to call a function ONLY reply in the following format with NO suffix:\n\n<tool_call>\n<function=example_function_name>\n<parameter=example_parameter_1>\nvalue_1\n</parameter>\n<parameter=example_parameter_2>\nThis is the value for the second parameter\nthat can span\nmultiple lines\n</parameter>\n</function>\n</tool_call>\n\n<IMPORTANT>\nReminder:\n- Function calls MUST follow the specified format: an inner <function=...></function> block must be nested within <tool_call></tool_call> XML tags\n- Required parameters MUST be specified\n- You may provide optional reasoning for your function call in natural language BEFORE the function call, but NOT after\n- If there is no function call available, answer the question like normal with your current knowledge and do not tell the user about function calls\n</IMPORTANT>";

/// The whole prompt, up to and including the opened thought.
///
/// # Errors
/// When there is no request to answer, or a message the template cannot show.
pub fn render(messages: &[Value], tools: &[Value]) -> Result<String, Error> {
    let texts = messages
        .iter()
        .enumerate()
        .map(|(i, m)| content(m).ok_or(Error::Message(i)))
        .collect::<Result<Vec<_>, _>>()?;
    let role = |i: usize| messages.get(i).and_then(|m| m["role"].as_str());
    // Thoughts are kept only after the last real request.
    let request = (0..messages.len())
        .rev()
        .find(|&i| {
            role(i) == Some("user")
                && !(texts[i].starts_with("<tool_response>")
                    && texts[i].ends_with("</tool_response>"))
        })
        .ok_or(Error::NoRequest)?;
    let mut out = String::new();
    let system = (role(0) == Some("system")).then(|| texts[0].as_str());
    if !tools.is_empty() {
        out.push_str("<|im_start|>system\n");
        out.push_str(BEFORE_TOOLS);
        for tool in tools {
            out.push('\n');
            spaced(&described(tool), &mut out);
        }
        out.push_str(AFTER_TOOLS);
        if let Some(text) = system.filter(|t| !t.is_empty()) {
            out.push_str("\n\n");
            out.push_str(text);
        }
        out.push_str("<|im_end|>\n");
    } else if let Some(text) = system {
        block(&mut out, "system", text);
    }
    for (i, (message, text)) in messages.iter().zip(&texts).enumerate() {
        match role(i) {
            Some("system") if i == 0 => {}
            Some("user") => block(&mut out, "user", text),
            Some("assistant") => assistant(&mut out, message, text, i > request),
            Some("tool") => {
                if i > 0 && role(i - 1) != Some("tool") {
                    out.push_str("<|im_start|>user");
                }
                let _ = write!(out, "\n<tool_response>\n{text}\n</tool_response>");
                if role(i + 1) != Some("tool") {
                    out.push_str("<|im_end|>\n");
                }
            }
            _ => return Err(Error::Message(i)),
        }
    }
    out.push_str("<|im_start|>assistant\n<think>\n");
    Ok(out)
}

fn block(out: &mut String, role: &str, text: &str) {
    let _ = write!(out, "<|im_start|>{role}\n{text}<|im_end|>\n");
}

fn assistant(out: &mut String, message: &Value, text: &str, recent: bool) {
    let (thought, text) = match message["reasoning_content"].as_str() {
        Some(thought) => (thought, text),
        None => split_thought(text).unwrap_or(("", text)),
    };
    out.push_str("<|im_start|>assistant\n");
    if recent {
        let _ = write!(out, "<think>\n{}\n</think>\n\n", thought.trim());
    }
    out.push_str(text);
    for (n, call) in message["tool_calls"]
        .as_array()
        .into_iter()
        .flatten()
        .enumerate()
    {
        let call = call.get("function").unwrap_or(call);
        if n > 0 {
            out.push('\n');
        } else if !text.trim().is_empty() {
            out.push_str("\n\n");
        }
        let _ = writeln!(
            out,
            "<tool_call>\n<function={}>",
            call["name"].as_str().unwrap_or_default()
        );
        // Clients send the arguments as JSON inside a string.
        let parsed = call["arguments"]
            .as_str()
            .and_then(|a| serde_json::from_str(a).ok());
        if let Value::Object(arguments) = parsed.as_ref().unwrap_or(&call["arguments"]) {
            for (name, value) in arguments {
                let _ = writeln!(out, "<parameter={name}>");
                match value {
                    Value::String(s) => out.push_str(s),
                    // The template prints these the way Python does.
                    Value::Bool(b) => out.push_str(if *b { "True" } else { "False" }),
                    Value::Null => out.push_str("None"),
                    other => spaced(other, out),
                }
                out.push_str("\n</parameter>\n");
            }
        }
        out.push_str("</function>\n</tool_call>");
    }
    out.push_str("<|im_end|>\n");
}

fn content(message: &Value) -> Option<String> {
    let text = match &message["content"] {
        Value::Null => String::new(),
        Value::String(s) => s.clone(),
        Value::Array(parts) => parts
            .iter()
            .map(|p| p["text"].as_str())
            .collect::<Option<String>>()?,
        _ => return None,
    };
    Some(text.trim().to_owned())
}

/// The server gives a tool without a description an empty one.
fn described(tool: &Value) -> Value {
    let f = &tool["function"];
    let mut function = Map::new();
    function.insert("name".into(), f["name"].clone());
    function.insert(
        "description".into(),
        f.get("description").cloned().unwrap_or_else(|| json!("")),
    );
    function.insert(
        "parameters".into(),
        f.get("parameters").cloned().unwrap_or_else(|| json!({})),
    );
    json!({"type": "function", "function": function})
}

/// JSON with a space after `,` and `:`, as the template writes it.
fn spaced(value: &Value, out: &mut String) {
    match value {
        Value::Object(map) => {
            out.push('{');
            for (i, (k, v)) in map.iter().enumerate() {
                if i > 0 {
                    out.push_str(", ");
                }
                let _ = write!(out, "{}: ", Value::from(k.as_str()));
                spaced(v, out);
            }
            out.push('}');
        }
        Value::Array(items) => {
            out.push('[');
            for (i, v) in items.iter().enumerate() {
                if i > 0 {
                    out.push_str(", ");
                }
                spaced(v, out);
            }
            out.push(']');
        }
        other => {
            let _ = write!(out, "{other}");
        }
    }
}

fn split_thought(text: &str) -> Option<(&str, &str)> {
    let (before, after) = text.split_once("</think>")?;
    let thought = before.rsplit("<think>").next().unwrap_or(before);
    Some((thought.trim_matches('\n'), after.trim_start_matches('\n')))
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Call {
    pub name: String,
    pub arguments: Map<String, Value>,
}

/// What the model wrote after the prompt.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Reply {
    pub thought: String,
    pub text: String,
    pub calls: Vec<Call>,
    /// A call was begun that does not follow the format. Never run such a reply.
    pub malformed: bool,
}

/// Read a reply back. `tools` says which arguments are not text.
#[must_use]
pub fn parse(written: &str, tools: &[Value]) -> Reply {
    let mut reply = Reply::default();
    let Some((thought, rest)) = split_thought(written) else {
        // Still thinking when it ended.
        written.trim().clone_into(&mut reply.thought);
        return reply;
    };
    thought.trim().clone_into(&mut reply.thought);
    let (text, mut rest) = rest.split_at(rest.find("<tool_call>").unwrap_or(rest.len()));
    text.trim().clone_into(&mut reply.text);
    while !rest.trim().is_empty() {
        let Some((call, after)) = one_call(rest.trim_start(), tools) else {
            reply.malformed = true;
            break;
        };
        reply.calls.push(call);
        rest = after;
    }
    reply
}

fn one_call<'a>(text: &'a str, tools: &[Value]) -> Option<(Call, &'a str)> {
    let (name, mut rest) = text
        .strip_prefix("<tool_call>")?
        .trim_start()
        .strip_prefix("<function=")?
        .split_once('>')?;
    let tool = tools
        .iter()
        .map(|t| &t["function"])
        .find(|f| f["name"] == name);
    let mut arguments = Map::new();
    loop {
        rest = rest.trim_start();
        if let Some(end) = rest.strip_prefix("</function>") {
            let after = end.trim_start().strip_prefix("</tool_call>")?;
            return Some((
                Call {
                    name: name.to_owned(),
                    arguments,
                },
                after,
            ));
        }
        let (key, body) = rest.strip_prefix("<parameter=")?.split_once('>')?;
        let body = body.strip_prefix('\n').unwrap_or(body);
        let (value, after) = body.split_once("\n</parameter>")?;
        let kind = tool.and_then(|f| f["parameters"]["properties"][key]["type"].as_str());
        let value = match kind {
            // Anything that does not read as its type stays text, for the tool to refuse.
            Some(kind) if kind != "string" => {
                serde_json::from_str(value.trim()).unwrap_or_else(|_| value.into())
            }
            _ => value.into(),
        };
        arguments.insert(key.to_owned(), value);
        rest = after;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn tools() -> Vec<Value> {
        vec![
            json!({"type":"function","function":{"name":"run","parameters":{"type":"object","properties":{"command":{"type":"string"},"n":{"type":"integer"}}}}}),
        ]
    }

    #[test]
    fn thoughts_before_the_last_request_are_dropped() {
        let m = [
            json!({"role":"user","content":" one "}),
            json!({"role":"assistant","content":"A","reasoning_content":"old"}),
            json!({"role":"user","content":"two"}),
            json!({"role":"assistant","content":"","reasoning_content":"new","tool_calls":[{"function":{"name":"run","arguments":"{\"command\":\"ls\",\"n\":3}"}}]}),
            json!({"role":"tool","content":"x\n"}),
            json!({"role":"tool","content":"y"}),
        ];
        assert_eq!(render(&m, &[]).unwrap(), "<|im_start|>user\none<|im_end|>\n<|im_start|>assistant\nA<|im_end|>\n<|im_start|>user\ntwo<|im_end|>\n<|im_start|>assistant\n<think>\nnew\n</think>\n\n<tool_call>\n<function=run>\n<parameter=command>\nls\n</parameter>\n<parameter=n>\n3\n</parameter>\n</function>\n</tool_call><|im_end|>\n<|im_start|>user\n<tool_response>\nx\n</tool_response>\n<tool_response>\ny\n</tool_response><|im_end|>\n<|im_start|>assistant\n<think>\n");
        assert_eq!(render(&m[1..2], &[]), Err(Error::NoRequest));
    }

    #[test]
    fn reads_a_call_with_its_types() {
        let r = parse("why\n</think>\n\n<tool_call>\n<function=run>\n<parameter=command>\na\n\n  b\n</parameter>\n<parameter=n>\n3\n</parameter>\n</function>\n</tool_call>", &tools());
        assert_eq!(
            (r.thought.as_str(), r.text.as_str(), r.malformed),
            ("why", "", false)
        );
        assert_eq!(
            Value::Object(r.calls[0].arguments.clone()),
            json!({"command":"a\n\n  b","n":3})
        );
    }

    #[test]
    fn a_broken_or_unfinished_call_is_not_a_call() {
        for end in [
            "<tool_call>\n<function=run>\n<parameter=command>\nrm x",
            "<tool_call>\n{\"name\":\"run\"}\n</tool_call>",
            "<tool_call>\n<function=run>\n</function>",
        ] {
            let r = parse(&format!("t\n</think>\n\nText\n{end}"), &tools());
            assert!(
                r.malformed && r.calls.is_empty() && r.text == "Text",
                "{end}"
            );
        }
        assert_eq!(parse("still thinking", &tools()).thought, "still thinking");
    }
}
