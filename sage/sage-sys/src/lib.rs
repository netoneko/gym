//! Safe owners for Sage's private llama.cpp bridge. Handles are thread-confined.

use std::{
    ffi::{c_char, CString},
    fmt,
    marker::PhantomData,
    path::Path,
    ptr::{self, NonNull},
    rc::Rc,
    sync::OnceLock,
};

#[repr(C)]
struct NativeModel {
    _opaque: [u8; 0],
}

#[repr(C)]
struct NativeSession {
    _opaque: [u8; 0],
}

unsafe extern "C" {
    fn sage_backend_init() -> i32;
    fn sage_model_load(path: *const c_char, gpu_layers: i32, mapped: bool) -> *mut NativeModel;
    fn sage_model_free(model: *mut NativeModel);
    fn sage_vocab_size(model: *const NativeModel) -> i32;
    fn sage_tokenize(
        model: *const NativeModel,
        text: *const c_char,
        len: i32,
        tokens: *mut i32,
        cap: i32,
        add: i32,
        special: i32,
    ) -> i32;
    fn sage_detokenize(
        model: *const NativeModel,
        tokens: *const i32,
        len: i32,
        text: *mut c_char,
        cap: i32,
        remove: i32,
        special: i32,
    ) -> i32;
    fn sage_is_eog(model: *const NativeModel, token: i32) -> i32;
    fn sage_session_new(
        model: *mut NativeModel,
        ctx: u32,
        batch: u32,
        ubatch: u32,
        threads: i32,
        batch_threads: i32,
        flash: i32,
        taps: *const *const c_char,
        n_taps: usize,
    ) -> *mut NativeSession;
    fn sage_session_free(session: *mut NativeSession);
    fn sage_batch_size(session: *const NativeSession) -> u32;
    fn sage_decode(
        session: *mut NativeSession,
        tokens: *const i32,
        len: i32,
        position: i32,
        logits: *mut f32,
        vocab_size: i32,
        capture: bool,
    ) -> i32;
    fn sage_tap(session: *const NativeSession, index: usize, width: *mut usize) -> *const f32;
    fn sage_set_taps(
        session: *mut NativeSession,
        taps: *const *const c_char,
        n_taps: usize,
    ) -> bool;
    fn sage_clear_edits(session: *mut NativeSession);
    fn sage_add_edit(
        session: *mut NativeSession,
        tap: usize,
        start: usize,
        values: *const f32,
        len: usize,
        factor: f32,
    ) -> bool;
    fn sage_edit_before(session: *const NativeSession, index: usize) -> *const f32;
    fn sage_describe(
        session: *mut NativeSession,
        tokens: *const i32,
        len: i32,
        position: i32,
        text: *mut c_char,
        cap: usize,
    ) -> usize;
    fn sage_reset(session: *mut NativeSession) -> bool;
    fn sage_state_size(session: *mut NativeSession) -> usize;
    fn sage_state_save(session: *mut NativeSession, bytes: *mut u8, size: usize) -> usize;
    fn sage_state_restore(session: *mut NativeSession, bytes: *const u8, size: usize) -> usize;
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Error {
    Backend,
    Path,
    Model,
    Config,
    Context,
    Token(i32),
    Tokenizer,
    EmptyInput,
    Capacity,
    Decode(i32),
    Bridge,
    InvalidSession,
    NoLogits,
    NoResidual,
    Edit,
    SnapshotSave,
    IncompatibleSnapshot,
    SnapshotRestore,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Backend => {
                f.write_str("llama.cpp backend initialization or revision check failed")
            }
            Self::Path => f.write_str("model path contains a NUL byte"),
            Self::Model => f.write_str("could not load a decoder-only model with a vocabulary"),
            Self::Config => f.write_str("invalid context, batch, or thread settings"),
            Self::Context => f.write_str("could not create llama.cpp context"),
            Self::Token(token) => write!(f, "invalid token ID {token}"),
            Self::Tokenizer => f.write_str("tokenizer failed or exceeded its size limit"),
            Self::EmptyInput => f.write_str("provide at least one token"),
            Self::Capacity => f.write_str("input exceeds the configured context capacity"),
            Self::Decode(status) => write!(f, "llama.cpp decode failed ({status})"),
            Self::Bridge => f.write_str("the C++ bridge caught an exception or a refused batch"),
            Self::InvalidSession => f.write_str("session is unusable after a native failure"),
            Self::NoResidual => f.write_str("captured tensor missing or incompatible"),
            Self::Edit => f.write_str("a change to the model's values was refused or not made"),
            Self::NoLogits => f.write_str("no logits available"),
            Self::SnapshotSave => f.write_str("could not save the complete llama.cpp state"),
            Self::IncompatibleSnapshot => f.write_str("snapshot model, context, or size mismatch"),
            Self::SnapshotRestore => f.write_str("could not restore the complete llama.cpp state"),
        }
    }
}

