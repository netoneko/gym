#![forbid(unsafe_code)]
//! Commit or rewind: looks at the model's next step before anything runs (docs/sage-jit.md).
//!
//! The machine sees steps and what really came of them. It never sees whether the work is right, and it
//! prescribes nothing: it holds a step back, says why, and after `Limits` lets it through as it is.

pub mod intent;

use std::collections::VecDeque;

/// How often the machine may interfere. All bounded, so it can delay a reply but never swallow one.
#[derive(Clone, Copy, Debug)]
pub struct Limits {
    /// Holds in a row before a step goes through anyway.
    pub in_a_row: u8,
    /// Holds in one request, over all reasons.
    pub in_all: u16,
}

impl Default for Limits {
    fn default() -> Self {
        Self {
            in_a_row: 3,
            in_all: 12,
        }
    }
}

/// Which rules are on. Each can be measured alone.
#[expect(
    clippy::struct_excessive_bools,
    reason = "independent switches, one for each rule"
)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Rules {
    pub list_first: bool,
    pub repeat: bool,
    pub evidence: bool,
    pub open_tasks: bool,
    pub review: bool,
}

impl Rules {
    pub const ALL: Self = Self {
        list_first: true,
        repeat: true,
        evidence: true,
        open_tasks: true,
        review: true,
    };
    pub const NONE: Self = Self {
        list_first: false,
        repeat: false,
        evidence: false,
        open_tasks: false,
        review: false,
    };
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Status {
    Open,
    Done,
    Blocked,
}

/// What the model wants to do next. `key` names a command: the same text gives the same key.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Step {
    Call { key: u64 },
    AddTask,
    Update { task: usize, status: Status },
    Stop,
}

/// Why a step was held back.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reason {
    /// The request has several parts and no task was written down.
    ListFirst,
    /// The same command, and nothing has changed since it last ran.
    Repeat,
    /// Marked done although nothing ran since the task was opened.
    NoEvidence,
    UnknownTask,
    /// Wants to stop with this many tasks open.
    OpenTasks(usize),
    /// Wants to stop after work that was not gone over once.
    Review,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Verdict {
    Commit,
    Rewind(Reason),
}

/// What a committed call really did.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Outcome {
    pub ok: bool,
    /// Files differ from before the call.
    pub changed: bool,
}

/// A task and the number of calls that had run when it last changed.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Task {
    pub status: Status,
    pub at: u32,
}

pub const MAX_TASKS: usize = 64;
const REMEMBERED: usize = 64;

#[derive(Clone, Debug)]
pub struct Machine {
    rules: Rules,
    limits: Limits,
    several_parts: bool,
    tasks: Vec<Task>,
    /// Commands with the version of the files they last saw.
    seen: VecDeque<(u64, u32)>,
    files: u32,
    calls: u32,
    running: Option<u64>,
    row: u8,
    all: u16,
    asked_list: bool,
    reviewed: bool,
}

impl Machine {
    /// `several_parts`: the client has a task list and the request is worth one.
    #[must_use]
    pub fn new(rules: Rules, limits: Limits, several_parts: bool) -> Self {
        Self {
            rules,
            limits,
            several_parts,
            tasks: Vec::new(),
            seen: VecDeque::new(),
            files: 0,
            calls: 0,
            running: None,
            row: 0,
            all: 0,
            asked_list: false,
            reviewed: false,
        }
    }

    #[must_use]
    pub fn tasks(&self) -> &[Task] {
        &self.tasks
    }

    #[must_use]
    pub fn holds(&self) -> u16 {
        self.all
    }

    /// What `judge` would say to this step, without recording anything. Tells whether a save is worth making.
    #[must_use]
    pub fn peek(&self, step: Step) -> Option<Reason> {
        let may = self.row < self.limits.in_a_row && self.all < self.limits.in_all;
        may.then(|| self.objection(step)).flatten()
    }

