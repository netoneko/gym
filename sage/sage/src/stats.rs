//! Bounded, read-only statistics for a single turn.
use crate::{Session, Token};
use serde_json::{json, Value};
use std::{collections::BTreeMap, error::Error, io::Write, time::Duration};

#[derive(Clone, Copy, Debug)]
pub struct TokenStats {
    pub probability: f64,
    pub entropy: f64,
    pub margin: f64,
}

impl TokenStats {
    /// Full-vocabulary softmax, entropy in nats, and the top-two logit gap.
    /// Negative infinity is a masked token. No sampler filters are applied.
    pub fn measure(logits: &[f32], chosen: Token) -> Option<Self> {
        let chosen = f64::from(*logits.get(usize::try_from(chosen).ok()?)?);
        let mut first = f32::NEG_INFINITY;
        let mut second = f32::NEG_INFINITY;
        for &logit in logits {
            if logit.is_nan() || logit == f32::INFINITY {
                return None;
            }
            if logit > first {
                second = first;
                first = logit;
            } else if logit > second {
                second = logit;
            }
        }
        if !second.is_finite() {
            return None;
        }
        let first = f64::from(first);
        let mut mass = 0.0;
        let mut moment = 0.0;
        for &logit in logits {
            if logit.is_finite() {
                let centered = f64::from(logit) - first;
                let weight = centered.exp();
                mass += weight;
                moment += weight * centered;
            }
        }
        Some(Self {
            probability: (chosen - first).exp() / mass,
            entropy: mass.ln() - moment / mass,
            margin: first - f64::from(second),
        })
    }
}

#[derive(Default)]
struct Summary {
    sum: f64,
    min: f64,
    last: f64,
}

impl Summary {
    fn add(&mut self, value: f64, n: usize) {
        self.sum += value;
        self.min = if n == 0 { value } else { self.min.min(value) };
        self.last = value;
    }

    fn report(&self, n: usize) -> Value {
        if n == 0 {
            return Value::Null;
        }
        json!({"mean": self.sum / n as f64, "min": self.min, "last": self.last})
    }
}

#[derive(Clone, Copy)]
pub enum Point {
    Prompt = 0,
    Thinking = 1,
    End = 2,
}

const POINTS: [&str; 3] = ["prompt", "thinking", "end"];

#[derive(Default)]
pub struct TurnStats {
    measures: [Summary; 3],
    count: usize,
    rows: [Option<Vec<Vec<f32>>>; 3],
}

impl TurnStats {
    pub fn observe_token(&mut self, logits: &[f32], chosen: Token) -> Option<()> {
        let stats = TokenStats::measure(logits, chosen)?;
        for (summary, value) in
            self.measures
                .iter_mut()
                .zip([stats.probability, stats.entropy, stats.margin])
        {
            summary.add(value, self.count);
        }
        self.count += 1;
        Some(())
    }

    /// Retain only the selected row at this boundary, replacing any earlier sample at it.
    pub fn capture(
        &mut self,
        session: &Session<'_>,
        reporter: &Reporter,
        point: Point,
    ) -> crate::Result<()> {
        if !reporter.blocks.is_empty() {
            self.rows[point as usize] = Some(
                (0..reporter.blocks.len())
                    .map(|i| session.residual(i).map(<[f32]>::to_vec))
                    .collect::<crate::Result<_>>()?,
            );
        }
        Ok(())
    }
}

#[derive(Default)]
pub struct Reporter {
    blocks: Vec<u32>,
    readouts: BTreeMap<String, LinearReadout>,
    previous: [Option<Vec<Vec<f32>>>; 3],
}

pub struct LinearReadout {
    pub block: u32,
    pub weights: Vec<f32>,
    pub bias: f64,
}

fn dot(left: &[f32], right: &[f32]) -> f64 {
    left.iter()
        .zip(right)
        .map(|(&a, &b)| f64::from(a) * f64::from(b))
        .sum()
}

fn cosine(left: &[f32], right: &[f32]) -> Option<f64> {
    let norm = (dot(left, left) * dot(right, right)).sqrt();
    (norm > 0.0).then(|| (dot(left, right) / norm).clamp(-1.0, 1.0))
}

impl Reporter {
    pub fn new(
        blocks: Vec<u32>,
        readouts: BTreeMap<String, LinearReadout>,
    ) -> Result<Self, Box<dyn Error>> {
        if blocks.len() > 8
            || readouts.len() > 32
            || readouts.iter().any(|(name, r)| {
                name.is_empty()
                    || name.len() > 64
                    || !name
                        .bytes()
                        .all(|b| b.is_ascii_alphanumeric() || b"_-.".contains(&b))
                    || !blocks.contains(&r.block)
                    || !r.bias.is_finite()
                    || r.weights.iter().any(|w| !w.is_finite())
            })
        {
            return Err("invalid blocks or linear readouts".into());
        }
        Ok(Self {
            blocks,
            readouts,
            ..Self::default()
        })
    }