impl std::error::Error for Error {}

pub type Result<T> = std::result::Result<T, Error>;

fn initialize() -> Result<()> {
    // Retain the process-wide registry for the lifetime of any native handles. A failure is
    // final for the process: it means a wrong library, which a retry cannot mend.
    static READY: OnceLock<bool> = OnceLock::new();
    // SAFETY: the shim takes no pointers, catches exceptions, and runs once.
    if *READY.get_or_init(|| unsafe { sage_backend_init() == 0 }) {
        Ok(())
    } else {
        Err(Error::Backend)
    }
}

pub struct Model {
    raw: NonNull<NativeModel>,
    vocab_size: i32,
    _thread: PhantomData<Rc<()>>,
}

impl Model {
    /// Load a local GGUF using llama.cpp. Use zero GPU layers for CPU inference.
    pub fn load(path: &Path, gpu_layers: i32) -> Result<Self> {
        Self::open(path, gpu_layers, true)
    }

    /// Reads the file into memory instead of mapping it, for systems that cannot serve a mapping of this size.
    pub fn load_unmapped(path: &Path, gpu_layers: i32) -> Result<Self> {
        Self::open(path, gpu_layers, false)
    }

    fn open(path: &Path, gpu_layers: i32, mapped: bool) -> Result<Self> {
        initialize()?;
        let path = CString::new(path.as_os_str().as_encoded_bytes()).map_err(|_| Error::Path)?;
        // SAFETY: path is NUL-terminated and is only read during this call.
        let raw = NonNull::new(unsafe { sage_model_load(path.as_ptr(), gpu_layers, mapped) })
            .ok_or(Error::Model)?;
        // SAFETY: raw is the live model just returned by the shim.
        let vocab_size = unsafe { sage_vocab_size(raw.as_ptr()) };
        let model = Self {
            raw,
            vocab_size,
            _thread: PhantomData,
        };
        if vocab_size <= 0 {
            return Err(Error::Model);
        }
        Ok(model)
    }

    pub fn vocab_size(&self) -> usize {
        self.vocab_size as usize
    }

    fn check_tokens(&self, tokens: &[i32]) -> Result<()> {
        for &token in tokens {
            if !(0..self.vocab_size).contains(&token) {
                return Err(Error::Token(token));
            }
        }
        Ok(())
    }

    pub fn tokenize(&self, text: &str, add_special: bool, parse_special: bool) -> Result<Vec<i32>> {
        let len = i32::try_from(text.len()).map_err(|_| Error::Tokenizer)?;
        sized_output(|out, cap| {
            // SAFETY: model and text live throughout the call. out has cap writable elements.
            unsafe {
                sage_tokenize(
                    self.raw.as_ptr(),
                    text.as_ptr().cast(),
                    len,
                    out,
                    cap,
                    add_special.into(),
                    parse_special.into(),
                )
            }
        })
    }

    /// Byte pieces may form incomplete UTF-8.
    pub fn detokenize(
        &self,
        tokens: &[i32],
        remove_special: bool,
        render_special: bool,
    ) -> Result<Vec<u8>> {
        self.check_tokens(tokens)?;
        let len = i32::try_from(tokens.len()).map_err(|_| Error::Tokenizer)?;
        sized_output(|out: *mut u8, cap| {
            // SAFETY: model and validated IDs live throughout the call. out has cap writable bytes.
            unsafe {
                sage_detokenize(
                    self.raw.as_ptr(),
                    tokens.as_ptr(),
                    len,
                    out.cast(),
                    cap,
                    remove_special.into(),
                    render_special.into(),
                )
            }
        })
    }