    /// The work so far was already gone over, as the conversation shows.
    pub fn already_reviewed(&mut self) {
        self.reviewed = true;
    }

    /// Look at a step. `Commit` also records it; after a committed `Call` comes `observe`.
    pub fn judge(&mut self, step: Step) -> Verdict {
        if let Some(reason) = self.peek(step) {
            self.row += 1;
            self.all += 1;
            match reason {
                Reason::ListFirst => self.asked_list = true,
                Reason::Review => self.reviewed = true,
                _ => {}
            }
            return Verdict::Rewind(reason);
        }
        self.row = 0;
        self.commit(step);
        Verdict::Commit
    }

    fn objection(&self, step: Step) -> Option<Reason> {
        let r = self.rules;
        match step {
            Step::Call { .. }
                if r.list_first
                    && self.several_parts
                    && self.tasks.is_empty()
                    && !self.asked_list =>
            {
                Some(Reason::ListFirst)
            }
            Step::Call { key } if r.repeat && self.seen.contains(&(key, self.files)) => {
                Some(Reason::Repeat)
            }
            Step::Update { task, status } => match self.tasks.get(task) {
                None => Some(Reason::UnknownTask),
                Some(t)
                    if r.evidence
                        && status == Status::Done
                        && t.status != Status::Done
                        && t.at == self.calls =>
                {
                    Some(Reason::NoEvidence)
                }
                Some(_) => None,
            },
            Step::Stop => {
                let open = self
                    .tasks
                    .iter()
                    .filter(|t| t.status == Status::Open)
                    .count();
                if r.open_tasks && open > 0 {
                    Some(Reason::OpenTasks(open))
                } else if r.review && self.calls > 0 && !self.reviewed {
                    Some(Reason::Review)
                } else {
                    None
                }
            }
            Step::Call { .. } | Step::AddTask => None,
        }
    }

    fn commit(&mut self, step: Step) {
        match step {
            Step::Call { key } => self.running = Some(key),
            Step::AddTask if self.tasks.len() < MAX_TASKS => {
                self.tasks.push(Task {
                    status: Status::Open,
                    at: self.calls,
                });
            }
            Step::Update { task, status } => {
                let at = self.calls;
                if let Some(t) = self.tasks.get_mut(task) {
                    // A claim that only got through by the limit stays open: it is not evidence.
                    if status == Status::Done
                        && t.status != Status::Done
                        && t.at == at
                        && self.rules.evidence
                    {
                        return;
                    }
                    *t = Task { status, at };
                }
            }
            Step::AddTask | Step::Stop => {}
        }
    }

