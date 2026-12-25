# Gym: Native Inference Runtime Research

## Motivation

Gym started as an experimental environment for studying small language models, manipulating model weights, inspecting activations, and evaluating model performance through executable tasks.

The proposed next step is to expand Gym into an inference runtime research project, with the eventual goal of building a capable, entirely local system assistant integrated into Akuma, Herd, Script, and other userspace components.

Rather than attempting to reproduce the general intelligence of a frontier model, the objective is to achieve a comparable user experience within a constrained and well-understood operating environment.

Akuma provides an unusual opportunity for this research because the entire stack is under our control, from physical memory management and virtualization to inference execution and agent orchestration.

## 1. Model and inference engine selection

Liquid AI’s LFM3-1.7B is a promising candidate for the primary assistant model.

Its architecture consists of:

- 13 gated short convolution layers.
- 5 sliding-window attention layers with a 256-token window.
- 6 global attention layers.
- A maximum context of 256K tokens.
- Approximately 1 GB of quantized model weights.

Only the global attention layers require state that grows continuously with context. At 16-bit cache precision, this amounts to approximately 12 KiB per token, excluding fixed state and runtime overhead.

| Context | Growing FP16 KV cache |
|---|---:|
| 16K | 192 MiB |
| 32K | 384 MiB |
| 64K | 768 MiB |
| 128K | 1,536 MiB |
| 256K | 3,072 MiB |

This makes maintaining multiple inference sessions practical on a 16 GB machine.

Cera is a promising alternative to llama.cpp because it is implemented in Rust and provides native quantized kernels, SIMD optimizations, session management, prefix caching, and model instrumentation capabilities.

Initially, llama.cpp should remain the reference implementation. Cera should be evaluated against it using identical models, weight formats, prompts, hardware, and inference parameters.

Cera’s suitability for LFM3 on the Yoga remains to be established experimentally.

## 2. Adaptive context management

Instead of treating every inference request as a long-context operation, Gym could maintain multiple execution policies:

- A lightweight 16K-context session for ordinary requests.
- A 64K or 128K-context session for complex investigations.
- Additional short-lived sessions for delegated tasks.

These sessions should ideally share immutable model weights while maintaining independent inference state.

When a request exceeds the capacity of its current context, the runtime should be able to promote the session without repeating prefill.

This requires preserving:

- Global attention KV caches.
- Sliding-window attention state.
- Convolution state.
- Token history and position information.
- Sampler and generation state where applicable.
- Model configuration and identity.

Context promotion is only directly applicable between compatible instances of the same model. Moving between different models generally requires constructing new inference state.

It should also be established whether smaller configured context capacities actually improve performance when occupied context lengths are identical. Smaller capacity alone does not necessarily imply faster inference.

## 3. Model delegation and decision routing

The primary assistant should be able to delegate simple operations to smaller models or shorter-context sessions.

Potential applications include:

- Command classification.
- Tool selection.
- Structured argument extraction.
- Log analysis.
- Determining whether a request requires additional context.
- Identifying tasks that require escalation.
- Evaluating command results.

Liquid AI’s d1 decision models are particularly interesting because they can answer structured questions without conventional autoregressive text generation.

Gym’s existing command execution and grading infrastructure provides a foundation for evaluating these routing strategies.

Model-based decisions must remain separate from actual security and permission enforcement.

The primary metric should be successful task completion at the lowest practical latency and resource cost, rather than model throughput alone.

## 4. Prefill and decode as separate workloads

Prefill and decode have substantially different computational characteristics.

During prefill, input tokens are known in advance. The model can process many tokens together, allowing matrix-matrix operations and considerable reuse of model weights.

During autoregressive decoding, individual tokens are produced sequentially. Single-stream decoding is more heavily dependent on matrix-vector operations and memory bandwidth.

Gym’s existing Qwen3.5 measurements on the Yoga demonstrate this distinction.

| CPU threads | Prefill tokens/s | Decode tokens/s |
|---|---:|---:|
| 1 | 130.38 | 40.80 |
| 4 | 280.66 | 46.90 |
| 8 | 469.88 | 48.67 |
| 12 | 491.20 | 49.68 |

These measurements suggest substantially better thread scaling during prefill than during decode. The precise bottlenecks should be established through hardware performance counters.

Potential experiments include:

- Independent thread-pool configurations for prefill and decode.
- CPU affinity and topology-aware execution.
- Persistent inference workers.
- Dynamic worker-pool resizing.
- Separate prefill and decode execution environments.
- Energy-aware inference policies.

The most efficient configuration for generating tokens may be different from the configuration that processes prompts most efficiently.

## 5. Transferable memory regions

A major research direction is the ability to transfer inference state between processes without copying its contents.

Akuma already provides several relevant mechanisms:

- Physical page allocation.
- Per-address-space frame ledgers.
- Global physical-frame reference counting.
- Memory-mapped regions.
- Writable shared mappings.
- Copy-on-write fork.
- TLB invalidation and shootdown infrastructure.

