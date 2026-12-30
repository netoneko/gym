#![forbid(unsafe_code)]
//! Socrates asks a model questions about one recorded decision: what was in it here, and what would it have done otherwise?
//!
//! `Socrates::ask` takes a typed command and gives back JSON; the prompt in `main.rs` is one user of it. A decision is replayed up to the word before the
//! chosen point. That word is still to be read, so a change made there is used by everything after it. Nothing outside this process is touched.

pub mod command;
pub mod engine;
pub mod listing;
pub mod rewind;
pub mod store;

pub use command::Command;
pub use engine::Socrates;
