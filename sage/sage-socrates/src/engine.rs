use crate::{
    command::{Break, Command, Place, Point, Selector, FORCED, HELP, MOST},
    listing,
    store::{self, Store},
};
use sage::{
    debug::{self, Checkpoint, Port},
    Change, Config, Model, Session, Token,
};
use sage_observer::{Event, Grammar, Step, Watch};
use sage_specter::{
    engine::{pick, Sampling},
    format::{parse, Reply},
};
use serde_json::{json, Map, Value};
use std::{fs, path::PathBuf, time::Instant};

type Error = Box<dyn std::error::Error>;
type Result<T> = std::result::Result<T, Error>;

/// The words a thought may take before it is closed, as in the recorded runs.
const THOUGHT: usize = 256;

/// How long a turn and a thought may be. A run can name its own; then nothing is kept free in the context either, and a turn ends where the context does.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Limits {
    turn: usize,
    thought: usize,
    own: bool,
    /// A turn goes on after a call until the model ends it, so it may hold several. Without it the first call ends the turn.
    together: bool,
}

impl Limits {
    fn of(run: &Value) -> Result<Self> {
        let Some(l) = run.get("limits") else {
            return Ok(Self {
                turn: MOST,
                thought: THOUGHT,
                own: false,
                together: false,
            });
        };
        let read = |k: &str| {
            l[k].as_u64()
                .and_then(|n| usize::try_from(n).ok())
                .filter(|n| *n > 0)
        };
        match (read("turn"), read("thought")) {
            (Some(turn), Some(thought)) => Ok(Self {
                turn,
                thought,
                own: true,
                together: l["together"] == true,
            }),
            _ => Err("limits are a turn and a thought, in words".into()),
        }
    }

    /// Words that must fit after a prompt.
    fn room(self) -> usize {
        if self.own {
            LEAST
        } else {
            self.turn + self.thought
        }
    }
}

/// What must fit into the context for a turn to begin, where a run names its own limits.
const LEAST: usize = 64;

/// One turn of a recorded run.
struct Trace {
    name: String,
    turn: usize,
    run: Value,
    prompt: Vec<Token>,
    output: Vec<Token>,
    logprobs: Vec<f64>,
    store: Store,
    names: [&'static str; 5],
    /// The tools of a run whose calls are all answered from outside, as the model was told of them.
    tools: Option<Vec<Value>>,
    limits: Limits,
    points: Vec<(&'static str, usize)>,
}

#[derive(Clone)]
struct Planned {
    /// As it was asked for.
    name: String,
    place: debug::Place,
    change: Change,
    span: usize,
}

/// A branch of the model, and what Socrates adds: how words are chosen and when it is over.
struct Branch<'m> {
    model: debug::Branch<'m>,
    names: Vec<String>,
    /// What was put in from outside.
    forced: Vec<Value>,
    ended: Option<&'static str>,
    /// The call of this turn was written inside the thought, which was never closed.
    inside: bool,
    /// The breakpoint it stands at.
    paused: Option<Value>,
    /// Where the words of this turn begin, the tasks before it, and what came of the turns before.
    start: usize,
    /// Turns before this one.
    turns: usize,
    store: Store,
    before: Vec<Value>,
    events: Vec<Happened>,
    rules: Rules,
    /// Its number in this session.
    id: usize,
    /// The choice it began with, and every one that came after, with the word and the turn from which it holds.
    began: (f32, f32),
    switches: Vec<Value>,
    seconds: f64,
}

/// Chooses as the recorded runs did, with random numbers of its own.
#[derive(Clone)]
pub(crate) struct Rules {
    seed: Option<u64>,
    /// Temperature and top_p.
    choice: (f32, f32),
    random: u64,
    pub(crate) thinking: bool,
    pub(crate) thought: usize,
    /// Words after which a thought is closed.
    longest: usize,
    closing: Vec<Token>,
}

struct Here<'m> {
    offset: usize,
    point: Checkpoint<'m>,
}

pub struct Socrates<'m> {
    port: Port<'m>,
    context: usize,
    traces: PathBuf,
    model_sha: Option<String>,
    close: Token,
    call: Token,
    close_all: Vec<Token>,
    trace: Option<Trace>,
    here: Option<Here<'m>>,
    changes: Vec<Planned>,
    branch: Option<Branch<'m>>,
    /// The branch without changes, and the limit it was run with.
    stock: Option<(usize, Branch<'m>)>,
    breaks: Vec<Break>,
    seed: Option<u64>,
    choice: (f32, f32),
    /// How many branches there have been.
    branches: std::cell::Cell<usize>,
}

/// Temperature and top_p of the recorded runs.
const CHOICE: (f32, f32) = (0.7, 0.8);

/// Turns in one `run all`, as in the recorded runs.
const TURNS: usize = 12;

/// What the server puts between a call and the next thought. Its template trims each answer.
fn answer(receipts: &[&str]) -> String {
    let all: String = receipts
        .iter()
        .map(|r| format!("\n<tool_response>\n{}\n</tool_response>", r.trim()))
        .collect();
    format!("<|im_end|>\n<|im_start|>user{all}<|im_end|>\n<|im_start|>assistant\n<think>\n")
}

/// A turn that ended inside the thought, with whole calls as its last words: as it reads with the thought closed before them.
fn closed_before_call(written: &str) -> Option<String> {
    if written.contains("</think>") || !written.trim_end().ends_with("</tool_call>") {
        return None;
    }
    let (thought, _) = written.split_once("<tool_call>")?;
    Some(format!(
        "{thought}\n</think>\n\n{}",
        &written[thought.len()..]
    ))
}

fn softmax(logits: &[f32]) -> Vec<f64> {
    let top = logits.iter().copied().fold(f32::NEG_INFINITY, f32::max);
    let e: Vec<f64> = logits.iter().map(|l| f64::from(l - top).exp()).collect();
    let sum: f64 = e.iter().sum();
    e.into_iter().map(|v| v / sum).collect()
}

/// How far apart two sets of odds are, in bits; 0 is the same.
fn distance(a: &[f32], b: &[f32]) -> f64 {
    softmax(a)
        .iter()
        .zip(softmax(b))
        .filter(|(p, _)| **p > 0.)
        .map(|(p, q)| p * (p / q.max(f64::MIN_POSITIVE)).log2())
        .sum::<f64>()
        .max(0.)
}

