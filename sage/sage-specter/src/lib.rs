#![forbid(unsafe_code)]
//! Specter: save, guess, judge, commit or rewind (docs/sage-jit.md). The engine and the server come with the feature `engine`.

#[cfg(feature = "engine")]
pub mod engine;
pub mod flags;
pub mod format;
pub mod turn;