However, Akuma does not currently appear to provide explicit ownership transfer of arbitrary memory regions between independent processes.

The proposed extension is a kernel-tracked transferable memory object.

Conceptually, it would support:

- Creation of a dedicated memory region.
- Sharing a region with another process.
- Granting ownership of a region to another process.
- Creating a copy-on-write snapshot of a region.

These operations should not require physically contiguous memory. A virtual region backed by independently allocated physical frames is sufficient.

### Memory provenance

Memory provenance is important.

An arbitrary userspace pointer cannot safely be assumed to identify an independent allocation. An allocator may place multiple unrelated objects inside the same physical page.

Page alignment alone is insufficient to establish ownership or allocation boundaries.

Transferable regions should therefore be identifiable from their creation, with kernel-maintained metadata describing:

- Object identity.
- Extent and backing frames.
- Mapping ownership.
- Access rights.
- Outstanding aliases.
- Pinning and device-access constraints.

Exclusive transfers must account for existing references and revoke the previous owner’s access before the receiver gains exclusive mutable access.

### Rust abstraction

Userspace should expose these mechanisms through safe Rust abstractions, with the unsafe mapping operations contained within a small implementation layer.

For example:

```rust
let mut region = OwnedRegion::<f32>::allocate(size)?;
run_prefill(&mut region);
peer.grant(region)?;
```

The receiving process could reconstruct a validated typed memory region and continue processing.

Transferred data structures must use relocatable layouts. Arbitrary Rust objects containing process-local pointers cannot be reconstructed safely in another address space.

The proposed abstraction is general-purpose and could also be used for framebuffer buffers, media processing, networking, and other IPC workloads.

### Existing precedents

Relevant existing implementations include:

- Linux memfd_create, mmap, and SCM_RIGHTS.
- Linux vmsplice with SPLICE_F_GIFT.
- L4 memory mapping and grant operations.
- Fuchsia virtual memory objects and handle transfer.

A portable implementation based on memory-backed file descriptors should be considered first.

Native Akuma extensions become particularly interesting when enforceable ownership transfer, stronger provenance, and efficient mapping manipulation are required.

The objective is not to introduce custom syscalls unnecessarily, but neither should Linux compatibility prevent Akuma from developing useful native capabilities.

## 6. Memory management and page-table optimization

Inference provides an opportunity to optimize memory management around large, long-lived and relatively predictable allocations.

The principal allocations include:

- Model weights.
- KV cache arenas.
- Convolution state.
- Intermediate tensors.
- Worker scratch buffers.

Large allocations are promising candidates for huge-page backing.

Potential benefits include:

- Reduced TLB pressure.
- Reduced hardware page-walk overhead.
- Smaller page tables.
- Less mapping-management overhead.
- Reduced nested translation overhead under virtualization.

Akuma could also optimize software page-table operations used for region transfer:

- Batched page-table traversal.
- Reuse of intermediate page-table lookups.
- Transfer of eligible complete page-table subtrees.
- Batched TLB invalidation.
- Region-level bookkeeping where individual frame bookkeeping is unnecessary.

The actual performance benefit should be measured against ordinary 4 KiB mappings. Inference may remain constrained by memory bandwidth even after page-translation overhead is reduced.

Huge pages also introduce potential fragmentation, allocation, pinning, and copy-on-write trade-offs.

## 7. System-level evaluation

Gym should retain its existing execution-based evaluation infrastructure and expand its performance instrumentation.

The initial experiment matrix should compare:

- llama.cpp on Linux.
- llama.cpp on Akuma.
- Cera on Linux.
- Cera on Akuma.

Previous llama.cpp performance parity between Linux and Akuma should be reproduced before introducing a new inference engine.

Measurements should include:

- Model loading time.
- Time to first token.
- Prefill throughput.
- Decode throughput.
- Peak memory usage.
- Memory bandwidth.
- CPU utilization.
- TLB misses and page walks.
- Energy consumption.
- Context promotion latency.
- Inference-state transfer latency.
- Successfully completed tasks.
- Successfully completed tasks per joule.

Context lengths should be evaluated at 512, 4K, 16K, 64K, and 128K tokens, distinguishing allocated capacity from occupied context.

Correctness should be verified alongside performance. State transfer and promotion must be compared against uninterrupted inference using equivalent inputs and model configurations.

The Yoga provides the primary experimental platform, although older hardware may be useful for studying differences in memory bandwidth, SIMD capabilities and CPU topology.

## 8. Minimal inference kernel

A longer-term direction combines Gym with Akuma’s anykernel and microkernel research.

Rather than running inference inside a complete general-purpose operating system, it may be possible to extract a minimal kernel substrate specifically for inference workloads.

The resulting environment would retain a conventional privilege boundary:

- Ring 0 provides privileged hardware access and resource management.
- Ring 3 contains the inference engine, allocators, runtime services, and reusable Akuma anykernel components.

The objective is not to eliminate the kernel boundary, but to minimize the amount of computation requiring interaction with it.

