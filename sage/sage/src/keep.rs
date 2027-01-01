//! States of texts that were read before, so that they need not be read again.
//!
//! Only for one session: the same model, configuration and backend by construction. A state is found by the exact words that were read, never by a
//! name. Nothing that was changed is ever put in here.

use crate::Token;
use std::rc::{Rc, Weak};

/// What may be used again.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Reuse {
    #[default]
    Off,
    /// The same text.
    Exact,
    /// Also the beginning of a text, but only where a batch ends. So the rest is read in the same batches as if all of it were read.
    Aligned,
}

struct One<S> {
    known: Vec<Token>,
    save: Rc<S>,
    bytes: usize,
    used: u64,
}

/// When it is more than `limit` bytes, states that do not lead to the text that is being read now go first, then those that do. Of each
/// kind the one goes that saves the least reading for its bytes: the words since the next shorter one that leads to it. So short ones
/// and a spread over the whole text stay, for going back. The longest one that ends with a batch goes last of all: only from such a one
/// can a longer text go on. The newest stays as long as it fits by itself, even if states in use elsewhere leave no room for it:
/// it is the one that the next turn goes on from. So there may be up to one state more than `limit`.
pub(crate) struct Keep<S> {
    limit: usize,
    batch: usize,
    clock: u64,
    kept: Vec<One<S>>,
    /// Thrown out, but perhaps still in use somewhere: they take memory as well.
    loose: Vec<(Weak<S>, usize)>,
    pub(crate) evicted: usize,
    active: Vec<Token>,
}

impl<S> Keep<S> {
    pub(crate) fn new(limit: usize, batch: usize) -> Self {
        Self {
            limit,
            batch,
            clock: 0,
            kept: Vec::new(),
            loose: Vec::new(),
            evicted: 0,
            active: Vec::new(),
        }
    }

    /// The text that is being read now.
    pub(crate) fn follow(&mut self, text: &[Token]) {
        self.active = text.to_vec();
    }

    fn touch(&mut self, i: usize) -> Rc<S> {
        self.clock += 1;
        self.kept[i].used = self.clock;
        self.kept[i].save.clone()
    }

    pub(crate) fn exact(&mut self, known: &[Token]) -> Option<Rc<S>> {
        let i = self.kept.iter().position(|k| k.known == known)?;
        Some(self.touch(i))
    }

    /// The longest beginning, shorter than the text, that ends with a batch.
    pub(crate) fn beginning(&mut self, known: &[Token]) -> Option<(usize, Rc<S>)> {
        let (i, n) = self
            .kept
            .iter()
            .enumerate()
            .map(|(i, k)| (i, k.known.len()))
            .filter(|&(i, n)| {
                n > 0
                    && n < known.len()
                    && n.is_multiple_of(self.batch)
                    && known.starts_with(&self.kept[i].known)
            })
            .max_by_key(|&(_, n)| n)?;
        Some((n, self.touch(i)))
    }

    pub(crate) fn put(&mut self, known: &[Token], save: Rc<S>, bytes: usize) {
        if self.exact(known).is_some() {
            return;
        }
        let bytes = bytes + size_of_val(known);
        self.clock += 1;
        self.kept.push(One {
            known: known.to_vec(),
            save,
            bytes,
            used: self.clock,
        });
        while self.bytes() > self.limit {
            let fits = self.kept.last().is_some_and(|k| k.bytes <= self.limit);
            let n = self.kept.len() - usize::from(fits);
            let last = (0..n)
                .filter(|&i| {
                    let k = &self.kept[i].known;
                    k.len().is_multiple_of(self.batch) && self.active.starts_with(k)
                })
                .max_by_key(|&i| self.kept[i].known.len());
            let Some(old) = (0..n).min_by_key(|&i| {
                let k = &self.kept[i];
                let leads = self.active.starts_with(&k.known);
                (last == Some(i), leads, self.saves(i), k.used)
            }) else {
                break;
            };
            let one = self.kept.remove(old);
            self.loose.push((Rc::downgrade(&one.save), one.bytes));
            self.evicted += 1;
        }
    }

    /// Words that would have to be read again without it, for its size.
    fn saves(&self, i: usize) -> u128 {
        let one = &self.kept[i];
        let before = self
            .kept
            .iter()
            .map(|k| &k.known)
            .filter(|k| {
                k.len() < one.known.len()
                    && k.len().is_multiple_of(self.batch)
                    && one.known.starts_with(k)
            })
            .map(Vec::len)
            .max()
            .unwrap_or(0);
        (((one.known.len() - before) as u128) << 32) / one.bytes.max(1) as u128
    }

    /// Forgets one that turned out to be of no use.
    pub(crate) fn forget(&mut self, save: &Rc<S>) {
        self.kept.retain(|k| !Rc::ptr_eq(&k.save, save));
    }

    /// With those that were thrown out and are still in use.
    pub(crate) fn bytes(&mut self) -> usize {
        self.loose.retain(|(w, _)| w.strong_count() > 0);
        self.kept.iter().map(|k| k.bytes).sum::<usize>()
            + self.loose.iter().map(|l| l.1).sum::<usize>()
    }

