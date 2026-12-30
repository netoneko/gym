#![forbid(unsafe_code)]
//! The front door: `POST /v1/chat/completions` as llama-server has it, one request at a time, on this machine only.
//! No streaming. Guesses that were taken back are in the extra field `specter`, which clients ignore.

use sage::{Config, FlashAttention, Model, Session};
use sage_specter::{
    engine::{Runtime, Sampling},
    flags::{read, Flags},
    turn::{turn, Turn},
};
use serde_json::{json, Value};
use std::{
    io::{BufRead, BufReader, Read, Write},
    net::{TcpListener, TcpStream},
    path::Path,
    time::{Duration, Instant},
};

const LARGEST: usize = 16 << 20;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let flags = read(std::env::args().skip(1))?;
    let started = Instant::now();
    let model = Model::load(Path::new(&flags.model), flags.gpu_layers)?;
    let config = Config {
        context: flags.context,
        batch: 512,
        micro_batch: 512,
        threads: flags.threads,
        batch_threads: flags.threads,
        flash_attention: FlashAttention::Auto,
    };
    let session = Session::new(&model, config)?;
    let mut runtime = Runtime::new(&model, session, flags.context, sampling(&json!({}), &flags))?;
    let listener = TcpListener::bind(("127.0.0.1", flags.port))?;
    eprintln!(
        "Specter Neural VM (build {}, mixed mode, {}) on 127.0.0.1:{}",
        env!("CARGO_PKG_VERSION"),
        if flags.review_stops {
            "+ReviewStops"
        } else {
            "-ReviewStops"
        },
        flags.port
    );
    let mut number = 0;
    for stream in listener.incoming() {
        let mut stream = stream?;
        stream.set_read_timeout(Some(Duration::from_secs(30)))?;
        let (status, body) = match request(&stream) {
            Ok((path, _)) if path == "/health" => (200, json!({"status": "ok"})),
            Ok((path, body)) if path == "/v1/chat/completions" => {
                number += 1;
                complete(&mut runtime, &body, &flags, number, started)
            }
            Ok(_) => (404, json!({"error": {"message": "not found"}})),
            Err(e) => (400, json!({"error": {"message": e}})),
        };
        let body = body.to_string();
        let _ = write!(stream, "HTTP/1.1 {status} {}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}", if status == 200 { "OK" } else { "Error" }, body.len());
    }
    Ok(())
}

fn request(stream: &TcpStream) -> Result<(String, Value), String> {
    let mut reader = BufReader::new(stream.take(LARGEST as u64 + 65_536));
    let mut line = String::new();
    let mut next = |reader: &mut BufReader<_>| {
        line.clear();
        reader.read_line(&mut line).map_err(|e| e.to_string())?;
        Ok::<_, String>(line.trim_end().to_owned())
    };
    let first = next(&mut reader)?;
    let path = first.split(' ').nth(1).ok_or("no path")?.to_owned();
    let mut length = 0;
    loop {
        let header = next(&mut reader)?;
        if header.is_empty() {
            break;
        }
        if let Some((name, value)) = header.split_once(':') {
            if name.eq_ignore_ascii_case("content-length") {
                length = value.trim().parse().map_err(|_| "bad length")?;
            }
        }
    }
    if length > LARGEST {
        return Err("too large".into());
    }
    let mut body = vec![0; length];
    reader.read_exact(&mut body).map_err(|e| e.to_string())?;
    let body = if body.is_empty() {
        Value::Null
    } else {
        serde_json::from_slice(&body).map_err(|e| e.to_string())?
    };
    Ok((path, body))
}