impl<'m> Socrates<'m> {
    /// `traces` holds the recorded runs and `manifest.json` with their `model_sha256`, which is compared if both are known.
    pub fn new(
        model: &'m Model,
        config: Config,
        traces: PathBuf,
        model_sha: Option<String>,
    ) -> Result<Self> {
        let one = |text: &str| -> Result<Token> {
            match model.tokenize(text, false, true)?[..] {
                [id] => Ok(id),
                _ => Err(format!("{text} is not one token of this model").into()),
            }
        };
        Ok(Self {
            port: Port::new(model, config)?,
            context: config.context as usize,
            close: one("</think>")?,
            call: one("<tool_call>")?,
            close_all: model.tokenize("\n</think>\n\n", false, true)?,
            traces,
            model_sha,
            trace: None,
            here: None,
            changes: Vec::new(),
            branch: None,
            stock: None,
            breaks: Vec::new(),
            seed: None,
            choice: CHOICE,
            branches: std::cell::Cell::new(0),
        })
    }

    /// Keeps states of places it has been to, up to `limit` bytes.
    pub fn reuse(&mut self, reuse: debug::Reuse, limit: usize) {
        self.port.reuse(reuse, limit);
    }

    pub fn spent(&self) -> debug::Spent {
        self.port.spent()
    }

    /// Numbers for the state at the point and where the branch stands, for comparing two ways of getting there.
    pub fn digest(&self) -> Value {
        json!({"point": self.here.as_ref().map(|h| format!("{:016x}", h.point.digest())),
            "branch": self.branch.as_ref().map(|b| format!("{:016x}", b.model.at().digest()))})
    }

    pub fn ask(&mut self, command: &Command) -> Result<Value> {
        match command {
            Command::Runs(text) => {
                let runs = self.runs(text)?;
                let shown: Vec<_> = runs.iter().take(40).collect();
                Ok(json!({"runs": runs.len(), "names": shown}))
            }
            Command::Load { trace, turn } => {
                let trace = self.open(trace, *turn)?;
                let checked = self.model_sha.is_some() && self.manifest()?.is_some();
                let again = replayed(&trace.run)?;
                let out = json!({"trace": trace.name, "case": trace.run["case"], "asked": trace.run["intent"], "words": trace.output.len(),
                    "prompt_words": trace.prompt.len(), "state": trace.store.show(), "points": points(&trace.points),
                    "recorded": {"first": trace.run["first"], "right": trace.run["grade"]["right"]}, "calls_again": {"calls": again["calls"], "same": again["same"]},
                    "model": if checked { "the recorded one" } else { "not checked" }});
                self.here = None;
                self.trace = Some(trace);
                self.seek(0)?;
                Ok(out)
            }
            Command::Seek(p) => {
                let offset = self.trace()?.offset(p)?;
                self.seek(offset)?;
                let written = self.text(&self.trace()?.output[..offset])?;
                Ok(
                    json!({"at": offset, "written": written, "read_next": self.text(&[self.here()?.point.next()])?}),
                )
            }
            Command::Verify => self.verify(),
            Command::Inspect(at) => self.inspect(at),
            Command::Set { at, value, span } => {
                let place = self.place(at)?;
                let change = Change::Set(vec![*value; place.len]);
                self.plan(at, place, change, *span, &format!("= {value}"))
            }
            Command::Scale { at, factor, span } => {
                let place = self.place(at)?;
                let change = Change::Scale(place.len, *factor);
                self.plan(at, place, change, *span, &format!("times {factor}"))
            }
            Command::Patch {
                at,
                trace,
                turn,
                point,
                span,
            } => {
                let place = self.place(at)?;
                self.here()?;
                let other = self.open(trace, *turn)?;
                let offset = other.offset(point)?;
                let there = self.port.checkpoint(&other.before(offset))?;
                let row = self.port.row(&there, &place.tensor)?;
                let values = row[place.start..place.start + place.len].to_vec();
                self.plan(
                    at,
                    place,
                    Change::Set(values),
                    *span,
                    &format!("from {} at {offset}", other.name),
                )
            }
            Command::Force(text) => {
                let mut b = match self.branch.take() {
                    Some(b) if b.ended.is_none() => b,
                    _ => self.fresh(&self.changes)?,
                };
                let words = self.force(&mut b, text);
                self.branch = Some(b);
                Ok(json!({"forced": self.text(&words?)?, "then": "run"}))
            }
            Command::Choice(temperature, top_p) => {
                self.choice = (*temperature, *top_p);
                self.branch = None;
                self.stock = None;
                Ok(json!({"temperature": temperature, "top_p": top_p}))
            }
            Command::ChoiceLive(temperature, top_p) => {
                let b = self.branch.as_mut().ok_or(
                    "there is no branch to go on with: run something first, or use choice",
                )?;
                let to = (*temperature, *top_p);
                let from = b.switch(to)?;
                Ok(
                    json!({"branch": b.id, "turn": b.turns, "from_word": b.model.words.len(), "before": recipe(from), "now": recipe(to),
                    "effect": if from == to { "none, it is the same" } else { "the next word that is drawn" }, "new_branches": recipe(self.choice)}),
                )
            }
            Command::Seed(seed) => {
                self.seed = *seed;
                self.branch = None;
                self.stock = None;
                Ok(json!({"seed": seed.map_or_else(|| json!("greedy"), |s| json!(s))}))
            }
            Command::Break(None) => Ok(
                json!({"breakpoints": self.breaks.iter().map(ToString::to_string).collect::<Vec<_>>()}),
            ),
            Command::Break(Some(b)) => {
                if let Break::Value(at, _) = b {
                    self.place(at)?;
                }
                self.breaks.push(b.clone());
                Ok(json!({"breakpoint": self.breaks.len(), "stops_at": b.to_string()}))
            }
            Command::Unbreak(n) => {
                match n {
                    None => self.breaks.clear(),
                    Some(n) if (1..=self.breaks.len()).contains(n) => {
                        drop(self.breaks.remove(n - 1))
                    }
                    Some(n) => return Err(format!("there is no breakpoint {n}").into()),
                }
                Ok(
                    json!({"breakpoints": self.breaks.iter().map(ToString::to_string).collect::<Vec<_>>()}),
                )
            }
            Command::Run(n) => {
                let mut b = match self.branch.take() {
                    Some(b) if b.ended.is_none() => b,
                    _ => self.fresh(&self.changes)?,
                };
                let breaks = self.breaks.clone();
                self.go(&mut b, *n, &breaks)?;
                let told = self.told(&b);
                self.branch = Some(b);
                told
            }
            Command::Next => {
                let mut b = self.branch.take().ok_or("run something first")?;
                let done = self.next(&mut b, None);
                let told = done.and_then(|()| self.told(&b));
                self.branch = Some(b);
                told
            }
            Command::Answer(texts) => {
                let mut b = self.branch.take().ok_or("run something first")?;
                let done = self.next(&mut b, Some(texts));
                let told = done.and_then(|()| self.told(&b));
                self.branch = Some(b);
                told
            }
            Command::Tokens(text) => {
                Ok(json!({"tokens": self.port.model().tokenize(text, false, true)?}))
            }
            Command::Text(ids) => Ok(json!({"text": self.text(ids)?})),
            Command::Count(text) => {
                let tokens = self.port.model().tokenize(text, false, true)?;
                Ok(json!({"tokens": tokens.len(), "can_be_forced": tokens.len() <= FORCED}))
            }
            Command::RunAll => {
                let mut b = match self.branch.take() {
                    Some(b) if b.ended.is_none() || b.ended == Some("action") => b,
                    _ => self.fresh(&self.changes)?,
                };
                let breaks = self.breaks.clone();
                let done = self.all(&mut b, TURNS, &breaks);
                let told = done.and_then(|()| self.told(&b));
                self.branch = Some(b);
                told
            }
            Command::Reset => {
                self.changes.clear();
                self.branch = None;
                Ok(json!({"at": self.here()?.offset, "changes": "none"}))
            }
            Command::Compare => self.compare(),
            Command::Show => {
                let t = self.trace()?;
                let branch = self.branch.as_ref().map(|b| self.told(b)).transpose()?;
                let at = self.here()?.offset;
                Ok(
                    json!({"listing": listing::path(&t.name, &t.run, t.turn, at, &points(&t.points), branch.as_ref())}),
                )
            }
            Command::Help => Ok(json!({"help": HELP})),
            Command::Quit => Ok(json!({})),
        }
    }

