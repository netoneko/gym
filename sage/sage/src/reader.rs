//! A linear reader of one part of the model: a score for each of a few names, or none of them.
//!
//! It is made elsewhere (`experiments/intent/map.py --export`) and belongs to one model file. It reads; it is no direction to push along.

use serde_json::Value;

#[derive(Clone, Debug, PartialEq)]
pub struct Reader {
    /// For which file it was made.
    pub model_sha256: String,
    pub tensor: String,
    pub names: Vec<String>,
    /// Below this the answer is none of them. Not set: the reader has not been tried on other work, and must not be asked for a choice.
    pub floor: Option<f32>,
    width: usize,
    weights: Vec<f32>,
    offsets: Vec<f32>,
}

impl Reader {
    pub fn read(text: &str) -> Result<Self, String> {
        let v: Value = serde_json::from_str(text).map_err(|e| e.to_string())?;
        let word = |k: &str| {
            v[k].as_str()
                .map(str::to_owned)
                .ok_or_else(|| format!("the reader has no {k}"))
        };
        #[expect(clippy::cast_possible_truncation, reason = "written from f32")]
        let numbers = |k: &str| -> Result<Vec<f32>, String> {
            let list = v[k]
                .as_array()
                .ok_or_else(|| format!("the reader has no {k}"))?;
            let out: Vec<f32> = list
                .iter()
                .filter_map(Value::as_f64)
                .map(|n| n as f32)
                .filter(|n| n.is_finite())
                .collect();
            if out.len() == list.len() {
                Ok(out)
            } else {
                Err(format!("{k} holds something that is no number"))
            }
        };
        let names: Vec<String> = v["names"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(Value::as_str)
            .map(str::to_owned)
            .collect();
        let (weights, offsets) = (numbers("weights")?, numbers("offsets")?);
        if names.is_empty()
            || offsets.len() != names.len()
            || weights.is_empty()
            || weights.len() % names.len() != 0
        {
            return Err("the parts of the reader do not fit together".into());
        }
        #[expect(clippy::cast_possible_truncation, reason = "a bar for f32 scores")]
        let floor = v["floor"].as_f64().map(|f| f as f32);
        Ok(Self {
            model_sha256: word("model_sha256")?,
            tensor: word("tensor")?,
            width: weights.len() / names.len(),
            names,
            floor,
            weights,
            offsets,
        })
    }

    pub fn width(&self) -> usize {
        self.width
    }

    /// One score for each name. None if the row is not of this width.
    pub fn scores(&self, row: &[f32]) -> Option<Vec<f32>> {
        (row.len() == self.width).then(|| {
            let lines = self.weights.chunks_exact(self.width).zip(&self.offsets);
            lines
                .map(|(w, b)| w.iter().zip(row).map(|(w, x)| w * x).sum::<f32>() + b)
                .collect()
        })
    }

    /// The best name, or none if it is below the floor or no floor is set.
    pub fn choice(&self, scores: &[f32]) -> Option<usize> {
        let (best, score) = scores
            .iter()
            .copied()
            .enumerate()
            .max_by(|a, b| a.1.total_cmp(&b.1))?;
        (score >= self.floor?).then_some(best)
    }
}

#[cfg(test)]
mod tests {
    use super::Reader;

    fn text(floor: &str, weights: &str) -> String {
        format!(
            r#"{{"model_sha256":"ab","tensor":"l_out-14","names":["add","list"],"floor":{floor},"weights":{weights},"offsets":[0,0.5]}}"#
        )
    }

    #[test]
    fn scores_and_abstains() {
        let r = Reader::read(&text("1", "[1,0,0,0,2,0]")).unwrap();
        assert_eq!(
            (r.width(), r.scores(&[3., 1., 9.])),
            (3, Some(vec![3., 2.5]))
        );
        assert_eq!(
            (r.choice(&[3., 2.5]), r.choice(&[0.9, 0.2]), r.scores(&[1.])),
            (Some(0), None, None)
        );
        // Without a floor it never chooses.
        assert_eq!(
            Reader::read(&text("null", "[1,0]"))
                .unwrap()
                .choice(&[9., 1.]),
            None
        );
    }

    #[test]
    fn refuses_what_does_not_fit() {
        for bad in [
            text("1", "[1,2,3]"),
            text("1", "[]"),
            text("1", r#"[1,"x"]"#),
            "{}".into(),
            "no".into(),
        ] {
            assert!(Reader::read(&bad).is_err(), "{bad}");
        }
    }
}
