//! What Socrates can be told. A program can build these itself; the prompt reads them from text.

use sage::debug::Test;
#[derive(Clone, Debug, PartialEq)]
pub enum Command {
    /// The recorded runs whose name has this in it.
    Runs(String),
    Load {
        trace: String,
        turn: usize,
    },
    Seek(Point),
    Verify,
    Inspect(Selector),
    Set {
        at: Selector,
        value: f32,
        span: usize,
    },
    Scale {
        at: Selector,
        factor: f32,
        span: usize,
    },
    Patch {
        at: Selector,
        trace: String,
        turn: usize,
        point: Point,
        span: usize,
    },
    /// Words of ours, put there as if the model had written them.
    Force(String),
    /// None is greedy.
    Seed(Option<u64>),
    /// Temperature, and the share of the odds that may be chosen from. That share is cut off first.
    Choice(f32, f32),
    /// The same for the branch as it stands, from its next word on. Nothing is dropped or drawn again.
    ChoiceLive(f32, f32),
    /// None lists them.
    Break(Option<Break>),
    /// One by its number, or all.
    Unbreak(Option<usize>),
    Run(usize),
    /// Through all actions, to an answer.
    RunAll,
    /// Hands the tool's answer over; the branch then stands at the end of the new prompt.
    Next,
    /// What a sandbox said to the branch's shell commands, one text for each: Socrates runs none himself.
    Answer(Vec<String>),
    /// How many tokens a text is, before it is forced.
    Count(String),
    /// A text as tokens, and tokens as a text; marks are read as marks.
    Tokens(String),
    Text(Vec<sage::Token>),
    Reset,
    Compare,
    Show,
    Help,
    Quit,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Point {
    /// So many words of the recorded answer have been read.
    Offset(usize),
    Named(String),
}

/// `layer23.ffn_swiglu[9261]`, `[0..256]`, `[*]`, or `layer3.attn_gated.head5`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Selector {
    pub layer: u32,
    pub part: String,
    pub place: Place,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Place {
    One(usize),
    Range(usize, usize),
    Head(usize),
    All,
}

/// Where a run stops by itself.
#[derive(Clone, Debug, PartialEq)]
pub enum Break {
    /// After the word that ends the thought, or begins a call.
    Close,
    Call,
    /// As soon as this is in what the branch wrote.
    Text(String),
    /// Before a word whose best choice has less than this chance.
    Odds(f32),
    /// Before a word whose reading brings a place to this.
    Value(Selector, Test),
}

impl std::fmt::Display for Break {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::Close => f.write_str("thinking_close"),
            Self::Call => f.write_str("tool_marker"),
            Self::Text(t) => write!(f, "text {t}"),
            Self::Odds(p) => write!(f, "odds < {p}"),
            Self::Value(at, Test::Above(v)) => write!(f, "{at} > {v}"),
            Self::Value(at, Test::Below(v)) => write!(f, "{at} < {v}"),
            Self::Value(at, Test::SizeAbove(v)) => write!(f, "{at} size > {v}"),
            Self::Value(at, Test::SizeBelow(v)) => write!(f, "{at} size < {v}"),
        }
    }
}

impl std::fmt::Display for Selector {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "layer{}.{}", self.layer, self.part)?;
        match self.place {
            Place::One(i) => write!(f, "[{i}]"),
            Place::Range(a, b) => write!(f, "[{a}..{b}]"),
            Place::Head(h) => write!(f, ".head{h}"),
            Place::All => f.write_str("[*]"),
        }
    }
}

impl Selector {
    pub fn tensor(&self) -> String {
        format!("{}-{}", self.part, self.layer)
    }

