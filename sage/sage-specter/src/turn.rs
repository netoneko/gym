//! One turn: save, guess, judge, then commit or rewind.
//!
//! Keeps nothing between requests. What was done and whether it was gone over is read from the conversation the
//! client sends back, so a restart loses only cached state.

use crate::format::{parse, render, Error as FormatError, Reply};
use sage_machine::{Limits, Machine, Outcome, Reason, Rules, Step, Verdict};
use serde_json::Value;

/// Opens the second try after an answer that was held back. It is the start of the model's own thought, so the
/// conversation needs no extra message, and finding it there later says that the review has been done.
pub const REVIEW: &str = "Before I answer, I go through the request part by part and check what my commands really changed.";

#[derive(Clone, Debug, Default)]
pub struct Written {
    /// Everything after the prompt, the given opening included, without the end token.
    pub text: String,
    pub tokens: usize,
    /// The model ended by itself.
    pub ended: bool,
}

#[expect(
    clippy::missing_errors_doc,
    reason = "every call fails only when the engine does"
)]
pub trait Engine {
    type Save;
    type Error;
    /// Stand at the end of this prompt.
    fn prompt(&mut self, text: &str) -> Result<(), Self::Error>;
    fn save(&mut self) -> Result<Self::Save, Self::Error>;
    fn rewind(&mut self, save: &Self::Save) -> Result<(), Self::Error>;
    /// Write on after `opening`, which counts as written.
    fn write(&mut self, opening: &str) -> Result<Written, Self::Error>;
}

#[derive(Debug)]
pub enum Error<E> {
    Format(FormatError),
    Engine(E),
}

/// A guess that was taken back. For the log only: the model and the client's conversation never see it.
#[derive(Clone, Debug)]
pub struct Spook {
    pub reason: Reason,
    pub written: Written,
}

#[derive(Clone, Debug)]
pub struct Turn {
    pub reply: Reply,
    pub written: Written,
    pub spooks: Vec<Spook>,
}

/// The state of the current request, read from its conversation.
fn machine(messages: &[Value], rules: Rules, limits: Limits) -> Machine {
    let request = messages
        .iter()
        .rposition(|m| m["role"] == "user")
        .map_or(0, |i| i + 1);
    let mut machine = Machine::new(rules, limits, false);
    for message in &messages[request..] {
        if message["reasoning_content"]
            .as_str()
            .is_some_and(|t| t.trim_start().starts_with(REVIEW))
        {
            machine.already_reviewed();
        }
        for _ in message["tool_calls"].as_array().into_iter().flatten() {
            // Only the review is in use here, and the client does not say what changed.
            machine.judge(Step::Call { key: 0 });
            machine.observe(Outcome {
                ok: true,
                changed: false,
            });
        }
    }
    machine
}

