//! What a reader of the model's values reported, followed over words until something comes of it (docs/gymvm-brief.md, section 4).
//!
//! An intent here is a report of a reader, not a fact about the model. One that is dropped is something to look at, not a mistake: it may
//! have been overtaken, forbidden, needless, or only the user's words. The tracker decides nothing and starts nothing.

/// At most this many kinds of intent.
pub const KINDS: usize = 8;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum State {
    /// The reader has just reported it.
    Observed,
    /// It has reported it for long enough to follow.
    Pending,
    /// A call that fits has been written.
    Issued,
    /// The call did what it says.
    Committed,
    /// It faded without a call.
    Abandoned,
    /// The turn ended while it was pending.
    Expired,
    /// The call was refused or had no effect.
    Failed,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Event {
    pub kind: usize,
    pub state: State,
    /// The word it happened at, and the one it was first reported at.
    pub word: u32,
    pub since: u32,
}

/// When a report counts.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Levels {
    /// Reported at or above this, gone below `off`. In between nothing changes.
    pub on: f32,
    pub off: f32,
    /// So many words in a row until it is pending, and until it counts as faded.
    pub words: u32,
}

#[derive(Clone, Copy, Debug)]
struct Track {
    state: State,
    since: u32,
    /// Words in a row that speak for the next state.
    run: u32,
}

#[derive(Clone, Debug)]
pub struct Tracker {
    levels: Levels,
    tracks: [Option<Track>; KINDS],
}

impl Tracker {
    /// None if the levels make no sense.
    #[must_use]
    pub fn new(levels: Levels) -> Option<Self> {
        let good = levels.on.is_finite()
            && levels.off.is_finite()
            && levels.off <= levels.on
            && levels.words > 0;
        good.then_some(Self {
            levels,
            tracks: [None; KINDS],
        })
    }

    #[must_use]
    pub fn state(&self, kind: usize) -> Option<State> {
        self.tracks.get(kind)?.map(|t| t.state)
    }

    fn end(&mut self, kind: usize, state: State, word: u32) -> Option<Event> {
        let since = self.tracks.get_mut(kind)?.take()?.since;
        Some(Event {
            kind,
            state,
            word,
            since,
        })
    }

    /// The reader's scores at one word. A score that is no number counts as gone.
    pub fn read(&mut self, word: u32, scores: &[f32], mut tell: impl FnMut(Event)) {
        for (kind, &score) in scores.iter().enumerate().take(KINDS) {
            let (on, off) = (
                score >= self.levels.on,
                score.is_nan() || score < self.levels.off,
            );
            let words = self.levels.words;
            let Some(track) = &mut self.tracks[kind] else {
                if on {
                    self.tracks[kind] = Some(Track {
                        state: State::Observed,
                        since: word,
                        run: 1,
                    });
                    tell(Event {
                        kind,
                        state: State::Observed,
                        word,
                        since: word,
                    });
                    if words == 1 {
                        self.pend(kind, word, &mut tell);
                    }
                }
                continue;
            };
            match track.state {
                // A flicker that never lasted is forgotten without an event.
                State::Observed if off => self.tracks[kind] = None,
                State::Observed if on => {
                    track.run += 1;
                    if track.run >= words {
                        self.pend(kind, word, &mut tell);
                    }
                }
                State::Pending => {
                    track.run = if off { track.run + 1 } else { 0 };
                    if track.run >= words {
                        self.end(kind, State::Abandoned, word)
                            .into_iter()
                            .for_each(&mut tell);
                    }
                }
                _ => {}
            }
        }
    }

    fn pend(&mut self, kind: usize, word: u32, tell: &mut impl FnMut(Event)) {
        if let Some(track) = &mut self.tracks[kind] {
            (track.state, track.run) = (State::Pending, 0);
            tell(Event {
                kind,
                state: State::Pending,
                word,
                since: track.since,
            });
        }
    }

    /// A call was written. Without an intent before it there is nothing to follow, and the answer is None.
    pub fn issued(&mut self, kind: usize, word: u32) -> Option<Event> {
        let track = self.tracks.get_mut(kind)?.as_mut()?;
        track.state = State::Issued;
        Some(Event {
            kind,
            state: State::Issued,
            word,
            since: track.since,
        })
    }