#[expect(
    clippy::cast_possible_truncation,
    reason = "sampling settings are small"
)]
fn sampling(body: &Value, flags: &Flags) -> Sampling {
    let real = |k: &str, d: f64| body[k].as_f64().unwrap_or(d) as f32;
    let whole = |k: &str, d: usize| {
        body[k]
            .as_u64()
            .and_then(|v| usize::try_from(v).ok())
            .unwrap_or(d)
    };
    Sampling {
        temperature: real("temperature", 0.7),
        top_k: whole("top_k", 20),
        top_p: real("top_p", 0.8),
        min_p: real("min_p", 0.0),
        seed: body["seed"].as_u64().unwrap_or(0),
        max_tokens: whole("max_tokens", 2048),
        thought_tokens: whole("reasoning_budget_tokens", flags.thought_tokens),
    }
}

fn complete(
    runtime: &mut Runtime,
    body: &Value,
    flags: &Flags,
    number: u32,
    started: Instant,
) -> (u16, Value) {
    let refuse = |message: String| (400, json!({"error": {"message": message}}));
    if body["stream"] == true {
        return refuse("no streaming yet".into());
    }
    let Some(messages) = body["messages"].as_array() else {
        return refuse("no messages".into());
    };
    let tools = body["tools"].as_array().map_or(&[][..], Vec::as_slice);
    runtime.sampling = sampling(body, flags);
    let begun = Instant::now();
    let done = match turn(runtime, messages, tools, flags.review_stops) {
        Ok(done) => done,
        Err(e) => return refuse(format!("{e:?}")),
    };
    if flags.print_speculation {
        print(&done, number, started, begun, runtime.cached);
    }
    (200, answer(&done, runtime, number))
}

/// Like -XX:+PrintCompilation: seconds since the start, number, marks (% rewound, ! malformed), what, size.
fn print(turn: &Turn, number: u32, started: Instant, begun: Instant, cached: usize) {
    let at = started.elapsed().as_secs_f64();
    for spook in &turn.spooks {
        eprintln!(
            "{at:9.3} {number:5} %    specter::stop ({} tokens)   made not entrant: {:?}",
            spook.written.tokens, spook.reason
        );
    }
    let what = turn.reply.calls.first().map_or("stop", |c| c.name.as_str());
    let mark = if turn.reply.malformed { '!' } else { ' ' };
    eprintln!("{at:9.3} {number:5}  {mark}   specter::{what} ({} tokens)   committed in {:.1} s, {cached} known", turn.written.tokens, begun.elapsed().as_secs_f64());
}

fn answer(turn: &Turn, runtime: &Runtime, number: u32) -> Value {
    let calls: Vec<Value> = turn.reply.calls.iter().enumerate().map(|(i, c)| json!({"type": "function", "id": format!("specter-{number}-{i}"), "function": {"name": c.name, "arguments": Value::Object(c.arguments.clone()).to_string()}})).collect();
    let finish = if !turn.written.ended {
        "length"
    } else if calls.is_empty() || turn.reply.malformed {
        "stop"
    } else {
        "tool_calls"
    };
    // A broken call is shown as the model wrote it, never as something to run.
    let text = if turn.reply.malformed {
        turn.written
            .text
            .split_once("</think>")
            .map_or("", |(_, t)| t.trim())
    } else {
        &turn.reply.text
    };
    let mut message =
        json!({"role": "assistant", "content": text, "reasoning_content": turn.reply.thought});
    if !calls.is_empty() && !turn.reply.malformed {
        message["tool_calls"] = calls.into();
    }
    let spooks: Vec<Value> = turn.spooks.iter().map(|s| json!({"reason": format!("{:?}", s.reason), "tokens": s.written.tokens, "text": s.written.text})).collect();
    let (total, wrote) = (runtime.position(), turn.written.tokens);
    json!({
        "object": "chat.completion",
        "choices": [{"index": 0, "finish_reason": finish, "message": message}],
        "usage": {"prompt_tokens": total.saturating_sub(wrote), "completion_tokens": wrote, "total_tokens": total, "prompt_tokens_details": {"cached_tokens": runtime.cached}},
        "specter": {"spooks": spooks},
    })
}
