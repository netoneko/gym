#![forbid(unsafe_code)]

//! Token-oriented, single-sequence inference with llama.cpp.

pub use sage_sys::{Change, Config, Edit, Error, FlashAttention, Model, Result, Snapshot};

pub mod debug;
mod keep;
pub mod reader;
pub mod stats;

pub type Token = i32;

/// One mutable sequence. The model must outlive all of its sessions.
///
/// ```compile_fail
/// fn send<T: Send>(_: T) {}
/// fn transfer(session: sage::Session<'_>) {
///     send(session);
/// }
/// ```
///
/// ```compile_fail
/// fn create(model: sage::Model) -> sage::Session<'static> {
///     sage::Session::new(&model, sage::Config::default()).unwrap()
/// }
/// ```
pub struct Session<'m>(sage_sys::Session<'m>);

impl<'m> Session<'m> {
    pub fn new(model: &'m Model, config: Config) -> Result<Self> {
        sage_sys::Session::new(model, config).map(Self)
    }

    pub fn with_residuals(model: &'m Model, config: Config, blocks: &[u32]) -> Result<Self> {
        sage_sys::Session::with_states(model, config, blocks, false).map(Self)
    }

    /// Like `with_residuals`, but reads the feed-forward neurons of the blocks.
    pub fn with_neurons(model: &'m Model, config: Config, blocks: &[u32]) -> Result<Self> {
        sage_sys::Session::with_states(model, config, blocks, true).map(Self)
    }

    /// Reads any named values of the graph; `Session::describe` lists the names.
    pub fn with_taps(model: &'m Model, config: Config, taps: &[String]) -> Result<Self> {
        sage_sys::Session::with_taps(model, config, taps).map(Self)
    }

    pub fn set_taps(&mut self, taps: &[String]) -> Result<()> {
        self.0.set_taps(taps)
    }

    /// Reads one token and changes values on the way, before anything reads them. Returns what they were.
    pub fn advance_edited(&mut self, token: Token, edits: &[Edit]) -> Result<Vec<Vec<f32>>> {
        self.0.advance_edited(token, edits)
    }

    pub fn describe(self, tokens: &[Token]) -> Result<String> {
        self.0.describe(tokens)
    }

    pub fn tap(&self, index: usize) -> Result<&[f32]> {
        self.0.tap(index)
    }

    pub fn advance_captured(&mut self, batches: &[&[Token]]) -> Result<()> {
        self.0.advance_captured(batches)
    }

    pub fn residual(&self, index: usize) -> Result<&[f32]> {
        self.0.residual(index)
    }

    pub fn reset(&mut self) -> Result<()> {
        self.0.reset()
    }

    /// Append token IDs and make the final logit row available for sampling.
    pub fn advance(&mut self, tokens: &[Token]) -> Result<()> {
        self.0.advance(tokens)
    }

    /// Preserve caller-supplied batch boundaries and request the final logit row.
    pub fn advance_batches(&mut self, batches: &[&[Token]]) -> Result<()> {
        self.0.advance_batches(batches)
    }

    pub fn logits(&self) -> Result<&[f32]> {
        self.0.logits()
    }

    pub fn snapshot(&mut self) -> Result<Snapshot<'m>> {
        self.0.snapshot()
    }

    pub fn restore(&mut self, snapshot: &Snapshot<'m>) -> Result<()> {
        self.0.restore(snapshot)
    }

    /// Break ties by choosing the lowest token ID, as llama.cpp's greedy sampler does.
    pub fn greedy(&self, ignore_eog: bool) -> Result<Token> {
        let mut maximum = f32::NEG_INFINITY;
        let mut best = None;
        for (id, &logit) in self.logits()?.iter().enumerate() {
            if logit > maximum && (!ignore_eog || !self.0.model().is_eog(id as i32)?) {
                maximum = logit;
                best = Some(id as i32);
            }
        }
        best.ok_or(Error::NoLogits)
    }
}