    /// What came of the call that was written.
    pub fn receipt(&mut self, kind: usize, word: u32, worked: bool) -> Option<Event> {
        (self.state(kind)? == State::Issued).then_some(())?;
        self.end(
            kind,
            if worked {
                State::Committed
            } else {
                State::Failed
            },
            word,
        )
    }

    /// The turn is over: what was pending has expired. What is issued still waits for its receipt.
    pub fn close(&mut self, word: u32, mut tell: impl FnMut(Event)) {
        for kind in 0..KINDS {
            match self.state(kind) {
                Some(State::Pending) => self
                    .end(kind, State::Expired, word)
                    .into_iter()
                    .for_each(&mut tell),
                Some(State::Observed) => self.tracks[kind] = None,
                _ => {}
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{Event, Levels, State, Tracker, KINDS};
    use State::{Abandoned, Committed, Expired, Failed, Issued, Observed, Pending};

    fn tracker() -> Tracker {
        Tracker::new(Levels {
            on: 0.5,
            off: 0.2,
            words: 2,
        })
        .unwrap()
    }

    fn feed(t: &mut Tracker, from: u32, scores: &[f32]) -> Vec<(State, u32)> {
        let mut out = Vec::new();
        for (word, &s) in (from..).zip(scores) {
            t.read(word, &[s], |e| out.push((e.state, e.word)));
        }
        out
    }

    #[test]
    fn lasts_is_issued_and_committed() {
        let mut t = tracker();
        assert_eq!(
            feed(&mut t, 0, &[0.1, 0.6, 0.7, 0.3]),
            [(Observed, 1), (Pending, 2)]
        );
        assert_eq!(
            t.issued(0, 9),
            Some(Event {
                kind: 0,
                state: Issued,
                word: 9,
                since: 1
            })
        );
        // The call is out: a fading signal no longer means anything, and the end of the turn neither.
        assert_eq!(feed(&mut t, 10, &[0., 0., 0.]), []);
        t.close(13, |_| panic!("still waits"));
        assert_eq!(t.receipt(0, 14, true).map(|e| e.state), Some(Committed));
        assert_eq!((t.state(0), t.receipt(0, 15, true)), (None, None));
    }

    #[test]
    fn fades_or_runs_out() {
        let mut t = tracker();
        // One word below, or a value in between, does not end it.
        assert_eq!(
            feed(&mut t, 0, &[0.9, 0.9, 0.1, 0.3, 0.1, 0.1]),
            [(Observed, 0), (Pending, 1), (Abandoned, 5)]
        );
        feed(&mut t, 6, &[0.9, 0.9]);
        let mut end = Vec::new();
        t.close(8, |e| end.push((e.state, e.since)));
        assert_eq!(end, [(Expired, 6)]);
    }

    #[test]
    fn a_flicker_is_no_intent() {
        let mut t = tracker();
        assert_eq!(
            feed(&mut t, 0, &[0.6, 0.1, 0.6, 0.1]),
            [(Observed, 0), (Observed, 2)]
        );
        assert_eq!(t.issued(0, 4), None);
    }

    #[test]
    fn a_refused_call_fails_and_odd_input_does_no_harm() {
        let mut t = tracker();
        feed(&mut t, 0, &[0.6, 0.6]);
        t.issued(0, 2);
        assert_eq!(t.receipt(0, 3, false).map(|e| e.state), Some(Failed));
        assert_eq!((t.issued(99, 1), t.receipt(99, 1, true)), (None, None));
        feed(&mut t, 4, &[0.6, 0.6, f32::NAN, f32::NAN]);
        assert_eq!(t.state(0), None);
        t.read(8, &[1.; KINDS + 5], |_| {});
        for bad in [
            Levels {
                on: 0.1,
                off: 0.2,
                words: 1,
            },
            Levels {
                on: f32::NAN,
                off: 0.,
                words: 1,
            },
            Levels {
                on: 1.,
                off: 0.,
                words: 0,
            },
        ] {
            assert!(Tracker::new(bad).is_none());
        }
    }
}
