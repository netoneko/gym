//! The debug port: looking into a model at one word, and going on from there with values changed.
//!
//! A [`Checkpoint`] is a text whose last word is still to be read. So a change made to that word's row is used by everything computed after it. A
//! [`Branch`] goes on from a checkpoint; how words are chosen and when it ends is up to the caller. What the words mean is not known here.

pub use crate::keep::Reuse;
use crate::{keep::Keep, Change, Config, Edit, Error, Model, Session, Snapshot, Token};
use std::{collections::HashMap, fmt, rc::Rc, time::Instant};

/// Why a part or a place cannot be used.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Refused {
    NoPart(String),
    /// The part is there, but not as one row of numbers for each word.
    Unsupported(String, String),
    Outside(String, usize),
    Sage(Error),
}

impl fmt::Display for Refused {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NoPart(tensor) => write!(f, "the model has no {tensor}"),
            Self::Unsupported(tensor, why) => write!(f, "{tensor} is not supported: {why}"),
            Self::Outside(tensor, width) => write!(f, "{tensor} has {width} values"),
            Self::Sage(e) => e.fmt(f),
        }
    }
}

impl std::error::Error for Refused {}

impl From<Error> for Refused {
    fn from(e: Error) -> Self {
        Self::Sage(e)
    }
}

type Result<T> = std::result::Result<T, Refused>;

/// Consecutive values of one part.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Place {
    pub tensor: String,
    pub start: usize,
    pub len: usize,
}

/// A change that is made to each of the words from `from` up to, not including, `until`; the word before the checkpoint is 0.
#[derive(Clone, Debug, PartialEq)]
pub struct Planned {
    pub place: Place,
    pub change: Change,
    pub from: usize,
    pub until: usize,
}

/// A change that was made: which planned one, at which word, and the values before it.
#[derive(Clone, Debug, PartialEq)]
pub struct Made {
    pub planned: usize,
    pub word: usize,
    pub before: Vec<f32>,
}

#[derive(Clone)]
pub struct Checkpoint<'m> {
    /// Never changed, so branches and the kept ones share it.
    save: Rc<Snapshot<'m>>,
    next: Token,
}

impl Checkpoint<'_> {
    /// The word that is read next.
    pub fn next(&self) -> Token {
        self.next
    }

    /// A number for the whole state with its odds: equal states have equal ones.
    pub fn digest(&self) -> u64 {
        self.save.digest()
    }
}

/// What checkpoints have cost since the port was opened.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Spent {
    pub asked: usize,
    /// Found whole, and found in part.
    pub exact: usize,
    pub partly: usize,
    pub evicted: usize,
    /// Words read.
    pub words: usize,
    /// Seconds for reading, saving and restoring.
    pub reading: f64,
    pub saving: f64,
    pub restoring: f64,
    /// Kept now, in number and bytes, and the most bytes there were.
    pub kept: usize,
    pub bytes: usize,
    pub most: usize,
    /// The size of the last state.
    pub last: usize,
}

/// Stop before a word whose reading brings a place to this.
#[derive(Clone, Debug)]
pub struct Stop {
    pub place: Place,
    pub test: Test,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Test {
    /// Any of the values is above, or below.
    Above(f32),
    Below(f32),
    /// The length of the values as one vector.
    SizeAbove(f32),
    SizeBelow(f32),
}

/// Which stop it was, and the value: the farthest one with its index, or the length.
#[derive(Clone, Debug, PartialEq)]
pub struct Hit {
    pub stop: usize,
    pub index: Option<usize>,
    pub value: f32,
}

impl Test {
    /// Where the values first meet it, and how far they go.
    fn hit(self, row: &[f32]) -> Option<(Option<usize>, f32)> {
        let size = || row.iter().map(|v| v * v).sum::<f32>().sqrt();
        let far = |sign: f32| {
            row.iter()
                .copied()
                .enumerate()
                .max_by(|a, b| (sign * a.1).total_cmp(&(sign * b.1)))
        };
        match self {
            Self::Above(t) => far(1.).filter(|v| v.1 > t).map(|(i, v)| (Some(i), v)),
            Self::Below(t) => far(-1.).filter(|v| v.1 < t).map(|(i, v)| (Some(i), v)),
            Self::SizeAbove(t) => Some((None, size())).filter(|v| v.1 > t),
            Self::SizeBelow(t) => Some((None, size())).filter(|v| v.1 < t),
        }
    }
}

pub struct Branch<'m> {
    stops: Vec<Stop>,
    /// The word a stop was already reported for, so that going on gets past it.
    passed: Option<usize>,
    at: Checkpoint<'m>,
    planned: Vec<Planned>,
    /// Words read, the first being the one before the checkpoint.
    pub read: usize,
    /// Words chosen; the last is not read yet.
    pub words: Vec<Token>,
    pub made: Vec<Made>,
    /// The odds right after the checkpoint's word.
    pub first: Vec<f32>,
}

