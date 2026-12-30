#![forbid(unsafe_code)]
//! What a run did, read as a sentence of a small grammar. Watches only: nothing is held back, changed or added.
//!
//! A grammar says what may follow what. Whether a task exists, or was already done, is kept apart from it, in `Watch`.
//! A place in the grammar is a label for something that happened. It says nothing about what the model intended.

mod grammar;
mod watch;

pub use grammar::{Cursor, Error, Grammar, Place, Step};
pub use watch::{happened, Flag, Note, Watch};

/// A run as it goes, and one task. Research grammars: leaving them is noted, it is not a mistake of the run.
pub const SESSION: &str = include_str!("../grammars/session.ebnf");
pub const TASK: &str = include_str!("../grammars/task.ebnf");

macro_rules! events {
    ($($(#[$doc:meta])* $name:ident = $text:literal,)*) => {
        /// What can happen. All but `Think` and `Reply` are told by the tools or the task list, never by what the model wrote.
        #[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
        #[repr(u8)]
        pub enum Event { $($(#[$doc])* $name,)* }
        impl Event {
            pub const ALL: &'static [Self] = &[$(Self::$name,)*];
            #[must_use]
            pub const fn name(self) -> &'static str { match self { $(Self::$name => $text,)* } }
        }
    };
}
events! {
    /// A thought was written. What it says is not looked at.
    Think = "think",
    /// A work tool was called (bash, write).
    Invoke = "invoke",
    /// It ran and said it worked. Not: the result is right.
    Success = "success",
    Failure = "failure",
    /// A task tool was called. What came of it is the next event.
    Propose = "propose",
    /// The list has a new task.
    Add = "add",
    /// A task has another text, or was set to what it was.
    Update = "update",
    Done = "done",
    Blocked = "blocked",
    /// A closed task is open again.
    Reopen = "reopen",
    /// The list was only shown.
    List = "list",
    /// The task tool refused; the list is as before.
    Refused = "refused",
    /// The run ended with an answer.
    Reply = "reply",
}

impl Event {
    #[must_use]
    pub fn read(name: &str) -> Option<Self> {
        Self::ALL.iter().copied().find(|e| e.name() == name)
    }
}