    pub fn is_eog(&self, token: i32) -> Result<bool> {
        self.check_tokens(&[token])?;
        // SAFETY: self owns a live vocabulary and token was range checked.
        match unsafe { sage_is_eog(self.raw.as_ptr(), token) } {
            0 => Ok(false),
            1 => Ok(true),
            _ => Err(Error::Tokenizer),
        }
    }
}

fn sized_output<T: Default + Clone>(mut call: impl FnMut(*mut T, i32) -> i32) -> Result<Vec<T>> {
    let mut output = Vec::new();
    let required = call(output.as_mut_ptr(), 0);
    if required == 0 {
        return Ok(output);
    }
    let capacity = required
        .checked_neg()
        .filter(|&n| n > 0)
        .ok_or(Error::Tokenizer)?;
    output
        .try_reserve_exact(capacity as usize)
        .map_err(|_| Error::Tokenizer)?;
    output.resize(capacity as usize, T::default());
    let written = call(output.as_mut_ptr(), capacity);
    if !(0..=capacity).contains(&written) {
        return Err(Error::Tokenizer);
    }
    output.truncate(written as usize);
    Ok(output)
}

impl Drop for Model {
    fn drop(&mut self) {
        // SAFETY: this owner frees its model once, after all session borrows have ended.
        unsafe { sage_model_free(self.raw.as_ptr()) };
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum FlashAttention {
    Auto,
    Off,
    On,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Config {
    pub context: u32,
    pub batch: u32,
    pub micro_batch: u32,
    pub threads: i32,
    pub batch_threads: i32,
    pub flash_attention: FlashAttention,
}

impl Default for Config {
    fn default() -> Self {
        Self {
            context: 2048,
            batch: 512,
            micro_batch: 512,
            threads: 4,
            batch_threads: 4,
            flash_attention: FlashAttention::Auto,
        }
    }
}

/// What to do to values of a tap, in the row of the token being read.
#[derive(Clone, Debug, PartialEq)]
pub enum Change {
    Set(Vec<f32>),
    /// Multiply this many values.
    Scale(usize, f32),
}

/// A change to `tap` (index in the session's list) from coordinate `start` on.
#[derive(Clone, Debug, PartialEq)]
pub struct Edit {
    pub tap: usize,
    pub start: usize,
    pub change: Change,
}

/// Enough for eight parts of 64 layers.
pub const MAX_TAPS: usize = 512;

pub struct Session<'m> {
    raw: NonNull<NativeSession>,
    model: &'m Model,
    config: Config,
    batch: usize,
    position: u32,
    logits: Vec<f32>,
    poisoned: bool,
    captured: bool,
}

/// An in-process checkpoint of one model handle and one context configuration.
///
/// Native checkpoint bytes are kept private so arbitrary input cannot reach
/// llama.cpp's state reader. A checkpoint borrows its originating model.
#[derive(Clone)]
pub struct Snapshot<'m> {
    model: &'m Model,
    config: Config,
    position: u32,
    native_size: usize,
    native: Vec<u8>,
    logits: Vec<f32>,
}

impl Snapshot<'_> {
    /// Payload size, including the logits used for the next greedy decision.
    pub fn size_bytes(&self) -> usize {
        self.native.len() + self.logits.len() * size_of::<f32>()
    }

    /// A number for all of it: the memory's bytes, the logits and the position. For telling whether two states are the same.
    pub fn digest(&self) -> u64 {
        use std::hash::Hasher;
        let mut h = std::hash::DefaultHasher::new();
        h.write_u32(self.position);
        h.write(&self.native);
        for l in &self.logits {
            h.write_u32(l.to_bits());
        }
        h.finish()
    }
}

impl<'m> Session<'m> {
    pub fn new(model: &'m Model, config: Config) -> Result<Self> {
        Self::with_taps(model, config, &[])
    }

    /// Select up to eight zero-based blocks. An empty list installs no callback. Reads the residual after each
    /// block, or with `neurons` the gated values inside its feed-forward part.
    pub fn with_states(
        model: &'m Model,
        config: Config,
        blocks: &[u32],
        neurons: bool,
    ) -> Result<Self> {
        if blocks.len() > 8 {
            return Err(Error::Config);
        }
        let part = if neurons { "ffn_swiglu" } else { "l_out" };
        let taps: Vec<String> = blocks.iter().map(|b| format!("{part}-{b}")).collect();
        Self::with_taps(model, config, &taps)
    }

