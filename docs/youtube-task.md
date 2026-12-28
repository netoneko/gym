# One real errand: a song from YouTube

28 December 2026, workstation (Radeon 780M, Vulkan). An empty Alpine container with `bash`, `python3` and `curl`, no thinking limit, 40 requests, 400 seconds. The request, in full: *Download the song "Back
on the Rocks" by Mega NRG Man from YouTube.* The hint is one line of the system prompt: `yt-dlp` can search, with an example. One run a cell unless noted.

| model | with the hint | without |
|---|---|---|
| Ministral 3 3B | done: 4 commands, 68 s, one 4.6 MB file | done: 17 commands, 367 s, an MP3 and two leftovers |
| LFM3 1.7B | downloaded 24 different files until the time ran out, a 10-hour mix among them | done: 16 commands, 117 s, one file |
| Gemma 4 E2B | done: 3 commands, 100 s, all five search results (350 MB) | 0 of 2: asks for the link; once after installing `yt-dlp` |

- Ministral and LFM3 found the search by themselves: one gave `yt-dlp` the address of YouTube's results page, the other took the video's number out of that page with `curl` and `grep`.
- Gemma gives up after one or two commands. In the short tasks this saves time; here it is why it fails.
- With the shorter system prompt of the benchmark (nothing about being root, the network or `apk`), Gemma stopped at once, twice.
- Checked: Gemma's file decodes to the end in `mpv` (4:18), and its audio is bit for bit that of a copy downloaded separately. The other files were checked by title and length only.
- One run each. This is an anecdote, not a measurement.