    /// What came of the committed call. Without one it is ignored.
    pub fn observe(&mut self, outcome: Outcome) {
        let Some(key) = self.running.take() else {
            return;
        };
        self.calls += 1;
        // The version it started from: a command that changed something may run again.
        let saw = self.files;
        if outcome.changed {
            self.files += 1;
            self.reviewed = false;
        }
        self.seen.retain(|(k, _)| *k != key);
        if self.seen.len() == REMEMBERED {
            self.seen.pop_front();
        }
        self.seen.push_back((key, saw));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const LOOK: Outcome = Outcome {
        ok: true,
        changed: false,
    };
    const WRITE: Outcome = Outcome {
        ok: true,
        changed: true,
    };

    fn machine(several: bool) -> Machine {
        Machine::new(Rules::ALL, Limits::default(), several)
    }

    fn run(m: &mut Machine, key: u64, outcome: Outcome) {
        assert_eq!(m.judge(Step::Call { key }), Verdict::Commit);
        m.observe(outcome);
    }

    #[test]
    fn a_direct_answer_is_not_disturbed() {
        assert_eq!(machine(false).judge(Step::Stop), Verdict::Commit);
    }

    #[test]
    fn asks_for_a_list_once() {
        let mut m = machine(true);
        assert_eq!(
            m.judge(Step::Call { key: 1 }),
            Verdict::Rewind(Reason::ListFirst)
        );
        run(&mut m, 1, LOOK);
    }

    #[test]
    fn a_repeat_is_held_until_files_change() {
        let mut m = machine(false);
        run(&mut m, 1, LOOK);
        assert_eq!(
            m.judge(Step::Call { key: 1 }),
            Verdict::Rewind(Reason::Repeat)
        );
        run(&mut m, 2, WRITE);
        run(&mut m, 1, LOOK);
    }

    #[test]
    fn a_command_that_changes_files_may_be_repeated() {
        // One item of a queue at a time: each run changes the files, and the next one is real work.
        let mut m = machine(false);
        for _ in 0..5 {
            assert_eq!(m.judge(Step::Call { key: 7 }), Verdict::Commit);
            m.observe(WRITE);
        }
    }

    #[test]
    fn done_needs_something_to_have_run() {
        let mut m = machine(true);
        m.judge(Step::AddTask);
        let done = Step::Update {
            task: 0,
            status: Status::Done,
        };
        assert_eq!(m.judge(done), Verdict::Rewind(Reason::NoEvidence));
        run(&mut m, 1, WRITE);
        assert_eq!(m.judge(done), Verdict::Commit);
        assert_eq!(
            m.judge(Step::Update {
                task: 4,
                status: Status::Done
            }),
            Verdict::Rewind(Reason::UnknownTask)
        );
    }

    #[test]
    fn stops_are_gone_over_once_after_every_change() {
        let mut m = machine(false);
        run(&mut m, 1, WRITE);
        assert_eq!(m.judge(Step::Stop), Verdict::Rewind(Reason::Review));
        assert_eq!(m.judge(Step::Stop), Verdict::Commit);
        run(&mut m, 2, WRITE);
        assert_eq!(m.judge(Step::Stop), Verdict::Rewind(Reason::Review));
    }

    /// Level 1: garbage. Whatever the model does, the machine lets something through within its limits,
    /// remembers a bounded amount, and never keeps a task as done that nothing ran for.
    #[test]
    fn survives_garbage() {
        let mut x = 0x9e37_79b9_7f4a_7c15_u64;
        let mut next = move |n: u64| {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            x % n
        };
        for round in 0..20_000_u64 {
            let limits = Limits {
                in_a_row: u8::try_from(next(5)).unwrap(),
                in_all: u16::try_from(next(20)).unwrap(),
            };
            let mut m = Machine::new(Rules::ALL, limits, round % 2 == 0);
            let (mut row, mut ran) = (0, 0_u32);
            for _ in 0..next(300) {
                let step = match next(10) {
                    0..=4 => Step::Call { key: next(6) },
                    5 => Step::AddTask,
                    6..=8 => Step::Update {
                        task: usize::try_from(next(80)).unwrap(),
                        status: [Status::Open, Status::Done, Status::Blocked]
                            [usize::try_from(next(3)).unwrap()],
                    },
                    _ => Step::Stop,
                };
                let before = m.tasks().to_vec();
                if m.judge(step) == Verdict::Commit {
                    row = 0;
                    if let (
                        Step::Update {
                            task,
                            status: Status::Done,
                        },
                        true,
                    ) = (step, before.len() == m.tasks().len())
                    {
                        if let (Some(old), Some(new)) = (before.get(task), m.tasks().get(task)) {
                            assert!(
                                old.status == Status::Done
                                    || new.status != Status::Done
                                    || old.at < ran
                            );
                        }
                    }
                    if matches!(step, Step::Call { .. }) && next(8) > 0 {
                        m.observe(Outcome {
                            ok: next(2) == 0,
                            changed: next(3) == 0,
                        });
                        ran += 1;
                    }
                } else {
                    row += 1;
                    assert_eq!(before, m.tasks());
                }
                assert!(row <= limits.in_a_row && m.holds() <= limits.in_all);
                assert!(m.tasks.len() <= MAX_TASKS && m.seen.len() <= REMEMBERED);
            }
        }
    }
}