    pub fn blocks(&self) -> &[u32] {
        &self.blocks
    }

    pub fn new_run(&mut self) {
        self.previous = Default::default();
    }

    /// Raw output is little-endian F32 in prompt, thinking, end order, then
    /// in configured block order. Missing points contribute no bytes.
    pub fn finish(
        &mut self,
        turn: TurnStats,
        prompt_tokens: usize,
        prefill: Duration,
        decode: Duration,
        mode: &str,
        mut raw: Option<&mut dyn Write>,
    ) -> Result<Value, Box<dyn Error>> {
        let mut states = serde_json::Map::new();
        for (phase, point) in POINTS.into_iter().enumerate() {
            let Some(rows) = &turn.rows[phase] else {
                states.insert(point.into(), Value::Null);
                continue;
            };
            let mut blocks = Vec::new();
            for (i, (&block, row)) in self.blocks.iter().zip(rows).enumerate() {
                if row.iter().any(|v| !v.is_finite()) {
                    return Err("non-finite residual".into());
                }
                let mut named = serde_json::Map::new();
                for (name, readout) in self.readouts.iter().filter(|(_, r)| r.block == block) {
                    if row.len() != readout.weights.len() {
                        return Err(format!("readout {name} has the wrong residual width").into());
                    }
                    named.insert(
                        name.clone(),
                        json!(dot(row, &readout.weights) + readout.bias),
                    );
                }
                if let Some(writer) = raw.as_mut() {
                    for &value in row {
                        writer.write_all(&value.to_le_bytes())?;
                    }
                }
                blocks.push(json!({
                    "block": block, "width": row.len(), "l2": dot(row, row).sqrt(),
                    "cosine_previous": self.previous[phase].as_ref()
                        .and_then(|previous| cosine(row, &previous[i])),
                    "readouts": named,
                }));
            }
            states.insert(point.into(), json!(blocks));
        }
        self.previous = turn.rows;
        Ok(json!({
            "sage_stats": 1, "mode": mode, "prompt_tokens": prompt_tokens,
            "output_tokens": turn.count,
            "prefill_ms": prefill.as_secs_f64() * 1000.0,
            "decode_ms": decode.as_secs_f64() * 1000.0,
            "probability": turn.measures[0].report(turn.count),
            "entropy": turn.measures[1].report(turn.count),
            "margin": turn.measures[2].report(turn.count),
            "states": states,
        }))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn stable_softmax_and_ties() {
        let tied = TokenStats::measure(&[1024., 1024., f32::NEG_INFINITY], 1).unwrap();
        assert_eq!(tied.probability, 0.5);
        assert_eq!(tied.entropy, 2.0_f64.ln());
        assert_eq!(tied.margin, 0.);
        let tail = TokenStats::measure(&[0., 1.], 0).unwrap();
        assert!((tail.probability - 1. / (1. + 1.0_f64.exp())).abs() < 1e-12);
        assert!((tail.entropy - 0.5822031088882179).abs() < 1e-12);
        assert_eq!(tail.margin, 1.);
        assert!(TokenStats::measure(&[1., f32::NAN], 0).is_none());
        assert!(TokenStats::measure(&[1., 0.], -1).is_none());
    }

    #[test]
    fn summary_and_previous_turn() {
        let mut report = Reporter::new(
            vec![15],
            BTreeMap::from([(
                "test".into(),
                LinearReadout {
                    block: 15,
                    weights: vec![1., 2.],
                    bias: -2.,
                },
            )]),
        )
        .unwrap();
        let mut turn = TurnStats::default();
        turn.observe_token(&[2., 1.], 0).unwrap();
        turn.observe_token(&[2., 0.], 1).unwrap();
        turn.rows[0] = Some(vec![vec![3., 4.]]);
        let mut bytes = Vec::new();
        let first = report
            .finish(
                turn,
                3,
                Duration::ZERO,
                Duration::ZERO,
                "test",
                Some(&mut bytes),
            )
            .unwrap();
        assert_eq!(first["margin"], json!({"min": 1., "last": 2., "mean": 1.5}));
        assert_eq!(first["states"]["prompt"][0]["l2"], 5.);
        assert_eq!(first["states"]["prompt"][0]["readouts"]["test"], 9.);
        assert!(first["states"]["prompt"][0]["cosine_previous"].is_null());
        assert_eq!(
            bytes,
            [3.0_f32.to_le_bytes(), 4.0_f32.to_le_bytes()].concat()
        );
        let mut turn = TurnStats::default();
        turn.rows[0] = Some(vec![vec![4., -3.]]);
        let second = report
            .finish(turn, 3, Duration::ZERO, Duration::ZERO, "test", None)
            .unwrap();
        assert_eq!(second["states"]["prompt"][0]["cosine_previous"], 0.);
        assert!(second["entropy"].is_null());
        assert!(cosine(&[0.], &[1.]).is_none());
    }
}
