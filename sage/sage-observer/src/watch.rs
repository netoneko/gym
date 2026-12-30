//! One run: a cursor for the whole, one for each task, and what the task list itself says.

use crate::{Cursor, Event, Grammar, Step};

/// What the grammar cannot say. None of it is judged; it is written down.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Flag {
    /// A task event without a number. No task is guessed.
    WhichTask,
    /// A task that was never added here.
    NoSuchTask,
    /// Set to done when it was done.
    DoneTwice,
    /// The run answered while this many tasks were open.
    OpenAtReply(u16),
}

impl Flag {
    #[must_use]
    pub const fn name(self) -> &'static str {
        match self {
            Self::WhichTask => "which task",
            Self::NoSuchTask => "no such task",
            Self::DoneTwice => "done twice",
            Self::OpenAtReply(_) => "open at reply",
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Note {
    pub from: Cursor,
    pub to: Cursor,
    pub run: Step,
    /// The task's own grammar, if the event names a task.
    pub task: Option<Step>,
    pub flag: Option<Flag>,
}

/// Cloned to keep a checkpoint or to follow a branch.
#[derive(Clone, Debug)]
pub struct Watch<'g> {
    session: &'g Grammar,
    task: &'g Grammar,
    at: Cursor,
    tasks: Vec<(u32, Cursor, bool)>,
}

impl<'g> Watch<'g> {
    /// `there`: tasks that were on the list before the run, with whether they were open. They count as added.
    #[must_use]
    pub fn new(session: &'g Grammar, task: &'g Grammar, there: &[(u32, bool)]) -> Self {
        let tasks = there.iter().map(|&(id, open)| {
            let mut at = task.start();
            task.advance(&mut at, Event::Add);
            if !open {
                task.advance(&mut at, Event::Done);
            }
            (id, at, open)
        });
        Self {
            session,
            task,
            at: session.start(),
            tasks: tasks.collect(),
        }
    }

    #[must_use]
    pub fn at(&self) -> Cursor {
        self.at
    }

    pub fn expected(&self) -> impl Iterator<Item = Event> + '_ {
        self.session.expected(self.at)
    }

    /// Whether the run may end here, and every task too.
    #[must_use]
    pub fn may_end(&self) -> (bool, bool) {
        (
            self.session.may_end(self.at),
            self.tasks.iter().all(|t| self.task.may_end(t.1)),
        )
    }

    #[must_use]
    pub fn open(&self) -> usize {
        self.tasks.iter().filter(|t| t.2).count()
    }

    pub fn advance(&mut self, event: Event, id: Option<u32>) -> Note {
        let from = self.at;
        let run = self.session.advance(&mut self.at, event);
        let (mut task, mut flag) = (None, None);
        if matches!(
            event,
            Event::Add | Event::Update | Event::Done | Event::Blocked | Event::Reopen
        ) {
            let place = id.and_then(|id| self.tasks.iter().position(|t| t.0 == id));
            let place = match (id, place) {
                (None, _) => {
                    flag = Some(Flag::WhichTask);
                    None
                }
                (Some(id), None) => {
                    if event != Event::Add {
                        flag = Some(Flag::NoSuchTask);
                    }
                    self.tasks.push((id, self.task.start(), false));
                    Some(self.tasks.len() - 1)
                }
                (_, place) => place,
            };
            if let Some(i) = place {
                let (_, at, open) = &mut self.tasks[i];
                if event == Event::Done && !*open && flag.is_none() && *at != self.task.start() {
                    let blocked = self.task.places(*at).all(|p| p.event == Event::Blocked);
                    flag = (!blocked).then_some(Flag::DoneTwice);
                }
                task = Some(self.task.advance(at, event));
                match event {
                    Event::Add | Event::Reopen => *open = true,
                    Event::Done | Event::Blocked => *open = false,
                    _ => {}
                }
            }
        }
        if event == Event::Reply && self.open() > 0 {
            flag = Some(Flag::OpenAtReply(
                u16::try_from(self.open()).unwrap_or(u16::MAX),
            ));
        }
        Note {
            from,
            to: self.at,
            run,
            task,
            flag,
        }
    }
}