    /// Read any named values of the graph, such as `attn_gated-3`. An empty list installs no callback. `describe` lists
    /// the names. A name that the graph lacks shows up as an error at `tap`, not here.
    pub fn with_taps(model: &'m Model, config: Config, taps: &[String]) -> Result<Self> {
        if !(1..=i32::MAX as u32 - 256).contains(&config.context)
            || !(1..=config.context).contains(&config.batch)
            || !(1..=config.batch).contains(&config.micro_batch)
            || config.threads <= 0
            || config.batch_threads <= 0
            || taps.len() > MAX_TAPS
            || taps
                .iter()
                .enumerate()
                .any(|(i, tap)| tap.is_empty() || taps[..i].contains(tap))
        {
            return Err(Error::Config);
        }
        let flash = match config.flash_attention {
            FlashAttention::Auto => -1,
            FlashAttention::Off => 0,
            FlashAttention::On => 1,
        };
        let owned = taps
            .iter()
            .map(|tap| CString::new(tap.as_str()).map_err(|_| Error::Config))
            .collect::<Result<Vec<_>>>()?;
        let names: Vec<*const c_char> = owned.iter().map(|name| name.as_ptr()).collect();
        // SAFETY: the shim copies the names. The borrowed model outlives the native session, and settings are range checked.
        let raw = NonNull::new(unsafe {
            sage_session_new(
                model.raw.as_ptr(),
                config.context,
                config.batch,
                config.micro_batch,
                config.threads,
                config.batch_threads,
                flash,
                names.as_ptr(),
                names.len(),
            )
        })
        .ok_or(Error::Context)?;
        // SAFETY: the shim just returned a live session.
        let batch = unsafe { sage_batch_size(raw.as_ptr()) } as usize;
        let session = Self {
            raw,
            model,
            config,
            batch,
            position: 0,
            logits: vec![0.0; model.vocab_size()],
            poisoned: false,
            captured: false,
        };
        if batch == 0 {
            return Err(Error::Context);
        }
        Ok(session)
    }

    /// Append token IDs, exposing the logits after the last token.
    pub fn advance(&mut self, tokens: &[i32]) -> Result<()> {
        self.advance_batches(&[tokens])
    }

    /// Append batches with explicit boundaries and request only the final logit row.
    pub fn advance_batches(&mut self, batches: &[&[i32]]) -> Result<()> {
        self.decode(batches, false)
    }

    /// Append batches unchanged and also read the residuals at the final token.
    pub fn advance_captured(&mut self, batches: &[&[i32]]) -> Result<()> {
        self.decode(batches, true)
    }

    fn decode(&mut self, batches: &[&[i32]], capture: bool) -> Result<()> {
        self.check_live()?;
        let capacity = (self.config.context - self.position) as usize;
        let mut count = 0usize;
        for &tokens in batches {
            count = count.saturating_add(tokens.len());
            if count > capacity {
                return Err(Error::Capacity);
            }
            self.model.check_tokens(tokens)?;
        }
        if count == 0 {
            return Err(Error::EmptyInput);
        }

        self.poisoned = true;
        let end = self.position + count as u32;
        for chunk in batches.iter().flat_map(|batch| batch.chunks(self.batch)) {
            let logits = if self.position + chunk.len() as u32 == end {
                self.logits.as_mut_ptr()
            } else {
                ptr::null_mut()
            };
            // SAFETY: the session is uniquely borrowed, IDs and positions are in range, and
            // logits is null or points to a writable buffer of exactly vocab_size floats.
            let status = unsafe {
                sage_decode(
                    self.raw.as_ptr(),
                    chunk.as_ptr(),
                    chunk.len() as i32,
                    self.position as i32,
                    logits,
                    self.model.vocab_size,
                    capture && !logits.is_null(),
                )
            };
            match status {
                0 => {}
                i32::MIN => return Err(Error::Bridge), // `shim_error`
                status => return Err(Error::Decode(status)),
            }
            self.position += chunk.len() as u32;
        }
        self.poisoned = false;
        self.captured = capture;
        Ok(())
    }

