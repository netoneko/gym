#![forbid(unsafe_code)]
//! format-check RUN.json...: recorded prompts and replies against this crate's own. Prints counts and the first difference of each kind.

use sage_specter::format::{parse, render};
use serde_json::Value;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let (mut turns, mut prompts, mut replies) = (0, 0, 0);
    let mut shown = [false; 2];
    for path in std::env::args().skip(1) {
        let run: Value = serde_json::from_str(&std::fs::read_to_string(&path)?)?;
        for turn in run["turns"].as_array().into_iter().flatten() {
            turns += 1;
            let list = |v: &Value| v.as_array().cloned().unwrap_or_default();
            let tools = list(&turn["request"]["tools"]);
            let ours = render(&list(&turn["request"]["messages"]), &tools)
                .map_err(|e| format!("{path}: {e:?}"))?;
            let theirs = turn["rendered"].as_str().ok_or("no recorded prompt")?;
            if ours == theirs {
                prompts += 1;
            } else if !std::mem::replace(&mut shown[0], true) {
                let at = ours
                    .bytes()
                    .zip(theirs.bytes())
                    .take_while(|(a, b)| a == b)
                    .count();
                let cut = |s: &str| {
                    String::from_utf8_lossy(
                        &s.as_bytes()[at.saturating_sub(60)..(at + 60).min(s.len())],
                    )
                    .into_owned()
                };
                println!(
                    "{path}: prompt differs at {at}\n  ours   {:?}\n  theirs {:?}",
                    cut(&ours),
                    cut(theirs)
                );
            }
            let choice = &turn["response"]["choices"][0];
            let mut bytes = Vec::new();
            for token in choice["logprobs"]["content"]
                .as_array()
                .into_iter()
                .flatten()
            {
                match token["bytes"].as_array() {
                    Some(b) => bytes.extend(
                        b.iter()
                            .filter_map(|b| b.as_u64().and_then(|b| u8::try_from(b).ok())),
                    ),
                    None => bytes.extend(token["token"].as_str().unwrap_or_default().bytes()),
                }
            }
            let written = String::from_utf8_lossy(&bytes);
            let reply = parse(written.trim_end_matches("<|im_end|>"), &tools);
            let message = &choice["message"];
            let text = |k: &str| message[k].as_str().unwrap_or_default().trim().to_owned();
            let calls = list(&message["tool_calls"]);
            let same = reply.thought == text("reasoning_content")
                && reply.text == text("content")
                && reply.calls.len() == calls.len()
                && reply.calls.iter().zip(&calls).all(|(a, b)| {
                    let args = b["function"]["arguments"]
                        .as_str()
                        .and_then(|s| serde_json::from_str::<Value>(s).ok());
                    a.name == b["function"]["name"]
                        && args == Some(Value::Object(a.arguments.clone()))
                });
            if same {
                replies += 1;
            } else if !std::mem::replace(&mut shown[1], true) {
                println!("{path}: reply differs, finish {}\n  written {written:?}\n  ours    {reply:?}\n  theirs  {message}", choice["finish_reason"]);
            }
        }
    }
    println!("{turns} turns: {prompts} prompts identical, {replies} replies read the same");
    Ok(())
}