    pub(crate) fn len(&self) -> usize {
        self.kept.len()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn keep(limit: usize, texts: &[&[Token]]) -> Keep<Vec<Token>> {
        let mut k = Keep::new(limit, 1);
        for t in texts {
            k.put(t, Rc::new(t.to_vec()), 100);
        }
        k
    }

    #[test]
    fn only_the_same_words_are_the_same_text() {
        let mut k = keep(10_000, &[&[1, 2, 3], &[1, 2]]);
        assert_eq!(*k.exact(&[1, 2, 3]).unwrap(), [1, 2, 3]);
        assert_eq!(*k.exact(&[1, 2]).unwrap(), [1, 2]);
        for other in [&[1, 2, 4][..], &[1], &[], &[1, 2, 3, 4]] {
            assert!(k.exact(other).is_none(), "{other:?}");
        }
    }

    #[test]
    fn a_beginning_ends_with_a_batch_and_is_shorter() {
        let mut k = keep(10_000, &[&[1, 2], &[1, 2, 3], &[1, 2, 3, 4], &[1, 9, 3, 4]]);
        k.batch = 2;
        let mut found = |known: &[Token]| k.beginning(known).map(|f| f.0);
        assert_eq!(found(&[1, 2, 3, 4, 5]), Some(4));
        // Itself and later ones do not count, nor one that ends inside a batch, nor one with another word in it.
        assert_eq!(found(&[1, 2, 3, 4]), Some(2));
        assert_eq!(found(&[1, 2, 7, 4, 5]), Some(2));
        assert_eq!(found(&[1, 2]), None);
        assert_eq!(found(&[8, 2, 3]), None);
        assert_eq!(found(&[]), None);
    }

    #[test]
    fn the_longest_unused_goes_first() {
        let mut k = keep(250, &[&[1], &[2]]);
        k.exact(&[1]);
        k.put(&[3], Rc::new(vec![3]), 100);
        assert_eq!((k.len(), k.evicted), (2, 1));
        assert!(k.exact(&[2]).is_none());
        assert!(k.exact(&[1]).is_some() && k.exact(&[3]).is_some());
    }

    #[test]
    fn one_in_use_counts_until_it_is_let_go() {
        let mut k = keep(120, &[&[1]]);
        let used = k.exact(&[1]).unwrap();
        // No room for both, and the first is still held: the newest is kept all the same.
        k.put(&[2], Rc::new(vec![2]), 100);
        assert_eq!((k.len(), k.bytes()), (1, 208));
        assert_eq!(*used, [1]);
        drop(used);
        assert_eq!(k.bytes(), 104);
    }

    #[test]
    fn what_leads_to_the_text_now_outlives_other_branches() {
        let mut k = keep(330, &[&[1], &[1, 2]]);
        k.follow(&[1, 2, 3, 4]);
        k.put(&[1, 9], Rc::new(vec![1, 9]), 100);
        // The other branch goes although it was used last, and then the oldest of this one.
        k.put(&[1, 2, 3], Rc::new(vec![1, 2, 3]), 100);
        assert!(k.exact(&[1, 9]).is_none());
        assert!(k.exact(&[1]).is_some() && k.exact(&[1, 2]).is_some());
        k.put(&[1, 2, 3, 4], Rc::new(vec![4]), 100);
        assert!(k.exact(&[1, 2, 3]).is_some());
        assert!(k.exact(&[1, 2, 3, 4]).is_some());
        // Back to the other branch: now that one counts.
        k.follow(&[1, 9, 9]);
        k.put(&[1, 9, 9], Rc::new(vec![9]), 100);
        assert!(k.exact(&[1, 9, 9]).is_some());
    }

    #[test]
    fn one_that_is_too_large_is_not_kept() {
        let k = keep(50, &[&[1]]);
        assert_eq!(k.len(), 0);
    }

    #[test]
    fn a_spread_of_the_text_stays() {
        // States grow with the text, as the real ones do. Each turn leaves one at a batch and one at its end.
        let text: Vec<Token> = (0..16_000).collect();
        let mut k: Keep<Vec<Token>> = Keep::new(3_000_000, 512);
        for end in (1_100..16_000).step_by(1_000) {
            k.follow(&text[..end]);
            for n in [end / 512 * 512, end] {
                k.put(&text[..n], Rc::new(vec![]), n * 32);
            }
            // The next turn goes on from here.
            let (n, _) = k.beginning(&text[..end + 600]).unwrap();
            assert_eq!(n, end / 512 * 512);
        }
        assert!(k.evicted > 0);
        // After compaction only the first words are the same; and going back to the middle is not from the start.
        assert_eq!(k.beginning(&text[..1_150]).unwrap().0, 1_024);
        assert!(k.beginning(&text[..8_000]).unwrap().0 >= 4_000);
    }

    #[test]
    fn short_steps_do_not_lose_the_last_batch() {
        // Steps shorter than a batch leave no new one. The last batch must outlive the ends of the turns after it.
        let text: Vec<Token> = (0..16_000).collect();
        let mut k: Keep<Vec<Token>> = Keep::new(1_500_000, 512);
        for end in (1_000..15_000).step_by(130) {
            k.follow(&text[..end]);
            for n in [end / 512 * 512, end] {
                k.put(&text[..n], Rc::new(vec![]), n * 32);
            }
            let (n, _) = k.beginning(&text[..end + 130]).unwrap();
            assert_eq!(n, end / 512 * 512, "after {end}");
        }
        assert!(k.evicted > 0);
    }

    #[test]
    fn a_useless_one_is_forgotten() {
        let mut k = keep(1000, &[&[1], &[2]]);
        let one = k.exact(&[1]).unwrap();
        k.forget(&one);
        assert!(k.exact(&[1]).is_none() && k.exact(&[2]).is_some());
    }
}