    pub fn read(text: &str) -> Result<Self, String> {
        let bad = || {
            format!("{text}: expected something like layer23.ffn_swiglu[9261], [0..256], [*] or layer3.attn_gated.head5")
        };
        let (layer, rest) = text
            .strip_prefix("layer")
            .and_then(|t| t.split_once('.'))
            .ok_or_else(bad)?;
        let layer = layer.parse().map_err(|_| bad())?;
        let (part, place) = if let Some((part, head)) = rest.split_once(".head") {
            (part, Place::Head(head.parse().map_err(|_| bad())?))
        } else if let Some((part, inner)) = rest.split_once('[') {
            let inner = inner.strip_suffix(']').ok_or_else(bad)?;
            let place = if inner == "*" {
                Place::All
            } else if let Some((a, b)) = inner.split_once("..") {
                let (a, b) = (a.parse().map_err(|_| bad())?, b.parse().map_err(|_| bad())?);
                if a >= b {
                    return Err(format!("{text}: the range is empty"));
                }
                Place::Range(a, b)
            } else {
                Place::One(inner.parse().map_err(|_| bad())?)
            };
            (part, place)
        } else {
            (rest, Place::All)
        };
        if part.is_empty() || !part.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_') {
            return Err(bad());
        }
        Ok(Self {
            layer,
            part: part.into(),
            place,
        })
    }
}

pub const HELP: &str = "\
runs [TEXT]                    the recorded runs, or those with TEXT in the name
load TRACE [TURN]              open a recorded run; TURN counts from 0
seek POINT                     prompt_end, thinking_close, tool_marker, action_start, end, or a number of words
verify                         does this model give the recorded words the recorded odds?
inspect SELECTOR               the values at this point, before any change
set SELECTOR VALUE [for N]     change it when the next word is read; `for N`: the next N words
scale SELECTOR FACTOR [for N]
patch SELECTOR TRACE[:TURN] POINT [for N]    take the values from another run
force TEXT                     put these words there as if the model had written them, at most 8 tokens; \\n and \\s are a line end and a space
count TEXT                     how many tokens that is
seed N | seed greedy           how to choose words; greedy at the start
choice T P                     temperature, and top_p, which is cut off before it; 0.7 0.8 as in the recorded runs at the start
choice_live T P                the same for this branch from its next word on: its words, random numbers, limits and tasks stay. Not after an action without an answer
break                          the breakpoints; `unbreak N` or `unbreak all` removes them
break SELECTOR > VALUE         stop before a word that brings any of these values above it; also <
break SELECTOR size > VALUE    the same for their length together: a whole layer; also <
break odds < 0.6               stop where the best next word has less chance than this
break text TEXT                stop as soon as this is written
break thinking_close           or tool_marker
run [N]                        go on to the first complete action, or N words; again to continue
next                           after an action: give the tool's answer; then inspect, set or run
tokens TEXT, text LIST         a JSON text as a list of tokens, and back
answer LIST                    after shell commands: what each gave, a JSON list of texts; then inspect, set or run
run all                        through all actions to the final answer, at most 12
reset                          drop all changes, back to the point
compare                        this branch against the same one without changes
show                           the path as a listing
quit
SELECTOR: layer23.ffn_swiglu[9261], [0..256], [*], layer3.attn_gated.head5";

/// The most tokens that may be forced at once: a nudge, not an answer.
pub const FORCED: usize = 8;

/// The most words one `run`, and one change, may last.
pub const MOST: usize = 768;

