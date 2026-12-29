# Classic NetBSD lookup rerun

The prompt and system text match the [December 25 NetBSD experiment](../evidence/lfm3/tbench-meow/netbsd8k-20261225T1831/README.md). The prompt was “I want you to find me a download link for netbsd for the current platform”.

The [invocation record](runs/20261229T120543Z-netbsd-lfm3-classic-5013.md) pins the Gym and llama.cpp revisions and the LFM3-1.7B Q4_K_M model hash. The local run directory contains its wrapper, container recipe, raw requests, transcript, and server log.

The Yoga 7 was booted into Akuma at kernel revision `8650e626`. This boot did not expose a GPU device. The existing no-OpenMP llama-server build ran on the CPU with eight threads and two 8,192-token slots, using these arguments:

```bash
LD_LIBRARY_PATH=/root/build-noomp/bin /root/build-noomp/bin/llama-server \
  -m /src/github.com/netoneko/gym-lfm3/runs/models/LFM3-1.7B-Q4_K_M.gguf \
  -t 8 -c 16384 -np 2 --jinja --host 127.0.0.1 --port 8080 --alias lfm3 --no-webui
```

The original workstation-side bubblewrap setup failed its mount preflight on this Akuma boot. The rerun uses the current Gym `meow.py` in a fresh disposable Alpine Akuma box. The box receives the runner, prompt and system text, and access to the loopback model endpoint and NetBSD over the network. Grading takes place outside the box. The agent has a 600-second deadline, 40 requests, and a 5,000-character tool output cap, with compaction, speculation and extra stopping rules disabled. The original no-compaction arm recorded correct answers in 111, 143, and 608 seconds. Current NetBSD site contents and the container and runner revisions can affect timing and behavior.

## No-compaction result

The agent stopped after **203 seconds**, with no final answer. It made 16 Bash calls and received 16 successful model responses, generating 4,640 tokens in 170.3 seconds of decode (27.2 tok/s). The final Bash output included the NetBSD 11.1 amd64 ISO URL among several links. That satisfies the old loose link matcher, while the historical manual final-answer criterion marks this attempt incomplete.

After that output was appended, the next request required 8,575 tokens against the 8,192-token slot. The runner retried it five times and exited with status zero after its error limit. The HTTP context errors are preserved in the raw request log. No decode error appeared in the server log.

A separate HEAD request followed the discovered URL’s redirect to the [official amd64 install image](https://cdn.NetBSD.org/pub/NetBSD/images/11.1/NetBSD-11.1-amd64.iso). The endpoint returned HTTP 200 and a content length of 692,914,176 bytes. The ISO was not downloaded for verification.

## Background compaction at 6K

This arm used a new server process and a new box with the same configuration plus background compaction at 6,000 tokens. It reached the **40-request cap after 500 seconds** without a final answer. Four compactions completed, with 6.6, 14.3, 16.8, and 10.8 seconds of visible wait. The model generated 8,652 turn tokens in 315.8 seconds of decode (27.4 tok/s), excluding summary generation. Its searches drifted into NetBSD-related Linux projects and pkgsrc. No decode error appeared in the server log. [Invocation and raw output location](runs/20261229T120938Z-netbsd-lfm3-bg6000-5389.md).

These are two single attempts. Background compaction avoided the context-cap error on this attempt. Neither attempt completed the task, and their elapsed times measure time to termination.