A minimal inference environment could provide:

- Fixed or preallocated memory arenas.
- Persistent userspace workers.
- Minimal thread and CPU scheduling.
- Memory ownership transfer.
- Interrupt handling.
- Basic networking.
- Virtualization support where required.

Once initialized, much of an inference workload could execute entirely in userspace, with occasional kernel interactions for communication, synchronization, and resource management.

This gives the anykernel extraction project a concrete workload and measurable requirements instead of hypothetical abstractions.

The same inference runtime could eventually be executed on:

- Linux.
- Full Akuma.
- A minimal Akuma inference kernel.
- Alternative microkernels using reusable Akuma components.

## 9. Virtualized inference appliance

The minimal inference environment could eventually run as a dedicated KVM or native SVM guest.

Its resources need not be permanently assigned. The host could dynamically allocate CPU execution time according to the inference workload and desktop activity.

For example:

- During prefill, allow inference to use available CPU cores aggressively.
- During decoding, reduce parallelism to the point of memory-bandwidth saturation.
- During interactive desktop activity, prioritize latency-sensitive workloads.
- When inference is idle, park unnecessary vCPUs.

Initially, this could use explicit notifications about inference phases rather than sophisticated automatic scheduling.

Shared host-backed memory could also allow model weights and inference buffers to be shared between execution environments, subject to correct ownership and isolation semantics.

Virtualization is not assumed to be free. Nested page walks, VM exits, interrupt delivery, cache disruption and device synchronization must be measured.

## 10. Broader architectural implications

If the inference appliance proves useful, the same architecture could potentially be extended to other parts of Akuma.

The desktop could become a collection of specialized, cooperating virtual machines:

- A network VM containing a minimal kernel and Wi-Fi daemon running from ramdisk.
- An inference VM containing Gym and model weights.
- A media VM responsible for decoding and playback.
- A desktop VM responsible for composition and interaction.
- Disposable VMs responsible for agent execution.

Communication would primarily use shared memory regions and event notifications.

The host kernel would focus on CPU allocation, memory ownership, device assignment, interrupt routing and isolation.

Akuma’s existing framebuffer-based desktop is particularly suitable for experimenting with shared-memory composition, without requiring the construction of a conventional modern desktop stack.

Physical device sharing, DMA isolation, IOMMU management and GPU submission remain substantially more complicated and should not be part of the initial inference work.

## 11. Suggested implementation order

### Phase 1 — Native inference

- Integrate Cera into Gym.
- Establish correct LFM3 inference.
- Reproduce Linux–Akuma llama.cpp performance parity.
- Benchmark Cera against llama.cpp.
- Extend the existing command evaluation suite to LFM3.

### Phase 2 — Inference sessions

- Separate immutable model weights from mutable session state.
- Support multiple independently configured sessions.
- Investigate context promotion and state serialization.
- Evaluate lightweight decision routing and delegated execution.

### Phase 3 — Memory primitives

- Prototype memory-backed inference arenas.
- Establish allocation provenance.
- Experiment with zero-copy sharing and ownership transfer.
- Implement safe Rust abstractions.
- Evaluate huge-page backing and batched mapping operations.

### Phase 4 — Specialized inference execution

- Optimize prefill and decode independently.
- Study energy consumption and hardware utilization.
- Identify the minimum operating-system services required by Gym.
- Extract the relevant anykernel components.

### Phase 5 — Virtualized inference

- Run Gym inside a minimal inference guest.
- Investigate shared memory between host and guest.
- Experiment with dynamic CPU allocation.
- Evaluate virtualization overhead.
- Consider extending the architecture to other system services.

## 12. Related research

### Model architecture

- LFM3 Technical Report
- Cera inference engine

### Memory management and inference

- PagedAttention
- Jenga: Effective Memory Management for Serving LLM with Heterogeneity
- SGLang and RadixAttention
- vLLM Hybrid KV Cache Manager
- TurboQuant
- KIVI: Two-bit KV Cache Quantization

### Routing and model execution

- RouteLLM
- Speculative Decoding
- Compute, Commit, Retrieve: How Recurrent Computation Reaches Attention Memory in Hybrid Language Models

### Performance characterization

- Hydra: Phase-Aware Workload Characterization of LLM Inference across Edge SoC Generations

### Operating system primitives

- L4Re Spaces and Mappings
- Fuchsia Virtual Memory Objects
- Fuchsia VMO Data Transfer
- Linux memfd_create
- Linux Unix Domain Sockets

## Conclusion

The immediate objective is a practical local assistant and a reproducible inference research environment.

The broader opportunity is to investigate the interaction between language model architecture, inference engines, memory management, CPU scheduling, isolation, and virtualization within a fully controllable operating-system stack.

Gym can become both a useful inference runtime and a real-world workload driving the architectural evolution of Akuma.

Each stage should produce independently useful results. The long-term microkernel and virtualization directions should arise from demonstrated workload requirements rather than precede them.