    fn trace(&self) -> Result<&Trace> {
        self.trace
            .as_ref()
            .ok_or_else(|| "load a trace first".into())
    }

    fn here(&self) -> Result<&Here<'m>> {
        self.here
            .as_ref()
            .ok_or_else(|| "load a trace first".into())
    }

    fn text(&self, ids: &[Token]) -> Result<String> {
        if ids.is_empty() {
            return Ok(String::new());
        }
        Ok(String::from_utf8_lossy(&self.port.model().detokenize(ids, false, true)?).into_owned())
    }

    fn manifest(&self) -> Result<Option<String>> {
        let Ok(text) = fs::read_to_string(self.traces.join("manifest.json")) else {
            return Ok(None);
        };
        let m: Value = serde_json::from_str(&text)?;
        Ok(m["model_sha256"].as_str().map(str::to_owned))
    }

    /// Names of the runs that may be opened.
    fn runs(&self, text: &str) -> Result<Vec<String>> {
        let mut out = Vec::new();
        for entry in fs::read_dir(&self.traces)? {
            let file = entry?.file_name().to_string_lossy().into_owned();
            let Some(name) = file
                .strip_suffix(".json")
                .filter(|n| *n != "manifest" && n.contains(text))
            else {
                continue;
            };
            let run: Value = serde_json::from_str(&fs::read_to_string(self.traces.join(&file))?)?;
            if run["split"] != "test" {
                out.push(name.to_owned());
            }
        }
        out.sort();
        Ok(out)
    }

    fn open(&self, name: &str, turn: usize) -> Result<Trace> {
        if name.contains("..") || name.starts_with('/') {
            return Err("a trace is named inside the trace folder".into());
        }
        if let (Some(have), Some(want)) = (&self.model_sha, self.manifest()?) {
            if *have != want {
                return Err("these runs were recorded with another model".into());
            }
        }
        let text =
            fs::read_to_string(self.traces.join(format!("{name}.json"))).map_err(|e| {
                match e.kind() {
                    std::io::ErrorKind::NotFound => {
                        format!("no recorded run is called {name}; `runs` lists them")
                    }
                    _ => format!("{name}: {e}"),
                }
            })?;
        let run: Value = serde_json::from_str(&text)?;
        // Looking at one would spoil the last test.
        if run["split"] == "test" {
            return Err("this run belongs to the test and stays closed".into());
        }
        let limits = Limits::of(&run)?;
        let t = run["turns"].get(turn).ok_or("the run has no such turn")?;
        let output: Vec<Token> = serde_json::from_value(t["output_ids"].clone())?;
        let prompt: Vec<Token> = serde_json::from_value(t["prompt_ids"].clone())?;
        if prompt.len() < 2 || prompt.len() + output.len() + limits.room() > self.context {
            return Err("the turn is too long for the context".into());
        }
        let find = |id| output.iter().position(|&t| t == id);
        let mut points = vec![("prompt_end", 0)];
        let close = find(self.close);
        points.extend(close.map(|i| ("thinking_close", i + 1)));
        points.extend(find(self.call).map(|i| ("tool_marker", i + 1)));
        if let Some(i) = close {
            let mut i = i + 1;
            while i < output.len() && self.text(&output[i..=i])?.trim().is_empty() {
                i += 1;
            }
            points.push(("action_start", i));
        }
        points.push(("end", output.len()));
        points.sort_by_key(|p| p.1);
        Ok(Trace {
            turn,
            name: if turn == 0 {
                name.to_owned()
            } else {
                format!("{name}:{turn}")
            },
            // Jobs of the `look` kind were kept without the odds; `verify` then says so.
            logprobs: serde_json::from_value(run["turns"][turn]["logprobs"].clone())
                .unwrap_or_default(),
            store: Store::read(&run["turns"][turn]["before"]).ok_or("no state of the tasks")?,
            names: store::names(run["names"].as_str().unwrap_or_default())
                .ok_or("unknown tool names")?,
            tools: run["tools"].as_array().cloned(),
            limits,
            run,
            prompt,
            output,
            points,
        })
    }

    fn seek(&mut self, offset: usize) -> Result<()> {
        let text = self.trace()?.before(offset);
        self.here = None;
        self.changes.clear();
        self.branch = None;
        self.stock = None;
        let point = self.port.checkpoint(&text)?;
        self.here = Some(Here { offset, point });
        Ok(())
    }

    fn place(&self, at: &Selector) -> Result<debug::Place> {
        let tensor = at.tensor();
        let (start, len) = match at.place {
            Place::All => (0, self.port.width(&tensor)?),
            Place::One(i) => (i, 1),
            Place::Range(a, b) => (a, b - a),
            Place::Head(h) => match self.port.heads(at.layer) {
                Some((part, each)) if part == tensor => (h.saturating_mul(each), each),
                _ => return Err(format!("{tensor} is not divided into heads").into()),
            },
        };
        Ok(self.port.place(&tensor, start, len)?)
    }

    fn inspect(&mut self, at: &Selector) -> Result<Value> {
        let place = self.place(at)?;
        let here = self.here.as_ref().ok_or("load a trace first")?;
        // After a run that was stopped by its limit, the point is where it stands.
        let running = self.branch.as_ref().filter(|b| b.ended.is_none());
        let point = running.map_or(&here.point, |b| b.model.at());
        let stands =
            running.map_or_else(|| json!(here.offset), |_| json!("where the branch stands"));
        let row = self.port.row(point, &place.tensor)?;
        let word = self.text(&[point.next()])?;
        let part = &row[place.start..place.start + place.len];
        let mut order: Vec<usize> = (0..part.len()).collect();
        order.sort_unstable_by(|&a, &b| part[b].abs().total_cmp(&part[a].abs()));
        let sum: f64 = part.iter().map(|v| f64::from(*v).powi(2)).sum();
        Ok(
            json!({"tensor": place.tensor, "at": stands, "word": word, "from": place.start, "count": place.len, "width": row.len(), "length": sum.sqrt(),
            "values": if part.len() <= 16 { json!(part) } else { Value::Null },
            "strongest": order.iter().take(5).map(|&i| json!([place.start + i, part[i]])).collect::<Vec<_>>(), "planned_changes": "not in these values"}),
        )
    }

    fn plan(
        &mut self,
        at: &Selector,
        place: debug::Place,
        change: Change,
        span: usize,
        text: &str,
    ) -> Result<Value> {
        self.here()?;
        let planned = Planned {
            name: format!("{at} {text}"),
            place,
            change,
            span,
        };
        let mut told = json!({"planned": planned.name, "words": span});
        // On a branch that was stopped it counts from the word that is read next, otherwise from the point.
        told["from"] = match self.branch.as_mut().filter(|b| b.ended.is_none()) {
            Some(b) => {
                b.add(&planned)?;
                "the next word of this branch".into()
            }
            None => {
                self.branch = None;
                self.changes.push(planned);
                "the word before the point".into()
            }
        };
        Ok(told)
    }

    fn fresh(&self, changes: &[Planned]) -> Result<Branch<'m>> {
        let here = self.here()?;
        let closed = self.trace()?.output[..here.offset]
            .iter()
            .position(|&t| t == self.close);
        let longest = self.trace()?.limits.thought;
        self.branches.set(self.branches.get() + 1);
        let mut b = Branch {
            model: self.port.branch(&here.point),
            names: Vec::new(),
            forced: Vec::new(),
            ended: None,
            inside: false,
            paused: None,
            start: 0,
            turns: 0,
            store: self.trace()?.store.clone(),
            before: Vec::new(),
            events: Vec::new(),
            rules: Rules {
                seed: self.seed,
                choice: self.choice,
                random: self.seed.unwrap_or(0),
                thinking: closed.is_none(),
                thought: closed.unwrap_or(here.offset),
                longest,
                closing: Vec::new(),
            },
            id: self.branches.get(),
            began: self.choice,
            switches: Vec::new(),
            seconds: 0.,
        };
        for c in changes {
            b.add(c)?;
        }
        Ok(b)
    }

    /// Hands over what the tools answered, in the words the server uses, and begins a turn. `given`: what real shell commands answered.
    fn next(&mut self, b: &mut Branch<'m>, given: Option<&[String]>) -> Result<()> {
        if b.ended != Some("action") {
            return Err("there is no finished action to answer".into());
        }
        let (mut calls, store, _, events) = self.calls(b)?;
        if let Some(given) = given {
            if !self.trace()?.outside() {
                return Err(
                    "only real tools are answered from outside; `next` answers the others".into(),
                );
            }
            if given.len() != calls.len() {
                return Err(format!("{} commands, {} answers", calls.len(), given.len()).into());
            }
            for (c, g) in calls.iter_mut().zip(given) {
                c["receipt"] = json!(g);
            }
        }
        let receipts: Vec<&str> = calls.iter().filter_map(|c| c["receipt"].as_str()).collect();
        if receipts.is_empty() {
            return Err("the call could not be read, so there is no answer to it".into());
        }
        let mut words = self
            .port
            .model()
            .tokenize(&answer(&receipts), false, true)?;
        if b.model.words.last() == words.first() {
            // The model has ended the turn itself.
            words.remove(0);
        }
        let used =
            self.trace()?.prompt.len() + self.here()?.offset + b.model.words.len() + words.len();
        if used + self.trace()?.limits.room() > self.context {
            return Err("the context is full".into());
        }
        self.port.append(&mut b.model, &words)?;
        b.before.extend(calls);
        b.events.extend(events);
        b.store = store;
        b.start = b.model.words.len();
        b.turns += 1;
        (b.ended, b.paused, b.inside) = (None, None, false);
        (b.rules.thinking, b.rules.thought) = (true, 0);
        b.rules.closing.clear();
        Ok(())
    }

    /// Puts words into the branch. Only inside a turn, and none that end a turn, a thought or a call: that would be ours, not the model's.
    fn force(&mut self, b: &mut Branch<'m>, text: &str) -> Result<Vec<Token>> {
        let words = self.port.model().tokenize(text, false, true)?;
        if words.is_empty() || words.len() > FORCED {
            return Err(format!(
                "that is {} tokens; 1 to {FORCED} can be forced",
                words.len()
            )
            .into());
        }
        for &w in &words {
            if w == self.close || w == self.call || self.port.model().is_eog(w)? {
                return Err("a mark that ends or begins a part cannot be forced".into());
            }
        }
        if !b.rules.closing.is_empty() {
            return Err("the thought is just being closed".into());
        }
        self.port.append(&mut b.model, &words)?;
        b.rules.thought += if b.rules.thinking { words.len() } else { 0 };
        b.forced.push(json!({"text": self.text(&words)?, "words": words, "at": b.model.words.len() - words.len()}));
        Ok(words)
    }

    /// Up to `turns` turns, to an answer or a breakpoint.
    fn all(&mut self, b: &mut Branch<'m>, turns: usize, breaks: &[Break]) -> Result<()> {
        for _ in 0..turns {
            if b.ended == Some("action") {
                self.next(b, None)?;
            }
            self.go(b, self.trace()?.limits.turn, breaks)?;
            if b.ended != Some("action") {
                break;
            }
        }
        Ok(())
    }

    /// The words of this turn, with those before the point if it is the first.
    fn turn(&self, b: &Branch<'m>) -> Result<Vec<Token>> {
        let mut words = if b.start == 0 {
            self.trace()?.output[..self.here()?.offset].to_vec()
        } else {
            Vec::new()
        };
        words.extend(&b.model.words[b.start..]);
        Ok(words)
    }

    /// Goes on for up to `n` words, or to the end of an action or an answer.
    fn go(&mut self, b: &mut Branch<'m>, n: usize, breaks: &[Break]) -> Result<()> {
        let start = Instant::now();
        // Words of this turn that are not among the branch's, and those of earlier turns that are.
        let (offset, first) = (if b.start == 0 { self.here()?.offset } else { 0 }, b.start);
        // The place in the list, for the stops that Sage watches.
        let (mut numbers, mut stops) = (Vec::new(), Vec::new());
        for (i, one) in breaks.iter().enumerate() {
            if let Break::Value(at, test) = one {
                stops.push(debug::Stop {
                    place: self.place(at)?,
                    test: *test,
                });
                numbers.push(i);
            }
        }
        b.model.stop_at(stops);
        let (most, together) = (self.trace()?.limits.turn, self.trace()?.limits.together);
        let room = if self.trace()?.limits.own {
            self.context - self.trace()?.prompt.len() - self.here()?.offset
        } else {
            usize::MAX
        };
        let (model, close, call, close_all) =
            (self.port.model(), self.close, self.call, &self.close_all);
        let (mut rules, mut ended, mut paused) = (b.rules.clone(), None, None);
        let hit = self.port.go(&mut b.model, n, |session, words| {
            let word = rules.choose(session, close_all)?;
            rules.thinking &= word != close;
            rules.thought += usize::from(rules.thinking);
            // The end of a call may be cut anywhere, so the last few words are read together.
            let mut last = words[words.len().saturating_sub(7)..].to_vec();
            last.push(word);
            ended = if model.is_eog(word)? {
                Some("answer")
            } else if !together
                && !rules.thinking
                && String::from_utf8_lossy(&model.detokenize(&last, false, true)?)
                    .trim_end()
                    .ends_with("</tool_call>")
            {
                Some("action")
            } else if words.len() - first + 1 + offset >= most {
                Some("too long")
            } else if words.len() + 1 >= room {
                Some("context")
            } else {
                None
            };
            if ended.is_none() {
                for (i, one) in breaks.iter().enumerate() {
                    let value = match one {
                        Break::Close if word == close => Value::Null,
                        Break::Call if word == call => Value::Null,
                        Break::Text(text) => {
                            // Only when this word completes it, so that going on gets past it.
                            let mut all = words[first..].to_vec();
                            let before =
                                String::from_utf8_lossy(&model.detokenize(&all, false, true)?)
                                    .matches(text.as_str())
                                    .count();
                            all.push(word);
                            if String::from_utf8_lossy(&model.detokenize(&all, false, true)?)
                                .matches(text.as_str())
                                .count()
                                == before
                            {
                                continue;
                            }
                            Value::Null
                        }
                        Break::Odds(limit) => {
                            let odds = softmax(session.logits()?);
                            let mut order: Vec<usize> = (0..odds.len()).collect();
                            order.select_nth_unstable_by(4, |&a, &b| odds[b].total_cmp(&odds[a]));
                            order.truncate(5);
                            order.sort_unstable_by(|&a, &b| odds[b].total_cmp(&odds[a]));
                            if odds[order[0]] >= f64::from(*limit) {
                                continue;
                            }
                            let mut best = Vec::new();
                            for i in order {
                                best.push(json!([
                                    String::from_utf8_lossy(&model.detokenize(
                                        &[Token::try_from(i)?],
                                        false,
                                        true
                                    )?),
                                    odds[i]
                                ]));
                            }
                            json!({"best": best})
                        }
                        _ => continue,
                    };
                    paused = Some(
                        json!({"breakpoint": i + 1, "stops_at": one.to_string(), "value": value}),
                    );
                    break;
                }
            }
            Ok::<_, Error>((word, ended.is_some() || paused.is_some()))
        })?;
        b.rules = rules;
        b.ended = ended;
        // The model forgot to close its thought before a call. A call that can be read is a call, not an answer.
        b.inside = ended == Some("answer") && b.rules.thinking;
        if b.inside {
            let (calls, _, reply, _) = self.calls(b)?;
            b.inside = !calls.is_empty() && !reply.malformed;
            if b.inside {
                b.ended = Some("action");
            }
        }
        if together && ended == Some("answer") && !b.inside {
            let (calls, _, reply, _) = self.calls(b)?;
            if !calls.is_empty() || reply.malformed {
                b.ended = Some("action");
            }
        }
        b.paused = match hit {
            Some(h) => {
                let n = numbers[h.stop];
                Some(
                    json!({"breakpoint": n + 1, "stops_at": breaks[n].to_string(), "value": {"index": h.index, "is": h.value}, "before": self.text(&[b.model.at().next()])?}),
                )
            }
            None => paused,
        };
        b.seconds += start.elapsed().as_secs_f64();
        Ok(())
    }

    /// What a branch wrote and did, on its own copy of the tasks.
    fn told(&self, b: &Branch<'m>) -> Result<Value> {
        let (calls, store, reply, events) = self.calls(b)?;
        let all = [&b.before[..], &calls[..]].concat();
        let path = self.path(&b.events, &events)?;
        let action = match (b.ended, calls.first()) {
            (None, _) => "unfinished".into(),
            (Some(why @ ("too long" | "context")), _) => why.into(),
            _ if reply.malformed => "malformed".into(),
            (_, Some(call)) => call["op"].clone(),
            _ => json!("reply"),
        };
        let mut told = json!({"action": action, "calls": all, "path": path, "text": reply.text, "written": self.text(&b.model.words[b.start..])?, "words": b.model.words, "read": b.model.read,
            "applied": b.applied(), "forced": b.forced, "state": store.show(), "stopped": b.ended.unwrap_or(if b.paused.is_some() { "breakpoint" } else if b.start > 0 && b.start == b.model.words.len() { "the tool has answered" } else { "limit" }), "call_in_thought": b.inside, "paused": b.paused, "choice": self.seed.map_or(json!("greedy"), |s| json!({"seed": s})), "seconds": b.seconds});
        // Only then, so that journals from before come out as they were.
        if !b.switches.is_empty() {
            told["switches"] = json!(b.switches);
        }
        Ok(told)
    }

    /// The run so far as a sentence of the grammar: from the first word of the job if its first turn is loaded, else from this turn.
    fn path(&self, before: &[Happened], now: &[Happened]) -> Result<Value> {
        let (session, task) = (
            Grammar::read(sage_observer::SESSION)?,
            Grammar::read(sage_observer::TASK)?,
        );
        let there: Vec<(u32, bool)> = (1..)
            .zip(self.trace()?.store.tasks.iter().map(|t| t.1 != "done"))
            .collect();
        let mut watch = Watch::new(&session, &task, &there);
        let mut steps = Vec::new();
        for &(event, id) in before.iter().chain(now) {
            let Some(event) = event else {
                steps.push(json!({"event": "malformed", "step": "foreign"}));
                continue;
            };
            let note = watch.advance(event, id);
            let mut step = json!({"event": event.name()});
            if let Some(id) = id {
                step["task"] = id.into();
            }
            if note.run != Step::Follows || note.task.is_some_and(|t| t != Step::Follows) {
                step["step"] = "strays".into();
            }
            if let Some(flag) = note.flag {
                step["flag"] = flag.name().into();
            }
            steps.push(step);
        }
        Ok(
            json!({"steps": steps, "next": watch.expected().map(Event::name).collect::<Vec<_>>(), "may_end": watch.may_end().0}),
        )
    }

    /// The calls of this turn, played on the tasks as they stood before it.
    fn calls(&self, b: &Branch<'m>) -> Result<(Vec<Value>, Store, Reply, Vec<Happened>)> {
        let t = self.trace()?;
        let whole = self.text(&self.turn(b)?)?;
        let whole = whole
            .trim_end_matches("<|im_end|>")
            .trim_end_matches("<|endoftext|>");
        let moved = b.inside.then(|| closed_before_call(whole)).flatten();
        let schema = t.tools.clone().unwrap_or_else(|| store::schema(t.names));
        let reply = parse(moved.as_deref().unwrap_or(whole), &schema);
        let mut store = b.store.clone();
        let mut calls = Vec::new();
        let mut events = vec![(Some(Event::Think), None)];
        if b.ended == Some("action") || b.ended == Some("answer") {
            for call in reply.calls.iter().filter(|_| !reply.malformed) {
                if t.outside() {
                    // A real tool: shown, never run here. Without a receipt `next` refuses.
                    calls.push(json!({"op": call.name, "args": call.arguments, "receipt": null, "ok": null, "changed": null}));
                    continue;
                }
                let op = t
                    .names
                    .iter()
                    .position(|n| *n == call.name)
                    .map_or("unknown", |i| store::OPS[i]);
                let before = store.clone();
                let (receipt, ok) = store.call(op, &call.arguments);
                calls.push(json!({"op": op, "args": call.arguments, "receipt": receipt, "ok": ok, "changed": store != before}));
                events.extend(done(op, ok, &before, &store, &call.arguments));
            }
            if reply.malformed {
                events.push((None, None));
            } else if calls.is_empty() {
                events.push((Some(Event::Reply), None));
            }
        }
        Ok((calls, store, reply, events))
    }

    fn compare(&mut self) -> Result<Value> {
        let turns;
        let (length, ended) = {
            let b = self.branch.as_ref().ok_or("run something first")?;
            if b.start > 0 && b.ended.is_none() {
                return Err("after the first action only finished turns can be compared".into());
            }
            turns = b.turns;
            (b.model.words.len(), b.ended.is_some())
        };
        // A finished branch is compared with a finished one, a stopped one with as many words.
        let limit = if ended {
            self.trace()?.limits.turn + turns
        } else {
            length
        };
        if self.stock.as_ref().is_none_or(|(l, _)| *l != limit) {
            let mut b = self.fresh(&[])?;
            if ended {
                self.all(&mut b, turns + 1, &[])?;
            } else {
                self.go(&mut b, limit, &[])?;
            }
            self.stock = Some((limit, b));
        }
        let (Some(b), Some((_, s))) = (&self.branch, &self.stock) else {
            return Err("nothing to compare".into());
        };
        let (mine, stock) = (self.told(b)?, self.told(s)?);
        let equal = b.model.words == s.model.words;
        let same = b
            .model
            .words
            .iter()
            .zip(&s.model.words)
            .take_while(|(a, b)| a == b)
            .count();
        let mut told = json!({"at": self.here()?.offset, "same_words": equal, "first_difference": if equal { Value::Null } else { json!(same) },
            "same_action": mine["action"] == stock["action"], "same_calls": mine["calls"] == stock["calls"], "same_state": mine["state"] == stock["state"],
            "distance_bits": distance(&s.model.first, &b.model.first), "branch": mine, "stock": stock});
        if !b.switches.is_empty() {
            told["recipes"] = json!({"branch": {"seed": b.rules.seed, "began": recipe(b.began), "switches": b.switches},
                "stock": {"seed": s.rules.seed, "began": recipe(s.began), "switches": [], "changes": "none"}});
        }
        Ok(told)
    }

    /// Reads the recorded words and compares the odds this model gives each with the recorded ones.
    fn verify(&mut self) -> Result<Value> {
        let t = self.trace()?;
        let (output, recorded) = (t.output.clone(), t.logprobs.clone());
        let text = t.prompt.clone();
        let point = self.port.checkpoint(&text)?;
        let mut b = self.port.branch(&point);
        let (mut off, mut greedy) = (Vec::<f64>::new(), 0);
        self.port.go(&mut b, output.len(), |session, words| {
            let word = output[words.len()];
            let p = softmax(session.logits()?)[usize::try_from(word)?];
            greedy += usize::from(session.greedy(false)? == word);
            off.extend(recorded.get(words.len()).map(|want| (p.ln() - want).abs()));
            Ok::<_, Error>((word, false))
        })?;
        off.sort_by(f64::total_cmp);
        if off.is_empty() {
            return Err("the run has no recorded odds".into());
        }
        Ok(
            json!({"words": off.len(), "best_choice_was_taken": greedy, "median_difference": off[off.len() / 2], "largest_difference": off[off.len() - 1],
            "note": "natural logarithm of the odds; the recorded run chose at random, so a greedy branch may differ from it"}),
        )
    }
}