pub struct Port<'m> {
    model: &'m Model,
    session: Session<'m>,
    parts: HashMap<String, std::result::Result<usize, String>>,
    batch: usize,
    reuse: Reuse,
    keep: Keep<Snapshot<'m>>,
    spent: Spent,
}

impl<'m> Port<'m> {
    pub fn new(model: &'m Model, config: Config) -> Result<Self> {
        let none = ["none".to_owned()];
        let ids = model.tokenize("One two three four.", true, false)?;
        let graph = Session::with_taps(model, config, &none)?.describe(&ids)?;
        Ok(Self {
            model,
            session: Session::with_taps(model, config, &none)?,
            parts: parts(&graph, ids.len()),
            batch: config.batch.min(config.micro_batch) as usize,
            reuse: Reuse::Off,
            keep: Keep::new(0, 1),
            spent: Spent::default(),
        })
    }

    /// Keeps the states of checkpoints, up to `limit` bytes, to use them again. While one is made it takes its own size on top.
    pub fn reuse(&mut self, reuse: Reuse, limit: usize) {
        self.reuse = reuse;
        self.keep = Keep::new(limit, self.batch);
    }

    pub fn spent(&self) -> Spent {
        self.spent
    }

    pub fn model(&self) -> &'m Model {
        self.model
    }

    /// The number of values the part has for each word.
    pub fn width(&self, tensor: &str) -> Result<usize> {
        match self.parts.get(tensor) {
            None => Err(Refused::NoPart(tensor.into())),
            Some(Err(why)) => Err(Refused::Unsupported(tensor.into(), why.clone())),
            Some(Ok(width)) => Ok(*width),
        }
    }

    pub fn place(&self, tensor: &str, start: usize, len: usize) -> Result<Place> {
        let width = self.width(tensor)?;
        if len == 0 || start.checked_add(len).is_none_or(|end| end > width) {
            return Err(Refused::Outside(tensor.into(), width));
        }
        Ok(Place {
            tensor: tensor.into(),
            start,
            len,
        })
    }

    /// The attention heads of a layer: the part that holds them side by side, and how many values each has.
    pub fn heads(&self, layer: u32) -> Option<(String, usize)> {
        [("attn_gated", "gate_sigmoid"), ("final_output", "beta")]
            .iter()
            .find_map(|(part, by_head)| {
                let tensor = format!("{part}-{layer}");
                let width = self.width(&tensor).ok()?;
                // The other part has one row a head, which is why it is listed as unsupported.
                let why = self
                    .parts
                    .get(&format!("{by_head}-{layer}"))?
                    .as_ref()
                    .err()?;
                let n: usize = why
                    .strip_prefix("not one row a word, but shape ")?
                    .split(',')
                    .nth(1)?
                    .parse()
                    .ok()?;
                (n > 0 && width % n == 0).then(|| (tensor, width / n))
            })
    }

    /// Reads all but the last word of a text.
    pub fn checkpoint(&mut self, text: &[Token]) -> Result<Checkpoint<'m>> {
        let (&next, known) = text.split_last().ok_or(Error::EmptyInput)?;
        self.spent.asked += 1;
        self.keep.follow(known);
        if self.reuse != Reuse::Off {
            if let Some(save) = self.keep.exact(known) {
                self.spent.exact += 1;
                return Ok(Checkpoint { save, next });
            }
        }
        let mut done = self.begin(known)?;
        if self.reuse == Reuse::Aligned {
            // The end of the last full batch, for texts that go on differently from there.
            let full = known.len() / self.batch * self.batch;
            if full > done && full < known.len() {
                self.read(&known[done..full])?;
                let save = self.save()?;
                self.put(&known[..full], &save);
                done = full;
            }
        }
        self.read(&known[done..])?;
        let save = self.save()?;
        if self.reuse != Reuse::Off {
            self.put(known, &save);
        }
        Ok(Checkpoint { save, next })
    }

    /// Goes to the longest beginning that is kept, or to nothing. How many words of the text are read then.
    fn begin(&mut self, known: &[Token]) -> Result<usize> {
        if self.reuse == Reuse::Aligned {
            if let Some((n, save)) = self.keep.beginning(known) {
                let start = Instant::now();
                match self.session.restore(&save) {
                    Ok(()) => {
                        self.spent.restoring += start.elapsed().as_secs_f64();
                        self.spent.partly += 1;
                        return Ok(n);
                    }
                    // Refused before anything was touched: read all of it.
                    Err(Error::IncompatibleSnapshot) => self.keep.forget(&save),
                    Err(e) => return Err(e.into()),
                }
            }
        }
        self.session.reset()?;
        Ok(0)
    }

    fn read(&mut self, words: &[Token]) -> Result<()> {
        let start = Instant::now();
        self.session.advance(words)?;
        self.spent.reading += start.elapsed().as_secs_f64();
        self.spent.words += words.len();
        Ok(())
    }

    fn save(&mut self) -> Result<Rc<Snapshot<'m>>> {
        let start = Instant::now();
        let save = Rc::new(self.session.snapshot()?);
        self.spent.saving += start.elapsed().as_secs_f64();
        self.spent.last = save.size_bytes();
        Ok(save)
    }

    fn put(&mut self, known: &[Token], save: &Rc<Snapshot<'m>>) {
        self.keep.put(known, save.clone(), save.size_bytes());
        self.spent.evicted = self.keep.evicted;
        self.spent.kept = self.keep.len();
        self.spent.bytes = self.keep.bytes();
        self.spent.most = self.spent.most.max(self.spent.bytes);
    }

    /// The part's values when the checkpoint's word is read, with nothing changed.
    pub fn row(&mut self, at: &Checkpoint<'m>, tensor: &str) -> Result<Vec<f32>> {
        self.width(tensor)?;
        self.session.restore(&at.save)?;
        self.session.set_taps(&[tensor.to_owned()])?;
        self.session.advance_captured(&[&[at.next]])?;
        Ok(self.session.tap(0)?.to_vec())
    }

    pub fn branch(&self, at: &Checkpoint<'m>) -> Branch<'m> {
        Branch {
            at: at.clone(),
            stops: Vec::new(),
            passed: None,
            planned: Vec::new(),
            read: 0,
            words: Vec::new(),
            made: Vec::new(),
            first: Vec::new(),
        }
    }

    /// Reads up to `limit` words. After each, `choose` gets the odds and the words so far and gives the next word, and whether to stop with it.
    /// If a change cannot be made the branch stays where it was.
    pub fn go<E: From<Refused>>(
        &mut self,
        b: &mut Branch<'m>,
        limit: usize,
        mut choose: impl FnMut(&Session<'m>, &[Token]) -> std::result::Result<(Token, bool), E>,
    ) -> std::result::Result<Option<Hit>, E> {
        let sage = |e: Error| E::from(Refused::Sage(e));
        let mut taps: Vec<String> = b
            .planned
            .iter()
            .map(|p| p.place.tensor.clone())
            .chain(b.stops.iter().map(|s| s.place.tensor.clone()))
            .collect();
        taps.sort_unstable();
        taps.dedup();
        self.session.restore(&b.at.save).map_err(sage)?;
        self.session.set_taps(&taps).map_err(sage)?;
        let (mut read, mut next) = (b.read, b.at.next);
        let (mut words, mut made) = (b.words.clone(), b.made.clone());
        let mut hit = None;
        for _ in 0..limit {
            made.extend(self.step(b, &taps, read, next).map_err(E::from)?);
            hit = if b.passed == Some(read) {
                None
            } else {
                self.hit(b, &taps).map_err(E::from)?
            };
            if hit.is_some() {
                break;
            }
            read += 1;
            if b.first.is_empty() {
                b.first = self.session.logits().map_err(sage)?.to_vec();
            }
            let (word, stop) = choose(&self.session, &words)?;
            words.push(word);
            next = word;
            if stop {
                break;
            }
        }
        if hit.is_some() {
            // Back to before that word: the same words are read again, with the same changes.
            self.session.restore(&b.at.save).map_err(sage)?;
            self.session.set_taps(&taps).map_err(sage)?;
            let old = b.words.len();
            let mut again = b.at.next;
            for (i, word) in words[old..].iter().enumerate() {
                self.step(b, &taps, b.read + i, again).map_err(E::from)?;
                again = *word;
            }
            made.retain(|m| m.word < read);
            b.passed = Some(read);
        }
        b.at = Checkpoint {
            save: Rc::new(self.session.snapshot().map_err(sage)?),
            next,
        };
        (b.read, b.words, b.made) = (read, words, made);
        Ok(hit)
    }

    /// Words from outside, such as a tool's answer, read at once and without changes. The last stays unread, as at a checkpoint.
    /// A change that was planned for more words goes on after them.
    pub fn append(&mut self, b: &mut Branch<'m>, words: &[Token]) -> Result<()> {
        let Some((&last, rest)) = words.split_last() else {
            return Ok(());
        };
        self.session.restore(&b.at.save)?;
        self.session.advance(&[&[b.at.next], rest].concat())?;
        b.at = Checkpoint {
            save: Rc::new(self.session.snapshot()?),
            next: last,
        };
        for p in b.planned.iter_mut().filter(|p| p.until > b.read) {
            (p.from, p.until) = (
                p.from.max(b.read) + words.len(),
                p.until.saturating_add(words.len()),
            );
        }
        b.read += words.len();
        b.words.extend(words);
        Ok(())
    }

    /// Reads one word with the changes that are due.
    fn step(
        &mut self,
        b: &Branch<'m>,
        taps: &[String],
        read: usize,
        next: Token,
    ) -> Result<Vec<Made>> {
        let due: Vec<(usize, Edit)> = b
            .planned
            .iter()
            .enumerate()
            .filter(|(_, p)| (p.from..p.until).contains(&read))
            .filter_map(|(i, p)| {
                let tap = taps.binary_search(&p.place.tensor).ok()?;
                Some((
                    i,
                    Edit {
                        tap,
                        start: p.place.start,
                        change: p.change.clone(),
                    },
                ))
            })
            .collect();
        if due.is_empty() && b.stops.is_empty() {
            self.session.advance(&[next])?;
        } else if due.is_empty() {
            self.session.advance_captured(&[&[next]])?;
        } else {
            let edits: Vec<Edit> = due.iter().map(|(_, e)| e.clone()).collect();
            let before = self.session.advance_edited(next, &edits)?;
            return Ok(due
                .iter()
                .zip(before)
                .map(|((planned, _), before)| Made {
                    planned: *planned,
                    word: read,
                    before,
                })
                .collect());
        }
        Ok(Vec::new())
    }

    /// The first stop that the word just read meets. Values changed for this word count as changed: a stop sees what the model goes on with.
    fn hit(&self, b: &Branch<'m>, taps: &[String]) -> Result<Option<Hit>> {
        for (stop, s) in b.stops.iter().enumerate() {
            let Ok(tap) = taps.binary_search(&s.place.tensor) else {
                continue;
            };
            let row = &self.session.tap(tap)?[s.place.start..s.place.start + s.place.len];
            if let Some((index, value)) = s.test.hit(row) {
                return Ok(Some(Hit {
                    stop,
                    index: index.map(|i| s.place.start + i),
                    value,
                }));
            }
        }
        Ok(None)
    }
}

impl<'m> Branch<'m> {
    /// Where it stands now, for looking.
    pub fn at(&self) -> &Checkpoint<'m> {
        &self.at
    }

    /// Change a place in the next `span` words that are read.
    pub fn plan(&mut self, place: Place, change: Change, span: usize) -> Result<()> {
        let (len, finite) = match &change {
            Change::Set(v) => (v.len(), v.iter().all(|v| v.is_finite())),
            Change::Scale(n, f) => (*n, f.is_finite()),
        };
        if len != place.len || !finite || span == 0 {
            return Err(Error::Edit.into());
        }
        self.planned.push(Planned {
            place,
            change,
            from: self.read,
            until: self.read.saturating_add(span),
        });
        Ok(())
    }

    /// Replaces the stops.
    pub fn stop_at(&mut self, stops: Vec<Stop>) {
        self.stops = stops;
    }

    pub fn planned(&self) -> &[Planned] {
        &self.planned
    }
}