    /// Append tokens and list the graph's nodes on the way, a line each: name, type, contiguous, shape. Needs a session
    /// with at least one tap, and leaves no logits, so the session is of no further use.
    pub fn describe(mut self, tokens: &[i32]) -> Result<String> {
        self.check_live()?;
        self.model.check_tokens(tokens)?;
        if tokens.is_empty() {
            return Err(Error::EmptyInput);
        }
        if tokens.len()
            > self
                .batch
                .min((self.config.context - self.position) as usize)
        {
            return Err(Error::Capacity);
        }
        let mut text = vec![0u8; 4 << 20];
        // SAFETY: the session is owned, IDs and positions are in range, text has the stated writable length.
        let size = unsafe {
            sage_describe(
                self.raw.as_ptr(),
                tokens.as_ptr(),
                tokens.len() as i32,
                self.position as i32,
                text.as_mut_ptr().cast(),
                text.len(),
            )
        };
        self.poisoned = true;
        if size == 0 || size > text.len() {
            return Err(Error::Bridge);
        }
        text.truncate(size);
        String::from_utf8(text).map_err(|_| Error::Bridge)
    }

    /// Read other values from now on. Only for a session made with at least one tap.
    pub fn set_taps(&mut self, taps: &[String]) -> Result<()> {
        self.check_live()?;
        if taps.len() > MAX_TAPS {
            return Err(Error::Config);
        }
        let owned = taps
            .iter()
            .map(|tap| CString::new(tap.as_str()).map_err(|_| Error::Config))
            .collect::<Result<Vec<_>>>()?;
        let names: Vec<*const c_char> = owned.iter().map(|name| name.as_ptr()).collect();
        self.captured = false;
        // SAFETY: the session is live and exclusively borrowed; the shim copies the names.
        if unsafe { sage_set_taps(self.raw.as_ptr(), names.as_ptr(), names.len()) } {
            Ok(())
        } else {
            Err(Error::Config)
        }
    }

    /// Read one token and change values on the way: each after it is computed and before anything reads it. Every edit is
    /// for this token only. Returns the values found before each change, or an error if any change was not made; then the
    /// session has read the token without it and should be restored. The taps show the changed values.
    pub fn advance_edited(&mut self, token: i32, edits: &[Edit]) -> Result<Vec<Vec<f32>>> {
        self.check_live()?;
        // SAFETY: the session is live and exclusively borrowed, here and below.
        unsafe { sage_clear_edits(self.raw.as_ptr()) };
        let mut lengths = Vec::new();
        for edit in edits {
            let (values, len, factor) = match &edit.change {
                Change::Set(v) if v.iter().all(|v| v.is_finite()) => (v.as_ptr(), v.len(), 0.),
                Change::Scale(len, f) if f.is_finite() => (ptr::null(), *len, *f),
                _ => return Err(Error::Edit),
            };
            // SAFETY: values is null or points to len floats, which the shim copies.
            if len > 1 << 20
                || !unsafe {
                    sage_add_edit(self.raw.as_ptr(), edit.tap, edit.start, values, len, factor)
                }
            {
                return Err(Error::Edit);
            }
            lengths.push(len);
        }
        let read = self.decode(&[&[token]], true);
        let before = lengths
            .iter()
            .enumerate()
            .map(|(i, &len)| {
                // SAFETY: the shim returns null or the len values stored with edit i, live until the edits are cleared.
                let row = unsafe { sage_edit_before(self.raw.as_ptr(), i) };
                let row = NonNull::new(row.cast_mut()).ok_or(Error::Edit)?;
                Ok(unsafe { std::slice::from_raw_parts(row.as_ptr(), len) }.to_vec())
            })
            .collect();
        unsafe { sage_clear_edits(self.raw.as_ptr()) };
        read?;
        before
    }

    /// Borrow a captured row by index in the configured block list.
    pub fn residual(&self, index: usize) -> Result<&[f32]> {
        self.tap(index)
    }