impl Branch<'_> {
    fn add(&mut self, c: &Planned) -> Result<()> {
        self.model.plan(c.place.clone(), c.change.clone(), c.span)?;
        self.names.push(c.name.clone());
        Ok(())
    }

    /// The changes that were made, consecutive words of the same one together, with the values at the first.
    fn applied(&self) -> Vec<Value> {
        let few = |v: &[f32]| {
            if v.len() <= 4 {
                json!(v)
            } else {
                json!({"count": v.len(), "first": v[..4]})
            }
        };
        let mut out: Vec<(usize, usize, usize, Value)> = Vec::new();
        for m in &self.model.made {
            if let Some(o) = out
                .iter_mut()
                .find(|o| o.0 == m.planned && o.2 + 1 == m.word)
            {
                o.2 = m.word;
                continue;
            }
            let after: Vec<f32> = match &self.model.planned()[m.planned].change {
                Change::Set(v) => v.clone(),
                Change::Scale(_, f) => m.before.iter().map(|v| v * f).collect(),
            };
            out.push((m.planned, m.word, m.word, json!({"what": self.names[m.planned], "before": few(&m.before), "after": few(&after)})));
        }
        out.into_iter()
            .map(|(_, first, last, mut v)| {
                v["words"] = json!([first, last]);
                v
            })
            .collect()
    }
}