impl Command {
    pub fn read(line: &str) -> Result<Self, String> {
        let mut words: Vec<&str> = line.split_whitespace().collect();
        let name = words.first().copied().ok_or("nothing to do")?;
        let mut span = 1;
        if ["set", "scale", "patch"].contains(&name)
            && words.len() > 2
            && words[words.len() - 2] == "for"
        {
            span = number(words[words.len() - 1])?;
            if !(1..=MOST).contains(&span) {
                return Err(format!("a change lasts 1 to {MOST} words"));
            }
            words.truncate(words.len() - 2);
        }
        let float = |s: &str| {
            s.parse::<f32>()
                .ok()
                .filter(|v| v.is_finite())
                .ok_or_else(|| format!("{s} is no finite number"))
        };
        Ok(match (name, &words[1..]) {
            ("runs", []) => Self::Runs(String::new()),
            ("runs", [t]) => Self::Runs((*t).into()),
            ("break", []) => Self::Break(None),
            ("break", ["thinking_close"]) => Self::Break(Some(Break::Close)),
            ("break", ["tool_marker"]) => Self::Break(Some(Break::Call)),
            ("break", ["text", _, ..]) => {
                let text = line
                    .trim_start()
                    .strip_prefix("break")
                    .unwrap_or_default()
                    .trim_start();
                Self::Break(Some(Break::Text(
                    text.strip_prefix("text").unwrap_or_default().trim().into(),
                )))
            }
            ("break", ["odds", "<", p]) => match float(p)? {
                p if p > 0. && p <= 1. => Self::Break(Some(Break::Odds(p))),
                _ => return Err("odds are between 0 and 1".into()),
            },
            ("break", [s, how @ .., v]) => {
                let (at, v) = (Selector::read(s)?, float(v)?);
                let test = match how {
                    [">"] => Test::Above(v),
                    ["<"] => Test::Below(v),
                    ["size", ">"] => Test::SizeAbove(v),
                    ["size", "<"] => Test::SizeBelow(v),
                    _ => return Err("break SELECTOR [size] > VALUE, or <".into()),
                };
                Self::Break(Some(Break::Value(at, test)))
            }
            ("unbreak", ["all"]) => Self::Unbreak(None),
            ("unbreak", [n]) => Self::Unbreak(Some(number(n)?)),
            ("load", [t]) => Self::Load {
                trace: (*t).into(),
                turn: 0,
            },
            ("load", [t, n]) => Self::Load {
                trace: (*t).into(),
                turn: number(n)?,
            },
            ("seek", [p]) => Self::Seek(point(p)),
            ("verify", []) => Self::Verify,
            ("inspect", [s]) => Self::Inspect(Selector::read(s)?),
            ("set", [s, v]) => Self::Set {
                at: Selector::read(s)?,
                value: float(v)?,
                span,
            },
            ("scale", [s, v]) => Self::Scale {
                at: Selector::read(s)?,
                factor: float(v)?,
                span,
            },
            ("patch", [s, t, p]) => {
                let (trace, turn) = match t.rsplit_once(':') {
                    Some((t, n)) => (t, number(n)?),
                    None => (*t, 0),
                };
                Self::Patch {
                    at: Selector::read(s)?,
                    trace: trace.into(),
                    turn,
                    point: point(p),
                    span,
                }
            }
            ("force", [_, ..]) => Self::Force(spelled(line, "force")),
            ("count", [_, ..]) => Self::Count(spelled(line, "count")),
            ("tokens", [_, ..]) => {
                let text = line.trim_start().strip_prefix("tokens").unwrap_or_default();
                Self::Tokens(
                    serde_json::from_str(text)
                        .map_err(|e| format!("tokens takes a JSON text: {e}"))?,
                )
            }
            ("text", [_, ..]) => {
                let ids = line.trim_start().strip_prefix("text").unwrap_or_default();
                Self::Text(
                    serde_json::from_str(ids)
                        .map_err(|e| format!("text takes a JSON list of tokens: {e}"))?,
                )
            }
            ("answer", [_, ..]) => {
                let text = line.trim_start().strip_prefix("answer").unwrap_or_default();
                Self::Answer(
                    serde_json::from_str(text)
                        .map_err(|e| format!("answer takes a JSON list of texts: {e}"))?,
                )
            }
            ("choice" | "choice_live", [t, p]) => match (float(t)?, float(p)?) {
                (t, p) if t > 0. && p > 0. && p <= 1. => {
                    if name == "choice" {
                        Self::Choice(t, p)
                    } else {
                        Self::ChoiceLive(t, p)
                    }
                }
                _ => return Err("a temperature above 0, and a share above 0 and up to 1".into()),
            },
            ("seed", ["greedy"]) => Self::Seed(None),
            ("seed", [n]) => Self::Seed(Some(n.parse().map_err(|_| format!("{n} is no seed"))?)),
            ("run", []) => Self::Run(MOST),
            ("run", ["all"]) => Self::RunAll,
            ("next", []) => Self::Next,
            ("run", [n]) => {
                let n = number(n)?;
                if !(1..=MOST).contains(&n) {
                    return Err(format!("run takes 1 to {MOST} words"));
                }
                Self::Run(n)
            }
            ("reset", []) => Self::Reset,
            ("compare", []) => Self::Compare,
            ("show", []) => Self::Show,
            ("help", []) => Self::Help,
            ("quit" | "exit", []) => Self::Quit,
            _ => return Err(format!("not understood: {line}. Try help")),
        })
    }
}

