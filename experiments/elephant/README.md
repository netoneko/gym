# The Tower of the Elephant

Bonsai reads a whole story and reports on it, in ten minutes. Brief: [docs/briefs/gym-tower-of-the-elephant-brief.md](../../docs/briefs/gym-tower-of-the-elephant-brief.md). The apparatus is [the combined one](../../docs/plan-icarus-combined.md): Meow's tools, deterministic memory at 24,576, Socrates, rules version 1, seed 1, 600 s and 60 turns for everything.

- **Text:** Robert E. Howard, *The Tower of the Elephant*, Weird Tales, March 1933. The copyright was not renewed (public domain in the United States). Taken from [Wikisource](https://en.wikisource.org/wiki/The_Tower_of_the_Elephant) on 1 January 2027.
- **Normalised** by `prepare.py`: wiki headers out, title and chapter numbers in, six invisible soft hyphens out, paragraphs wrapped at 80 columns so that lines can be cited. 933 lines, 9,740 words with the headings, 54,352 bytes, sha256 `aee35797231c88f5ba25a3dc0b7dbe948de1c23ae917b2ac2e2f6b2f5c2003e0`.
- **Checked** by `compare.py` against the scan of the magazine at the Internet Archive, from the second paragraph on: 98.3 % of the words are the same, and everything else is page headers, hyphens and letters that the scanner misread. No passage is missing.
- **In the box** the story is read-only. `read_file` gives at most 4,000 characters, so one whole reading takes at least 14 calls.
- **`key.md`** is the answer key with the rubric, written before the run.
- **`coverage.py`** tells from the receipts which lines he was shown.

No supervisor in the pilot. The rules can take him back out of a loop; they know nothing of the story.