/// A choice as it is shown.
fn recipe(c: (f32, f32)) -> Value {
    json!({"temperature": c.0, "top_p": c.1})
}

impl Branch<'_> {
    /// Another choice from the next word on, and nothing else. What it was before.
    fn switch(&mut self, to: (f32, f32)) -> Result<(f32, f32)> {
        match self.ended {
            None => {}
            Some("action") => {
                return Err("its action has no answer yet: `answer` or `next` first".into())
            }
            Some(why) => return Err(format!("this branch has ended: {why}").into()),
        }
        if self.rules.seed.is_none() {
            return Err(
                "this branch is greedy, which has no temperature; `seed N` begins a new one".into(),
            );
        }
        let from = self.rules.choice;
        self.rules.choice = to;
        self.switches.push(json!({"from_word": self.model.words.len(), "turn": self.turns, "before": recipe(from), "now": recipe(to)}));
        Ok(from)
    }
}

impl Rules {
    /// Random choices from a seed, in the middle of a thought of so many words.
    pub(crate) fn seeded(seed: u64, thought: usize) -> Self {
        Self {
            seed: Some(seed),
            choice: CHOICE,
            random: seed,
            thinking: true,
            thought,
            longest: THOUGHT,
            closing: Vec::new(),
        }
    }

    pub(crate) fn choose(&mut self, session: &Session<'_>, close_all: &[Token]) -> Result<Token> {
        // A thought that is too long is closed for the model, as in the recorded runs.
        if self.thinking && self.thought >= self.longest && self.closing.is_empty() {
            self.closing = close_all.iter().rev().copied().collect();
        }
        if let Some(word) = self.closing.pop() {
            return Ok(word);
        }
        if self.seed.is_none() {
            return Ok(session.greedy(false)?);
        }
        // SplitMix64: the same seed gives the same choices for the same odds.
        self.random = self.random.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.random;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        let u = ((z ^ (z >> 31)) >> 40) as f32 / (1u64 << 24) as f32;
        let s = Sampling {
            temperature: self.choice.0,
            top_k: 20,
            top_p: self.choice.1,
            min_p: 0.,
            seed: 0,
            max_tokens: 0,
            thought_tokens: 0,
        };
        pick(session.logits()?, &s, u).ok_or_else(|| "no word to choose".into())
    }
}