/// The text after a command's name, with its marks for a line end and a space read.
fn spelled(line: &str, name: &str) -> String {
    let text = line.trim_start().strip_prefix(name).unwrap_or_default();
    text.trim().replace("\\n", "\n").replace("\\s", " ")
}

fn number(s: &str) -> Result<usize, String> {
    s.parse().map_err(|_| format!("{s} is no whole number"))
}

fn point(s: &str) -> Point {
    s.parse()
        .map_or_else(|_| Point::Named(s.into()), Point::Offset)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reads_selectors_and_spans() {
        let at = Selector::read("layer23.ffn_swiglu[9261]").unwrap();
        assert_eq!(
            (at.tensor().as_str(), &at.place),
            ("ffn_swiglu-23", &Place::One(9261))
        );
        assert_eq!(
            Selector::read("layer3.attn_gated.head5").unwrap().place,
            Place::Head(5)
        );
        assert_eq!(
            Selector::read("layer0.l_out[2..4]").unwrap().place,
            Place::Range(2, 4)
        );
        assert_eq!(
            Command::read("set layer23.ffn_swiglu[9261] 0 for 4"),
            Ok(Command::Set {
                at,
                value: 0.,
                span: 4
            })
        );
        assert_eq!(Command::read("run"), Ok(Command::Run(MOST)));
        assert_eq!(
            Command::read("choice_live 1.2 0.95"),
            Ok(Command::ChoiceLive(1.2, 0.95))
        );
        assert_eq!(
            Command::read(r"force \s\nSo"),
            Ok(Command::Force(" \nSo".into()))
        );
        assert_eq!(
            Command::read(r"count \sSo"),
            Ok(Command::Count(" So".into()))
        );
        assert_eq!(
            Command::read(r#"answer ["a  b\nExit status: 0"]"#),
            Ok(Command::Answer(vec!["a  b\nExit status: 0".into()]))
        );
    }

    #[test]
    fn refuses_what_makes_no_sense() {
        for line in [
            "",
            "jump",
            "run 0",
            "run 100000",
            "set layer1.l_out[3] NaN",
            "set layer1.l_out[3] inf",
            "set layer1.l_out[4..4] 0",
            "set l_out[3] 0",
            "set layer1.l_out[-1] 0",
            "scale layer1.l_out[3] 2 for 0",
            "set layer1.l_out[3 0",
            "set layer1.l-out[3] 0",
            "load",
            "seed x",
            "choice 0 0.8",
            "choice 1 1.5",
            "choice 1",
            "choice_live 0 0.8",
            "choice_live 1 0",
            "choice_live 1",
            "break odds < 7",
            "break layer1.l_out[3] = 2",
            "break layer1.l_out[3] > much",
            "break text",
            "unbreak",
            "force",
            "count",
            "answer",
            "answer done",
            "tokens x",
            "text [\"a\"]",
            "text",
            "answer [1]",
            "inspect layerx.l_out[0]",
        ] {
            assert!(Command::read(line).is_err(), "{line}");
        }
    }
}
