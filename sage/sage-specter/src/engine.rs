//! Sage behind the loop: keeps the longest known beginning of the conversation, chooses words, limits thoughts.

use crate::turn::{Engine, Written};
use sage::{Error, Model, Session, Snapshot, Token};

#[derive(Clone, Copy, Debug)]
pub struct Sampling {
    pub temperature: f32,
    pub top_k: usize,
    pub top_p: f32,
    pub min_p: f32,
    pub seed: u64,
    pub max_tokens: usize,
    pub thought_tokens: usize,
}

pub struct Save<'m> {
    state: Snapshot<'m>,
    tokens: Vec<Token>,
}

pub struct Runtime<'m> {
    model: &'m Model,
    session: Session<'m>,
    /// What the session has read.
    tokens: Vec<Token>,
    /// The end of the last prompt. The recurrent layers cannot be cut back, so this is where the next request goes on.
    last: Option<Save<'m>>,
    context: usize,
    end_thought: Vec<Token>,
    pub sampling: Sampling,
    random: u64,
    /// Prompt tokens of the last request that were already known.
    pub cached: usize,
}

impl<'m> Runtime<'m> {
    /// # Errors
    /// When the tokenizer fails.
    pub fn new(
        model: &'m Model,
        session: Session<'m>,
        context: u32,
        sampling: Sampling,
    ) -> Result<Self, Error> {
        let end_thought = model.tokenize("\n</think>\n\n", false, true)?;
        Ok(Self {
            model,
            session,
            tokens: Vec::new(),
            last: None,
            context: context as usize,
            end_thought,
            sampling,
            random: 0,
            cached: 0,
        })
    }

    #[must_use]
    pub fn position(&self) -> usize {
        self.tokens.len()
    }

    fn feed(&mut self, tokens: &[Token]) -> Result<(), Error> {
        if self.tokens.len() + tokens.len() > self.context {
            return Err(Error::Config);
        }
        if !tokens.is_empty() {
            self.session.advance(tokens)?;
            self.tokens.extend_from_slice(tokens);
        }
        Ok(())
    }

    fn known(wanted: &[Token], have: &[Token]) -> bool {
        // An equal one needs no reading at all: the session and a save both have the logits of their end.
        !have.is_empty() && wanted.starts_with(have)
    }

    #[expect(
        clippy::cast_precision_loss,
        reason = "a random number between 0 and 1"
    )]
    fn uniform(&mut self) -> f32 {
        // splitmix64
        self.random = self.random.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.random;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ (z >> 31)) >> 40) as f32 / (1_u64 << 24) as f32
    }

    fn choose(&mut self) -> Result<Token, Error> {
        if self.sampling.temperature <= 0.0 {
            return self.session.greedy(false);
        }
        let u = self.uniform();
        pick(self.session.logits()?, &self.sampling, u).ok_or(Error::NoLogits)
    }
}

/// The best `top_k`, of these the first that make up `top_p`, then the temperature, in llama-server's order.
/// With `u` from 0 to 1 the choice is fixed.
#[must_use]
pub fn pick(logits: &[f32], s: &Sampling, u: f32) -> Option<Token> {
    let mut best: Vec<(f32, usize)> = logits
        .iter()
        .copied()
        .zip(0..)
        .filter(|(l, _)| l.is_finite())
        .collect();
    let k = if s.top_k == 0 {
        best.len()
    } else {
        s.top_k.min(best.len())
    };
    if k == 0 {
        return None;
    }
    if k < best.len() {
        best.select_nth_unstable_by(k - 1, |a, b| b.0.total_cmp(&a.0));
        best.truncate(k);
    }
    best.sort_unstable_by(|a, b| b.0.total_cmp(&a.0));
    let top = best[0].0;
    let total: f32 = best.iter().map(|(l, _)| (l - top).exp()).sum();
    let mut sum = 0.0;
    let mut keep = 0;
    for (l, _) in &best {
        let p = (l - top).exp();
        if keep > 0 && (sum >= s.top_p * total || p < s.min_p) {
            break;
        }
        sum += p;
        keep += 1;
    }
    best.truncate(keep);
    let weight = |l: f32| ((l - top) / s.temperature).exp();
    let mut left = u * best.iter().map(|(l, _)| weight(*l)).sum::<f32>();
    for (l, id) in &best {
        left -= weight(*l);
        if left < 0.0 {
            return Token::try_from(*id).ok();
        }
    }
    best.last().and_then(|(_, id)| Token::try_from(*id).ok())
}

impl<'m> Engine for Runtime<'m> {
    type Save = Save<'m>;
    type Error = Error;

    fn prompt(&mut self, text: &str) -> Result<(), Error> {
        self.random = self.sampling.seed;
        let wanted = self.model.tokenize(text, false, true)?;
        if wanted.len() >= self.context {
            return Err(Error::Config);
        }
        if !Self::known(&wanted, &self.tokens) {
            match self.last.take() {
                Some(save) if Self::known(&wanted, &save.tokens) => self.rewind(&save)?,
                _ => {
                    self.session.reset()?;
                    self.tokens.clear();
                }
            }
        }
        self.cached = self.tokens.len();
        self.feed(&wanted[self.cached..])?;
        self.last = Some(self.save()?);
        Ok(())
    }

    fn save(&mut self) -> Result<Save<'m>, Error> {
        Ok(Save {
            state: self.session.snapshot()?,
            tokens: self.tokens.clone(),
        })
    }

    fn rewind(&mut self, save: &Save<'m>) -> Result<(), Error> {
        self.session.restore(&save.state)?;
        self.tokens.clone_from(&save.tokens);
        Ok(())
    }

    fn write(&mut self, opening: &str) -> Result<Written, Error> {
        let start = self.tokens.len();
        let opening = self.model.tokenize(opening, false, true)?;
        self.feed(&opening)?;
        let mut thinking = true;
        let mut ended = false;
        let mut written = 0;
        while written < self.sampling.max_tokens
            && self.tokens.len() + self.end_thought.len() < self.context
        {
            if thinking && written >= self.sampling.thought_tokens {
                let end = self.end_thought.clone();
                self.feed(&end)?;
                written += end.len();
                thinking = false;
                continue;
            }
            let token = self.choose()?;
            written += 1;
            if self.model.is_eog(token)? {
                ended = true;
                break;
            }
            self.feed(&[token])?;
            thinking = thinking && self.model.detokenize(&[token], false, true)? != b"</think>";
        }
        let bytes = self.model.detokenize(&self.tokens[start..], false, true)?;
        Ok(Written {
            text: String::from_utf8_lossy(&bytes).into_owned(),
            tokens: written,
            ended,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn picks_within_its_limits() {
        let s = Sampling {
            temperature: 0.7,
            top_k: 3,
            top_p: 0.8,
            min_p: 0.0,
            seed: 0,
            max_tokens: 1,
            thought_tokens: 1,
        };
        let logits = [0.0, 5.0, 4.5, 4.0, -9.0, f32::NEG_INFINITY];
        let mut seen = [0; 6];
        for i in 0_u16..1000 {
            seen[usize::try_from(pick(&logits, &s, f32::from(i) / 1000.0).unwrap()).unwrap()] += 1;
        }
        // 0.51 and 0.31 of the best three make up 0.8; the third is never taken.
        assert_eq!(seen[0] + seen[3] + seen[4] + seen[5], 0);
        assert!((660..684).contains(&seen[1]), "{seen:?}");
        assert_eq!(pick(&logits, &Sampling { top_p: 0.0, ..s }, 0.99), Some(1));
        assert_eq!(pick(&[], &s, 0.5), None);
    }
}