impl Trace {
    /// Whether the tools are real ones, that somebody else runs.
    fn outside(&self) -> bool {
        self.tools.is_some() || self.names[0] == "bash"
    }

    fn offset(&self, p: &Point) -> Result<usize> {
        match p {
            Point::Offset(n) if *n <= self.output.len() => Ok(*n),
            Point::Offset(_) => Err(format!("the answer has {} words", self.output.len()).into()),
            Point::Named(name) => self
                .points
                .iter()
                .find(|(n, _)| n == name)
                .map(|(_, i)| *i)
                .ok_or_else(|| {
                    format!(
                        "no point {name} here; there are {}",
                        self.points
                            .iter()
                            .map(|p| p.0)
                            .collect::<Vec<_>>()
                            .join(", ")
                    )
                    .into()
                }),
        }
    }

    /// Everything up to the point.
    fn before(&self, offset: usize) -> Vec<Token> {
        [&self.prompt[..], &self.output[..offset]].concat()
    }
}

fn points(p: &[(&str, usize)]) -> Value {
    p.iter()
        .map(|(n, i)| ((*n).to_owned(), json!(i)))
        .collect::<Map<_, _>>()
        .into()
}

/// Plays all recorded calls of a run again, without the model: receipts and states must come out as recorded.
pub fn replayed(run: &Value) -> Result<Value> {
    let none = Vec::new();
    let turns = run["turns"].as_array().unwrap_or(&none);
    let mut store = turns
        .first()
        .and_then(|t| Store::read(&t["before"]))
        .ok_or("no state of the tasks")?;
    let mut calls = 0;
    let mut events = Vec::new();
    for (n, turn) in turns.iter().enumerate() {
        if Store::read(&turn["before"]).as_ref() != Some(&store) {
            return Err(format!(
                "the recorded state before turn {n} does not follow from the calls"
            )
            .into());
        }
        for e in turn["events"].as_array().unwrap_or(&none) {
            calls += 1;
            let Some(args) = e["args"].as_object() else {
                continue;
            };
            let op = e["op"].as_str().unwrap_or_default();
            let before = store.clone();
            let (receipt, ok) = store.call(op, args);
            for (event, id) in done(op, ok, &before, &store, args) {
                events.push(json!([event.map(Event::name), id]));
            }
            if e["receipt"] != receipt
                || e["ok"] != ok
                || Store::read(&e["after"]).as_ref() != Some(&store)
            {
                return Err(
                    format!("call {calls} gives {receipt:?}, recorded {}", e["receipt"]).into(),
                );
            }
        }
    }
    Ok(json!({"calls": calls, "same": true, "events": events}))
}

