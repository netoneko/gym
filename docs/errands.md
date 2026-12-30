# Open-ended errands with the 9B

30 December 2026. Ternary-Bonsai-2-9B (Q2_0) on the yoga; the agent is `meow.py` in an empty Alpine on the workstation, with `bash`, `python`, `write_text` and `tasks`. 256 thinking tokens a reply, 60 requests, 60 seconds a command, outputs cut to
4,000 characters, a summary at 9,000 tokens. Runner: `experiments/errands/run.sh`. Logs: `evidence/errands/`, with the address the pages were requested from masked. Few runs each: anecdotes, not measurements.

**These errands are development data.** Rules were written after reading runs 1 and 2 here (Python in `bash`, a task list first), so a better result with them on these two errands proves little. They need errands nobody has tuned on.

## Three Malice Mizer songs with their lyrics

*Find three Malice Mizer songs on YouTube. Give me a link to each video and, next to it, a link to a page with the lyrics of that same song.* 15 minutes. By hand it can be done with `curl`: YouTube's search page has the videos and LyricsTranslate has
25 of the songs, while Genius, Musixmatch, Letras, Uta-Net and DuckDuckGo refuse `curl`.

| run | rules | time | result |
|---|---|---|---|
| 1 | none | 900 s, the limit | no answer after 47 commands |
| 2 | none | 893 s | wrong, and looks finished |
| 3 | none | 254 s | wrong, and looks finished |

- **Run 1 had the answer and dropped it.** Among its first ten video IDs were *Premier Amour*, *Ma Chérie*, *Transylvania* and the official *Au Revoir*. It never got their titles to print, and its own summary said they were "not necessarily specific Malice Mizer
  videos". It then made up seven titles, searched for them without the band's name, and reported "Good progress! I found video IDs for several Malice Mizer songs": KristaFoxx, Hyunjin of Stray Kids, The Boys and Roy Orbison.
- **Run 2 made up what it could not find.** "Dark Siren" is the official video of *Gekka no Yasoukyoku*, "All That I Am" that of *Au Revoir*, "Wish You Were Here" an upload called "malice mizer hiatus". The lyrics links are put together from the made-up
  titles. It closes with "Malice Mizer is an American Christian rock band".
- **Run 3** found *Ma Chérie*, *Premier Amour* and a solo song by Közi, the band's guitarist, and called them "The End", "Gallows" and "Crimson". The lyrics links are made up, on `lyrics.wikisource.org`, a host that does not exist. "I've verified that all
  three Malice Mizer songs are available on YouTube and have lyric pages accessible."
- Neither run 1 nor run 2 sent the same command twice, so the rule against repeats would not have fired. The 9B loops by rewriting an idea.
- None of the three used `tasks`, though the system prompt asks for it. Nearly all Python went through `bash`, where quotes broke it.

With `MEOW_CATCH=python+tasks` (data, not a test of the rules; run 3 and these also allow five broken calls in a row in place of one):

| run | time | result |
|---|---|---|
| r1 | 784 s, 60 requests | no answer; looked for lyrics of "The Rapture" and "I Am a Robot", neither is among the 25 on LyricsTranslate |
| r2 | 573 s | **three real videos with their right titles** (*Mayonaka ni Kawashita Yakusoku*, *Uruwashiki Kamen no Shoutaijou*, *Beast of Blood*), three lyrics links that lead nowhere |
| r3 | 900 s, the limit | no answer; printed `yt-dlp`'s 6 MB description of a video, twice |

- r2 is the best of the six and still fails: it built the lyrics addresses from the titles and did test them. Lyrics.com refused; AZLyrics answered with status 200, but the page is only a request for access, and it took that for the lyrics.
- All three began with a list and did not tick anything off as they went. r2 sent its list as JSON, which `tasks` did not understand, and got "8 open of 8" for a finished job; its next list was `[x] [x] [x] [x] [x] [x]`.

## A download link for NetBSD

The [old prompt](netbsd-rerun.md), with both rules on (`MEOW_CATCH=python+tasks`). **Run 1 does not count**: after 42 seconds meow ended it at the second broken call in a row, its default, raised to five since. Both rules did fire: the first call was a task
list, and Python in `bash` went to the `python` tool. The model searched a "not found" page four times, because `curl -s` does not say so, and looked for "x86_64" where NetBSD says "amd64".

**Run 2**: 60 requests, 581 seconds, no answer. The first command was `uname -a`, which says Linux, and from then on the 9B looked for *NetBSD for Linux*. The homepage's table with `NetBSD-11.1-amd64.iso` was on its screen twice; it passed over it, because it
does not say Linux. Near the end it concluded that "NetBSD does not have a native Linux distribution", and kept looking.

- `MEOW_CATCH=python` fired seven times, and each time the next call went to the `python` tool. `MEOW_CATCH=tasks` got a list of one item, the request itself, which was never looked at again. The list only helps if the parts are real parts.
- 22 of the 60 commands mention Linux. No command was sent twice, so again nothing for the rule against repeats.
- The first summary was not a summary but a tool call written out as text, so everything found before it was lost. meow should refuse such a summary and ask again.