/// Answer the conversation.
///
/// # Errors
/// When the conversation cannot be shown to the model, or the engine fails.
pub fn turn<E: Engine>(
    engine: &mut E,
    messages: &[Value],
    tools: &[Value],
    review: bool,
) -> Result<Turn, Error<E::Error>> {
    let prompt = render(messages, tools).map_err(Error::Format)?;
    let mut machine = machine(
        messages,
        Rules {
            review,
            ..Rules::NONE
        },
        Limits::default(),
    );
    engine.prompt(&prompt).map_err(Error::Engine)?;
    // A save costs time and memory: only where a stop would be held.
    let save = machine
        .peek(Step::Stop)
        .map(|_| engine.save())
        .transpose()
        .map_err(Error::Engine)?;
    let mut spooks = Vec::new();
    let mut opening = "";
    loop {
        let written = engine.write(opening).map_err(Error::Engine)?;
        let reply = parse(&written.text, tools);
        let stops = written.ended && reply.calls.is_empty() && !reply.malformed;
        if let (true, Some(save)) = (stops, &save) {
            if let Verdict::Rewind(reason) = machine.judge(Step::Stop) {
                spooks.push(Spook { reason, written });
                engine.rewind(save).map_err(Error::Engine)?;
                opening = REVIEW;
                continue;
            }
        }
        return Ok(Turn {
            reply,
            written,
            spooks,
        });
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    /// Writes what it is told to, one text for each try.
    #[derive(Default)]
    struct Actor {
        script: Vec<&'static str>,
        prompt: String,
        openings: Vec<String>,
        saves: usize,
        rewinds: usize,
    }

    impl Engine for Actor {
        type Save = String;
        type Error = ();
        fn prompt(&mut self, text: &str) -> Result<(), ()> {
            text.clone_into(&mut self.prompt);
            Ok(())
        }
        fn save(&mut self) -> Result<String, ()> {
            self.saves += 1;
            Ok(self.prompt.clone())
        }
        fn rewind(&mut self, save: &String) -> Result<(), ()> {
            assert_eq!(*save, self.prompt);
            self.rewinds += 1;
            Ok(())
        }
        fn write(&mut self, opening: &str) -> Result<Written, ()> {
            self.openings.push(opening.to_owned());
            let text = format!("{opening}{}", self.script.remove(0));
            Ok(Written {
                text,
                tokens: 1,
                ended: true,
            })
        }
    }

    const DONE: &str = "\n</think>\n\nDone!";
    const LOOK: &str = "\n</think>\n\n<tool_call>\n<function=bash>\n<parameter=command>\nls\n</parameter>\n</function>\n</tool_call>";

    fn worked(thought: &str) -> Vec<Value> {
        vec![
            json!({"role":"user","content":"two things"}),
            json!({"role":"assistant","content":"","reasoning_content":thought,"tool_calls":[{"function":{"name":"bash","arguments":"{\"command\":\"true\"}"}}]}),
            json!({"role":"tool","content":"Exit status: 0"}),
        ]
    }

    #[test]
    fn a_false_done_becomes_a_look() {
        let mut a = Actor {
            script: vec![DONE, LOOK],
            ..Actor::default()
        };
        let t = turn(&mut a, &worked("x"), &[], true).unwrap();
        assert_eq!((t.spooks.len(), t.reply.calls.len(), a.rewinds), (1, 1, 1));
        assert_eq!(a.openings, ["", REVIEW]);
        assert!(t.reply.thought.starts_with(REVIEW));
    }

    #[test]
    fn it_asks_once_even_when_the_answer_stays() {
        let mut a = Actor {
            script: vec![DONE, DONE],
            ..Actor::default()
        };
        let t = turn(&mut a, &worked("x"), &[], true).unwrap();
        assert_eq!((t.spooks.len(), t.reply.text.as_str()), (1, "Done!"));
        // The next request shows the review in its conversation: no save, no hold.
        let mut a = Actor {
            script: vec![DONE],
            ..Actor::default()
        };
        let t = turn(&mut a, &worked(&t.reply.thought), &[], true).unwrap();
        assert_eq!((t.spooks.len(), a.saves), (0, 0));
    }

    #[test]
    fn talk_and_commands_take_the_short_way() {
        let mut a = Actor {
            script: vec![DONE],
            ..Actor::default()
        };
        let t = turn(&mut a, &[json!({"role":"user","content":"hi"})], &[], true).unwrap();
        assert_eq!((t.spooks.len(), a.saves), (0, 0));
        let mut a = Actor {
            script: vec![LOOK],
            ..Actor::default()
        };
        assert!(turn(&mut a, &worked("x"), &[], true)
            .unwrap()
            .spooks
            .is_empty());
        let mut a = Actor {
            script: vec![DONE],
            ..Actor::default()
        };
        assert_eq!(
            (
                turn(&mut a, &worked("x"), &[], false).unwrap().spooks.len(),
                a.saves
            ),
            (0, 0)
        );
    }

    #[test]
    fn a_new_request_is_new_work() {
        let mut m = worked(REVIEW);
        m.extend([
            json!({"role":"assistant","content":"Done!"}),
            json!({"role":"user","content":"and now?"}),
        ]);
        m.extend(worked("x").split_off(1));
        let mut a = Actor {
            script: vec![DONE, DONE],
            ..Actor::default()
        };
        assert_eq!(turn(&mut a, &m, &[], true).unwrap().spooks.len(), 1);
    }
}