/// What happened, and with which task. No event: a call that could not be read.
type Happened = (Option<Event>, Option<u32>);

fn done(
    op: &str,
    ok: bool,
    before: &Store,
    after: &Store,
    args: &Map<String, Value>,
) -> Vec<Happened> {
    let id = args
        .get("id")
        .and_then(Value::as_u64)
        .and_then(|n| u32::try_from(n).ok());
    let status = args.get("status").and_then(Value::as_str);
    let all = sage_observer::happened(op, ok, &before.tasks, &after.tasks, (id, status));
    all.into_iter().map(|(e, id)| (Some(e), id)).collect()
}

#[cfg(test)]
mod tests {
    use super::{answer, closed_before_call, parse, Value};
    use sage::{Model, Token};

    #[test]
    fn a_call_in_an_open_thought_is_read_as_a_call() {
        let call = "<tool_call>\n<function=bash>\n<parameter=command>\nls\n</parameter>\n</function>\n</tool_call>";
        let r = parse(
            &closed_before_call(&format!("Look.\n\n{call}{call}\n")).unwrap(),
            &[],
        );
        assert_eq!(
            (r.thought.as_str(), r.calls.len(), r.malformed),
            ("Look.", 2, false)
        );
        assert_eq!(r.calls[0].arguments["command"], "ls");
        // Half a call is read, and refused; words after a call, a closed thought and no call are left alone.
        assert!(
            parse(
                &closed_before_call("x <tool_call>ls</tool_call>").unwrap(),
                &[]
            )
            .malformed
        );
        for text in [
            format!("{call} and then I am done"),
            format!("a</think>{call}"),
            "Done.".into(),
        ] {
            assert_eq!(closed_before_call(&text), None);
        }
    }

