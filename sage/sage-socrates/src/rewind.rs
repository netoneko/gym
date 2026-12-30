//! Goes back to words of a recorded thought and lets the model go on from there many times. How often it still comes to an outcome, word for
//! word, shows where the outcome was lost or won. Nothing in the model is changed; only the random choices after the word differ.

use crate::engine::Rules;
use sage::{debug::Port, Config, Model, Token};
use serde_json::{json, Value};

type Error = Box<dyn std::error::Error>;

/// Words for a whole turn, with the call.
const LIMIT: usize = 512;

pub struct Rewind<'m> {
    port: Port<'m>,
    close: Token,
    close_all: Vec<Token>,
}

/// The name in the first `<function=NAME>`.
fn called(text: &str) -> Option<&str> {
    let rest = text
        .split_once("<tool_call>")?
        .1
        .split_once("<function=")?
        .1;
    rest.split_once('>').map(|(name, _)| name)
}

impl<'m> Rewind<'m> {
    pub fn new(model: &'m Model, config: Config) -> Result<Self, Error> {
        let close = match model.tokenize("</think>", false, true)?[..] {
            [id] => id,
            _ => return Err("</think> is not one token of this model".into()),
        };
        Ok(Self {
            port: Port::new(model, config)?,
            close,
            close_all: model.tokenize("\n</think>\n\n", false, true)?,
        })
    }

    /// From the word `at` of `output`, once for each seed, up to the name of the first tool or the end. `at` must lie in the thought.
    pub fn from(
        &mut self,
        prompt: &[Token],
        output: &[Token],
        at: usize,
        seeds: std::ops::Range<u64>,
    ) -> Result<Vec<Value>, Error> {
        let before = output.get(..at).ok_or("the turn is not that long")?;
        if before.contains(&self.close) {
            return Err("the thought is over at this word".into());
        }
        let point = self.port.checkpoint(&[prompt, before].concat())?;
        let mut out = Vec::new();
        for seed in seeds {
            let mut branch = self.port.branch(&point);
            let mut rules = Rules::seeded(seed, at);
            let (model, close, close_all) = (self.port.model(), self.close, &self.close_all);
            self.port.go(&mut branch, LIMIT, |session, words| {
                let word = rules.choose(session, close_all)?;
                rules.thinking &= word != close;
                rules.thought += usize::from(rules.thinking);
                let mut stop = model.is_eog(word)?;
                if !rules.thinking && !stop {
                    let since = words
                        .iter()
                        .rposition(|&w| w == close)
                        .unwrap_or(words.len());
                    let rest = [&words[since..], &[word]].concat();
                    stop = called(&String::from_utf8_lossy(
                        &model.detokenize(&rest, false, true)?,
                    ))
                    .is_some();
                }
                Ok::<_, Error>((word, stop))
            })?;
            let text = String::from_utf8_lossy(&model.detokenize(&branch.words, false, true)?)
                .into_owned();
            let after = text.rsplit_once("</think>").map_or("", |t| t.1);
            out.push(json!({"at": at, "seed": seed, "first": called(after).unwrap_or("reply"), "words": branch.words.len(), "text": text}));
        }
        Ok(out)
    }
}

#[cfg(test)]
mod tests {
    use super::called;

    #[test]
    fn finds_the_first_tool() {
        assert_eq!(
            called("\n<tool_call>\n<function=task_add>\n<par"),
            Some("task_add")
        );
        assert_eq!(
            (
                called("<tool_call>\n<function=task"),
                called("<function=x>"),
                called("Done.")
            ),
            (None, None, None)
        );
    }
}