/// The parts of a graph listing: width of a word's row, or why there is none.
fn parts(graph: &str, words: usize) -> HashMap<String, std::result::Result<usize, String>> {
    let mut out = HashMap::new();
    for line in graph.lines() {
        let f: Vec<&str> = line.split('\t').collect();
        let [name, kind, whole, shape] = f[..] else {
            continue;
        };
        let n: Vec<usize> = shape.split(',').filter_map(|n| n.parse().ok()).collect();
        let state = if out.contains_key(name) {
            Err("the graph uses this name more than once".to_owned())
        } else if kind != "f32" || whole != "1" {
            Err(format!(
                "{kind}, {} in memory",
                if whole == "1" { "whole" } else { "strided" }
            ))
        // The last layer is cut to the rows whose odds are asked for.
        } else if n.len() != 4 || n[2] != 1 || n[3] != 1 || (n[1] != words && n[1] != 1) {
            Err(format!("not one row a word, but shape {shape}"))
        } else {
            Ok(n[0])
        };
        out.insert(name.to_owned(), state);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_part_must_be_one_row_a_word() {
        let graph = "a-0\tf32\t1\t8,5,1,1\nb-0\tf32\t0\t8,5,1,1\nc-0\tf32\t1\t8,4,5,1\nd-0\tq8\t1\t8,5,1,1\ne-0\tf32\t1\t8,5,1,1\ne-0\tf32\t1\t8,5,1,1\nlast-9\tf32\t1\t8,1,1,1\n";
        let p = parts(graph, 5);
        assert_eq!((p["a-0"].clone(), p["last-9"].clone()), (Ok(8), Ok(8)));
        for name in ["b-0", "c-0", "d-0", "e-0"] {
            assert!(p[name].is_err(), "{name}");
        }
    }
}