    #[test]
    fn a_run_may_name_its_limits() {
        use super::{Limits, LEAST, MOST, THOUGHT};
        let l = Limits::of(&serde_json::json!({})).unwrap();
        assert_eq!(
            (l.turn, l.thought, l.room()),
            (MOST, THOUGHT, MOST + THOUGHT)
        );
        let l =
            Limits::of(&serde_json::json!({"limits": {"turn": 4096, "thought": 1024}})).unwrap();
        assert_eq!((l.turn, l.thought, l.room()), (4096, 1024, LEAST));
        assert!(Limits::of(&serde_json::json!({"limits": {"turn": 0, "thought": 9}})).is_err());
    }

    /// The next turn of a recorded run must begin with the words that are made here.
    #[test]
    #[ignore = "requires SAGE_TEST_MODEL (only its words) and SOCRATES_TRACES"]
    fn a_tools_answer_is_given_as_the_server_gave_it() {
        let var = |k: &str| std::env::var(k).unwrap();
        let model = Model::load(var("SAGE_TEST_MODEL").as_ref(), 0).unwrap();
        let (mut same, mut other) = (0, 0);
        for entry in std::fs::read_dir(var("SOCRATES_TRACES")).unwrap() {
            let run: Value =
                serde_json::from_str(&std::fs::read_to_string(entry.unwrap().path()).unwrap())
                    .unwrap();
            for pair in run["turns"]
                .as_array()
                .into_iter()
                .flatten()
                .collect::<Vec<_>>()
                .windows(2)
            {
                let ids = |t: &Value, k: &str| {
                    serde_json::from_value::<Vec<Token>>(t[k].clone()).unwrap()
                };
                // Of a shell command the output and the status were kept, and the runner put them together.
                let receipts: Vec<String> = pair[0]["events"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .filter_map(|e| {
                        let shell = || {
                            Some(format!(
                                "{}\nExit status: {}",
                                e["output"].as_str()?,
                                e["status"]
                            ))
                        };
                        e["receipt"].as_str().map(str::to_owned).or_else(shell)
                    })
                    .collect();
                let receipts: Vec<&str> = receipts.iter().map(String::as_str).collect();
                let want = ids(pair[1], "prompt_ids");
                let made = model.tokenize(&answer(&receipts), false, true).unwrap();
                assert!(want.ends_with(&made), "{} {receipts:?}", run["case"]);
                let mut all = [ids(pair[0], "prompt_ids"), ids(pair[0], "output_ids")].concat();
                all.pop();
                all.extend(made);
                if all == want {
                    same += 1
                } else {
                    other += 1
                }
            }
        }
        println!("{same} turns the same, {other} with other words before the end of the call");
        assert!(same > 20 * other);
    }
}