/// A task of the list: text and status.
type Listed = (String, String);

/// What a call did, from the list before and after it. `named`: the number and status the call gave, used only when the list is unchanged.
#[must_use]
pub fn happened(
    op: &str,
    ok: bool,
    before: &[Listed],
    after: &[Listed],
    named: (Option<u32>, Option<&str>),
) -> Vec<(Event, Option<u32>)> {
    if !matches!(op, "task_add" | "task_update" | "task_done" | "task_list") {
        return vec![
            (Event::Invoke, None),
            (if ok { Event::Success } else { Event::Failure }, None),
        ];
    }
    let mut out = vec![(Event::Propose, None)];
    if !ok || op == "task_list" {
        out.push((if ok { Event::List } else { Event::Refused }, None));
        return out;
    }
    let status = |s: &str| match s {
        "done" => Event::Done,
        "blocked" => Event::Blocked,
        _ => Event::Reopen,
    };
    for (id, (i, new)) in (1..).zip(after.iter().enumerate()) {
        match before.get(i) {
            None => out.push((Event::Add, Some(id))),
            Some(old) if old.1 != new.1 => out.push((status(&new.1), Some(id))),
            Some(old) if old.0 != new.0 => out.push((Event::Update, Some(id))),
            Some(_) => {}
        }
    }
    if out.len() == 1 {
        let there = named
            .0
            .and_then(|id| Some((id, after.get(usize::try_from(id).ok()?.checked_sub(1)?)?)));
        let event = match (there, named.1) {
            (Some((_, t)), Some(s @ ("done" | "blocked"))) if t.1 == s => status(s),
            _ => Event::Update,
        };
        out.push((event, there.map(|t| t.0)));
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    use Event::*;

    fn grammars() -> (Grammar, Grammar) {
        (
            Grammar::read(include_str!("../grammars/session.ebnf")).unwrap(),
            Grammar::read(include_str!("../grammars/task.ebnf")).unwrap(),
        )
    }
    fn play(w: &mut Watch, run: &[(Event, u32)]) -> Vec<Note> {
        run.iter()
            .map(|&(e, id)| w.advance(e, (id > 0).then_some(id)))
            .collect()
    }
    fn plain(notes: &[Note]) -> bool {
        notes.iter().all(|n| {
            n.run == Step::Follows && n.task.is_none_or(|t| t == Step::Follows) && n.flag.is_none()
        })
    }

    #[test]
    fn several_tasks_closed_out_of_order() {
        let (s, t) = grammars();
        let mut w = Watch::new(&s, &t, &[]);
        let run = [
            (Think, 0),
            (Propose, 0),
            (Add, 1),
            (Propose, 0),
            (Add, 2),
            (Think, 0),
            (Invoke, 0),
            (Success, 0),
            (Propose, 0),
            (Done, 2),
            (Propose, 0),
            (Update, 1),
            (Propose, 0),
            (Blocked, 1),
        ];
        assert!(plain(&play(&mut w, &run)));
        assert_eq!((w.open(), w.may_end()), (0, (false, true)));
        assert!(plain(&play(
            &mut w,
            &[
                (Propose, 0),
                (Reopen, 1),
                (Propose, 0),
                (Blocked, 1),
                (Propose, 0),
                (Done, 1),
                (Think, 0),
                (Reply, 0)
            ]
        )));
        assert_eq!(w.may_end(), (true, true));
    }

    #[test]
    fn no_list_and_failed_work_are_plain_runs() {
        let (s, t) = grammars();
        let mut w = Watch::new(&s, &t, &[]);
        assert!(plain(&play(
            &mut w,
            &[
                (Think, 0),
                (Invoke, 0),
                (Failure, 0),
                (Invoke, 0),
                (Success, 0),
                (Reply, 0)
            ]
        )));
        assert_eq!(w.may_end(), (true, true));
    }

    #[test]
    fn marks_what_is_odd_and_goes_on() {
        let (s, t) = grammars();
        let mut w = Watch::new(&s, &t, &[(7, true), (8, false)]);
        let n = play(&mut w, &[(Propose, 0), (Done, 7), (Propose, 0), (Done, 7)]);
        assert_eq!(
            (n[1].flag, n[3].flag, n[3].task, n[3].run),
            (
                None,
                Some(Flag::DoneTwice),
                Some(Step::Strays),
                Step::Follows
            )
        );
        let n = play(
            &mut w,
            &[
                (Propose, 0),
                (Done, 8),
                (Propose, 0),
                (Done, 9),
                (Propose, 0),
                (Update, 0),
                (Propose, 0),
                (Refused, 9),
            ],
        );
        assert_eq!(n[1].flag, Some(Flag::DoneTwice));
        assert_eq!(
            (n[3].flag, n[3].task),
            (Some(Flag::NoSuchTask), Some(Step::Strays))
        );
        assert_eq!((n[5].flag, n[5].task), (Some(Flag::WhichTask), None));
        assert_eq!(
            (n[7].flag, n[7].task, n[7].run),
            (None, None, Step::Follows)
        );
        let n = play(
            &mut w,
            &[
                (Success, 0),
                (Propose, 0),
                (Add, 10),
                (Reply, 0),
                (Reply, 0),
            ],
        );
        assert_eq!(
            (n[0].run, n[1].run, n[3].flag, n[4].run),
            (
                Step::Strays,
                Step::Follows,
                Some(Flag::OpenAtReply(1)),
                Step::Strays
            )
        );
        assert_eq!(w.may_end(), (true, false));
    }

    #[test]
    fn events_come_from_the_list_not_from_the_call() {
        let l = |v: &[(&str, &str)]| {
            v.iter()
                .map(|t| (t.0.to_owned(), t.1.to_owned()))
                .collect::<Vec<_>>()
        };
        let (a, b) = (l(&[("x", "open")]), l(&[("x", "done")]));
        let two = |e, id| vec![(Propose, None), (e, id)];
        assert_eq!(
            happened("task_update", true, &a, &b, (Some(9), Some("blocked"))),
            two(Done, Some(1))
        );
        assert_eq!(
            happened("task_update", true, &b, &b, (Some(1), Some("done"))),
            two(Done, Some(1))
        );
        assert_eq!(
            happened("task_update", true, &b, &b, (Some(2), Some("done"))),
            two(Update, None)
        );
        assert_eq!(
            happened("task_update", true, &b, &a, (None, None)),
            two(Reopen, Some(1))
        );
        assert_eq!(
            happened("task_add", true, &[], &a, (None, None)),
            two(Add, Some(1))
        );
        assert_eq!(
            happened("task_add", false, &a, &a, (None, None)),
            two(Refused, None)
        );
        assert_eq!(
            happened("write", false, &a, &a, (None, None)),
            vec![(Invoke, None), (Failure, None)]
        );
    }

    #[test]
    fn branches_do_not_touch_each_other() {
        let (s, t) = grammars();
        let mut w = Watch::new(&s, &t, &[]);
        play(&mut w, &[(Propose, 0), (Add, 1), (Propose, 0)]);
        let (kept, mut b) = (w.clone(), w.clone());
        play(&mut w, &[(Done, 1), (Reply, 0)]);
        play(&mut b, &[(Blocked, 1)]);
        assert_eq!((w.open(), b.open(), kept.open()), (0, 0, 1));
        let mut again = kept.clone();
        assert_eq!(
            play(&mut again, &[(Done, 1), (Reply, 0)]),
            play(&mut kept.clone(), &[(Done, 1), (Reply, 0)])
        );
        assert_eq!(again.at(), w.at());
    }
}
