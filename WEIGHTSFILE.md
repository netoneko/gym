# Weightsfile v1 draft

A Weightsfile records a deterministic transformation from one local GGUF to
another. The [example](Weightsfile) reproduces the intent of
the original Python editor. It is an exploratory ablation with zero observed gain
on our eight dev cases. Keep stock as the deployment default.

The Rust CLI implements the instructions below. Its output for the pinned
example matched the historical Python editor byte for byte. The builder
loads the model in RAM and processes RANK1 elementwise. Use trusted GGUF
files. Bounds checks cover F32 spans, not packed tensor byte sizes.

## Build contract

```sh
gym plan -f Weightsfile
gym build -f Weightsfile -o gain97.gguf
```

Plan verifies inputs and lists affected tensors, shapes, element counts,
overlaps and estimated output size without writing. Build repeats validation,
applies instructions in order to a private copy and reopens it to verify
changes. Never overwrite the source or an existing output. Stage files on
the destination filesystem and publish the model atomically only after
verification and writing its manifest. Reject invalid input with nonzero
status and leave no published model on failure.

## Grammar

UTF-8, one instruction per line, LF or CRLF. Ignore blank lines and lines
whose first non-space character is #. Tokens use ASCII space or tab separators.
Keywords are uppercase. No quoting, shell expansion, globs, downloads or code.
Exactly one VERSION then one FROM then at least one edit.

```text
VERSION 1
FROM <path> sha256:<digest>
SCALE <tensor> F32 <selection> BY <number>
ADD <tensor> F32 <selection> BY <number>
RANK1 <tensor> F32 ALL LEFT <path> sha256:<digest> RIGHT <path> sha256:<digest> BY <number>
```

- Paths resolve relative to the recipe directory. Reject absolute paths,
  symlink escapes, parent traversal and non-regular files. Digests are 64
  lowercase hexadecimal digits over raw file bytes. Verify before use.
- Match exactly one case-sensitive GGUF tensor name. Reject aliases sharing
  storage, unsupported encoding, wrong dtype and missing or duplicate names.
  V1 accepts little-endian GGUF v3 and edits only contiguous F32 tensors.
  Leave all packed quantized bytes, offsets and metadata unchanged.
- ALL selects every element. Otherwise use one comma-separated selector per
  axis in gguf-py reader data.shape order, e.g. `3,8:12`. Each selector is
  a zero-based unsigned decimal index or half-open start:end. Reject empty,
  negative, omitted or out-of-bounds ranges and wrong rank. Record resolved
  shapes and axis order in the manifest. Never infer neuron semantics from shape.
- Numbers are finite signed decimal literals with optional decimal fraction
  and optional signed base-10 exponent. Round to binary32, nearest ties to
  even. SCALE multiplies and ADD adds elementwise. Later instructions see
  previous results, including on overlaps. No implicit clipping.
- RANK1 requires a matrix of shape [m,n] and two headerless little-endian
  float32 vectors of exactly m and n elements respectively. For each i,j
  compute W[i,j] + scale * (left[i] * right[j]). Round each operation
  separately in binary32, preserve subnormals and disable fused operations.
  Reject nonfinite operands or results. Process in row order.
- Reject unknown syntax. No implicit conversion of Q4 blocks to floats.
  A future quantized matrix workflow needs an explicit reference checkpoint,
  quantizer version and comparison against a no-edit requantization.

Write <output>.json with schema version, builder version and Cargo.lock digest,
recipe SHA256, ordered input hashes, resolved instructions, per-step selected
and changed counts, per-tensor before/after hashes and final GGUF SHA256.
Identical inputs and semantics must yield byte-identical GGUF. Roll back by
selecting the original FROM file. Reciprocal scaling can lose precision.

Acceptance tests should cover gain97 parity against edit.py, identity scaling,
single-index and slice bounds, overlapping ADD then SCALE, a hand-computed
2x3 outer product, malformed sidecars, wrong hash, packed targets, overflow,
interrupted writes and preservation of every unselected byte.

## How to discover an edit

Start with a reproducible error. Consider the observed script task where the
model wrote `echo hello > hello.sh` instead of writing a script containing
`echo hello`. The user-visible check is whether running the generated script
prints hello. Use a disposable fixture and inspect the file too. A correct
printf solution should pass. Our current replay grades exact strings only.

1. **Collect contrasts.** Vary filenames, messages and wording. Pair each
   script request with a plain-text file request where the shorter command
   is correct. Reserve unseen combinations and unrelated box tasks. Keep
   the original failures for discovery only.
2. **Remove easier causes.** Inspect rendered prompts, truncation, schema
   constraints and tool parsing. Try an explicit literal-content hint.
   If it fixes the failure cheaply, keep that as the baseline to beat.
3. **Score alternatives.** Feed the same prefix through the first differing
   token of two plausible answers. Record the correct token logit minus
   the competing token logit before sampling. Check actual tokenization
   including JSON escapes. For unequal continuations also record teacher-forced
   sequence log probabilities and inspect length bias. Use several valid
   answers. These scores guide search. Execution decides success.
4. **Localize cheaply.** First try reversible group perturbations, e.g.
   scale four neighboring normalization vectors by 0.99 and 1.01 in separate
   runs from stock. Rank by consistent margin change across discovery pairs
   and penalties on controls. Split promising groups into layers, then
   channel ranges, then indices. Recheck individual and combined effects.
   This searches a tiny accessible subset and can miss interactions.
5. **Localize causally if needed.** Run the same task with and without a
   helpful hint. At the aligned last prompt token replace one failing
   run's block output with the successful run's output and recompute downstream.
   Compare margin recovery to same-run and unrelated patches. Repeat across
   examples and narrow to sublayers. Reset caches and recurrent state between
   trials. A successful patch identifies a useful intervention site. It
   does not uniquely identify a parameter. This requires instrumented
   inference beyond the current chat client.
6. **Choose the intervention.** If a small gain change works, encode just
   those indices. If a consistent residual direction works, test a runtime
   control vector first. For a linear map y = W x with useful input k and
   desired output change d, a candidate update is
   ΔW = α d kᵀ / (kᵀk), for nonzero k. It changes the output at k by αd
   and affects other inputs in proportion to their projection onto k.
   Measure that spillover. Use the actual map's input and output coordinates,
   accounting for storage transposes. A residual direction from another
   layer cannot simply be substituted for d.
7. **Freeze and compare.** Save model, recipe, discovery examples, runtime
   flags and prompt hashes. Compare stock, prompt-only, edit-only and combined
   on new fixtures. Track completion, unintended actions, stopping, latency
   and regressions. Reject a tie. Add fresh holdouts after inspecting failures.

The existing server benchmark supports first-command comparisons. Margin
logging, activation replacement, automated search and semantic sandbox tests are
future discovery tooling. Keep search separate from deterministic builds.
GLM can propose reference commands subject to verification. Compute every
activation and weight direction in the target Qwen model.

Background: [activation patching and metric sensitivity](https://arxiv.org/abs/2309.16042),
[ROME and factual recall](https://arxiv.org/abs/2202.05262),
[local experiments](RESEARCH.md).