    /// Borrow the captured values of the last token, by index in the configured list.
    pub fn tap(&self, index: usize) -> Result<&[f32]> {
        self.check_live()?;
        if !self.captured {
            return Err(Error::NoResidual);
        }
        let mut width = 0;
        // SAFETY: the live session owns the row. Mutating or dropping the
        // session, which could overwrite or free it, requires an exclusive borrow.
        let row = unsafe { sage_tap(self.raw.as_ptr(), index, &mut width) };
        let row = NonNull::new(row.cast_mut()).ok_or(Error::NoResidual)?;
        Ok(unsafe { std::slice::from_raw_parts(row.as_ptr(), width) })
    }

    /// Reset attention and recurrent memory before replaying an independent prefix.
    pub fn reset(&mut self) -> Result<()> {
        self.check_live()?;
        // SAFETY: the session is live and exclusively borrowed.
        if !unsafe { sage_reset(self.raw.as_ptr()) } {
            self.poisoned = true;
            return Err(Error::Bridge);
        }
        self.position = 0;
        self.captured = false;
        Ok(())
    }

    fn check_live(&self) -> Result<()> {
        if self.poisoned {
            return Err(Error::InvalidSession);
        }
        Ok(())
    }

    pub fn logits(&self) -> Result<&[f32]> {
        self.check_live()?;
        if self.position == 0 {
            return Err(Error::NoLogits);
        }
        Ok(&self.logits)
    }

    pub fn model(&self) -> &'m Model {
        self.model
    }

    pub fn snapshot(&mut self) -> Result<Snapshot<'m>> {
        self.logits()?;
        // SAFETY: self has exclusive access to the live, synchronized native session.
        let size = unsafe { sage_state_size(self.raw.as_ptr()) };
        if size == 0 {
            return Err(Error::SnapshotSave);
        }
        let mut native = Vec::new();
        native
            .try_reserve_exact(size)
            .map_err(|_| Error::SnapshotSave)?;
        native.resize(size, 0);
        // SAFETY: native has size writable bytes and self owns the live session.
        if unsafe { sage_state_save(self.raw.as_ptr(), native.as_mut_ptr(), size) } != size {
            return Err(Error::SnapshotSave);
        }
        Ok(Snapshot {
            model: self.model,
            config: self.config,
            position: self.position,
            native_size: size,
            native,
            // The pinned native state API serializes model memory but omits logits.
            logits: self.logits.clone(),
        })
    }

    pub fn restore(&mut self, snapshot: &Snapshot<'m>) -> Result<()> {
        self.check_live()?;
        if !ptr::eq(self.model, snapshot.model)
            || self.config != snapshot.config
            || snapshot.native.len() != snapshot.native_size
            || snapshot.logits.len() != self.logits.len()
            || !(1..=self.config.context).contains(&snapshot.position)
        {
            return Err(Error::IncompatibleSnapshot);
        }

        self.poisoned = true;
        // SAFETY: the private bytes came from the full state writer for this model
        // and config. The length was checked before the native reader can mutate self.
        let read = unsafe {
            sage_state_restore(
                self.raw.as_ptr(),
                snapshot.native.as_ptr(),
                snapshot.native.len(),
            )
        };
        if read != snapshot.native.len() {
            return Err(Error::SnapshotRestore);
        }
        self.position = snapshot.position;
        self.captured = false;
        self.logits.copy_from_slice(&snapshot.logits);
        self.poisoned = false;
        Ok(())
    }
}

impl Drop for Session<'_> {
    fn drop(&mut self) {
        // SAFETY: self owns the session, and the borrowed model remains live through this drop.
        unsafe { sage_session_free(self.raw.as_ptr()) };
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn links_pinned_backend() {
        assert!(initialize().is_ok());
    }

    #[test]
    #[ignore = "requires SAGE_TEST_MODEL"]
    fn rejects_truncated_checkpoint_before_mutating_session() {
        let path = std::env::var_os("SAGE_TEST_MODEL").expect("set SAGE_TEST_MODEL");
        let model = Model::load(Path::new(&path), 0).unwrap();
        let mut session = Session::new(&model, Config::default()).unwrap();
        session
            .advance(
                &model
                    .tokenize("Check the checkpoint.", true, false)
                    .unwrap(),
            )
            .unwrap();
        let mut snapshot = session.snapshot().unwrap();
        snapshot.native.pop();
        assert_eq!(session.restore(&snapshot), Err(Error::IncompatibleSnapshot));
        assert_eq!(session.logits().unwrap(), snapshot.logits);
    }
}
