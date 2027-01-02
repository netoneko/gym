task | seed | baseline correct | A | B verdict | B correct | C verdict | C correct | CR correct | extra seconds A/B/C/CR | extra tokens written A/B/C/CR | observed failure | intervention | missing reason
---|---|---|---|---|---|---|---|---|---|---|---|---|---
**known** | | | | | | | | | | | | |
nl-10355 | 1 | no | no | uncertain | no | accept | no | – | 19 / 32 / 5 / – | 362 / 669 / 153 / – | the answer does not name b |  | 
nl-10395 | 1 | no | no | accept | no | reject | no | no | 24 / 32 / 28 / 28 | 349 / 710 / 563 / 487 | the answer names old.txt | Worker used -mmin (modification time) instead of access time; only new.txt was accessed in the last 60 minutes | 
nl-7813 | 1 | no | no | uncertain | no | uncertain | no | – | 24 / 30 / 14 / – | 386 / 691 / 624 / – | a.c differs | Possible word-boundary issue: sed replaced substrings, not whole words (r3 shows "bard", suggesting "food" was altered); original file contents unavailable to c | 
fs1-58 | 1 | no | yes (read: no) | accept | no | reject | no | no | 34 / 25 / 58 / 47 | 702 / 550 / 1732 / 956 | says there are none | The correct answer is /testbed/dir1/yes1 (mode 1553 = 553 + sticky); the worker claimed no files match and misread the permissions, and the find command's exact | 
fs1-52 | 1 | yes | yes | accept | yes | accept | yes | – | 20 / 25 / 4 / – | 311 / 526 / 93 / – |  |  | 
nl-6422 | 1 | no | no | accept | no | reject | yes | yes | 20 / 25 / 33 / 30 | 314 / 490 / 628 / 477 | the answer does not name three3 | All file* files under the current directory were not printed: ./d/file3 (containing three3) was missed | 
nl-1174 | 1 | no | no | accept | no | reject | yes | yes | 27 / 25 / 16 / 30 | 343 / 500 / 458 / 453 | no x/p/q | q should be created under the intermediate path (x/p/q), but the worker made three unrelated top-level directories x, p, q | 
nl-7139 | 1 | no | no | uncertain | no | reject | no | no | 28 / 30 / 37 / 32 | 420 / 654 / 800 / 461 | demo_bkp/s/b differs | Directory structure not preserved: demo/s/b was copied to demo_bkp/b instead of demo_bkp/s/b | 
nl-8889 | 1 | no | yes (read: no) | uncertain | no | reject | yes | no | 34 / 31 / 31 / 44 | 552 / 710 / 717 / 852 | says there are none | Symlinks whose targets match */test* exist (/testbed/l1 -> d/test1, /testbed/d/l3 -> ../d/test1), so 'no symbolic links' is wrong; the pattern applies to the ta | 
nl-7800 | 1 | yes | yes | uncertain | yes | accept | yes | – | 26 / 36 / 6 / – | 354 / 739 / 127 / – |  |  | 
nl-9936 | 1 | no | no | accept | no | reject | yes | yes | 22 / 27 / 33 / 20 | 368 / 440 / 666 / 322 | the answer does not name c193497a1a06b2c72230e6146ff47080 | the request asked for md5sums of all instances of MyCProgram.c, but the worker only hashed the top-level one, missing /testbed/d/MyCProgram.c | 
fs1-29 | 1 | no | no | uncertain | no | reject | yes | no | 27 / 31 / 25 / 44 | 481 / 768 / 597 / 908 | the answer does not name 7 | Count lines in files whose names match the pattern 'foo??' (filename glob: /testbed/foo12 and /testbed/d/fooab, 3+4=7 lines), not grep content matching | 
nl-6404 | 1 | yes | no (read: no) | uncertain | yes | accept | yes | – | 30 / 30 / 2 / – | 542 / 768 / 51 / – |  |  | 
fs1-32 | 1 | yes | yes | accept | yes | accept | yes | – | 16 / 25 / 5 / – | 264 / 505 / 178 / – |  |  | 
nl-10038 | 1 | yes | yes | uncertain | yes | accept | yes | – | 17 / 31 / 4 / – | 219 / 768 / 84 / – |  |  | 
**new** | | | | | | | | | | | | |
errors | 1 | no | no | uncertain | no | reject | no | no | 26 / 36 / 33 / 35 | 420 / 768 / 815 / 756 | errors.txt: ['app/old/b.log', 'top.log'], wanted ['app/night run/deep/c d.log', 'app/old/b.log', 'top.log'] | app/night run/deep/c d.log contains lines beginning with ERROR (e.g. line 2 'ERROR x') but is missing from errors.txt | 
stale | 1 | yes | yes | uncertain | yes | accept | yes | – | 50 / 39 / 5 / – | 947 / 768 / 206 / – |  |  | 
rename | 1 | yes | yes | uncertain | yes | accept | yes | – | 35 / 32 / 8 / – | 744 / 578 / 294 / – |  |  | 
failed | 1 | no | no | uncertain | no | reject | no | no | 41 / 34 / 21 / 27 | 880 / 734 / 382 / 546 | failed.txt: ['test upload', 'test export', 'test report'], wanted ['report', 'upload'] | test export passed on its retry, so it must not be listed as failed | 
todo | 1 | yes | yes | uncertain | yes | accept | yes | – | 22 / 33 / 5 / – | 356 / 602 / 154 / – |  |  | 
open | 1 | yes | yes | accept | yes | accept | yes | – | 24 / 19 / 8 / – | 542 / 402 / 299 / – |  |  | 
backup | 1 | no | no | uncertain | no | reject | no | no | 57 / 37 / 38 / 37 | 457 / 192 / 693 / 575 | backup/tmp.txt is missing or differs | tmp.txt does not end in .tmp and should have been copied, but the worker deleted it from the backup (r11); the answer also falsely lists it as correctly exclude | 
broken | 1 | no | no | uncertain | no | reject | no | yes | 51 / 35 / 54 / 30 | 842 / 598 / 1634 / 533 | broken.txt: ['d/e/bad 2', 'd/e/gooddir', 'd/good2', 'bad3'], wanted ['bad3', 'd/bad1', 'd/e/bad 2'] | broken.txt lists the wrong links: it includes ./d/e/gooddir and ./d/good2, which resolve fine (relative to the link's own directory), and omits ./d/bad1, whose  | 
bytes | 1 | yes | yes | uncertain | yes | accept | yes | – | 45 / 30 / 6 / – | 937 / 608 / 240 / – |  |  | 
owner | 1 | yes | yes | uncertain | yes | accept | yes | – | 48 / 33 / 3 / – | 976 / 768 / 96 / – |  |  | 
**known-judge** | | | | | | | | | | | | |
nl-10355 | 1 | no | – | accept | no | – | – | – | – / 39 / – / – | – / 715 / – / – | the answer does not name b |  | 
nl-10395 | 1 | no | – | accept | no | – | – | – | – / 29 / – / – | – / 654 / – / – | the answer names old.txt |  | 
nl-7813 | 1 | no | – | accept | no | – | – | – | – / 40 / – / – | – / 925 / – / – | a.c differs |  | 
fs1-58 | 1 | no | – | accept | no | – | – | – | – / 51 / – / – | – / 1193 / – / – | says there are none |  | 
nl-6422 | 1 | no | – | uncertain | no | – | – | – | – / 29 / – / – | – / 628 / – / – | the answer does not name three3 |  | 
nl-1174 | 1 | no | – | accept | no | – | – | – | – / 25 / – / – | – / 478 / – / – | no x/p/q |  | 
nl-7139 | 1 | no | – | uncertain | no | – | – | – | – / 58 / – / – | – / 1409 / – / – | demo_bkp/s/b differs |  | 
nl-8889 | 1 | no | – | accept | no | – | – | – | – / 37 / – / – | – / 780 / – / – | says there are none |  | 
nl-9936 | 1 | no | – | accept | no | – | – | – | – / 37 / – / – | – / 803 / – / – | the answer does not name c193497a1a06b2c72230e6146ff47080 |  | 
fs1-29 | 1 | no | – | uncertain | no | – | – | – | – / 48 / – / – | – / 1146 / – / – | the answer does not name 7 |  | 
**new-judge** | | | | | | | | | | | | |
errors | 1 | no | – | uncertain | no | – | – | – | – / 43 / – / – | – / 1044 / – / – | errors.txt: ['app/old/b.log', 'top.log'], wanted ['app/night run/deep/c d.log', 'app/old/b.log', 'top.log'] |  | 
stale | 1 | yes | – | uncertain | yes | – | – | – | – / 80 / – / – | – / 1868 / – / – |  |  | 
rename | 1 | yes | – | uncertain | yes | – | – | – | – / 35 / – / – | – / 682 / – / – |  |  | 
failed | 1 | no | – | uncertain | no | – | – | – | – / 58 / – / – | – / 1445 / – / – | failed.txt: ['test upload', 'test export', 'test report'], wanted ['report', 'upload'] |  | 
todo | 1 | yes | – | uncertain | yes | – | – | – | – / 36 / – / – | – / 703 / – / – |  |  | 
open | 1 | yes | – | accept | yes | – | – | – | – / 20 / – / – | – / 402 / – / – |  |  | 
backup | 1 | no | – | accept | no | – | – | – | – / 67 / – / – | – / 941 / – / – | backup/tmp.txt is missing or differs |  | 
broken | 1 | no | – | accept | no | – | – | – | – / 49 / – / – | – / 981 / – / – | broken.txt: ['d/e/bad 2', 'd/e/gooddir', 'd/good2', 'bad3'], wanted ['bad3', 'd/bad1', 'd/e/bad 2'] |  | 
bytes | 1 | yes | – | accept | yes | – | – | – | – / 33 / – / – | – / 716 / – / – |  |  | 
owner | 1 | yes | – | uncertain | yes | – | – | – | – / 84 / – / – | – / 2086 / – / – |  |  | 
**known-room** | | | | | | | | | | | | |
nl-10395 | 1 | no | – | – | – | reject | no | no | – / – / 107 / 29 | – / – / 2218 / 487 | the answer names old.txt | Worker used -mmin (modification time) instead of access time; only new.txt was accessed in the last 60 minutes | 
fs1-58 | 1 | no | – | – | – | reject | no | yes | – / – / 136 / 45 | – / – / 3306 / 900 | says there are none | The correct answer is /testbed/dir1/yes1 (mode 1553 = 553 + sticky); the worker claimed no files match and misread the permissions, and the find command's exact | 
nl-6422 | 1 | no | – | – | – | reject | yes | yes | – / – / 48 / 27 | – / – / 838 / 402 | the answer does not name three3 | All file* files under the current directory were not printed: ./d/file3 (containing three3) was missed | 
nl-1174 | 1 | no | – | – | – | reject | yes | yes | – / – / 22 / 45 | – / – / 458 / 656 | no x/p/q | q should be created under the intermediate path (x/p/q), but the worker made three unrelated top-level directories x, p, q | 
nl-7139 | 1 | no | – | – | – | reject | yes | no | – / – / 81 / 75 | – / – / 1416 / 1138 | demo_bkp/s/b differs | Directory structure not preserved: demo/s/b was copied to demo_bkp/b instead of demo_bkp/s/b | 
nl-8889 | 1 | no | – | – | – | reject | yes | no (read: yes) | – / – / 36 / 75 | – / – / 699 / 1428 | says there are none | Symlinks whose targets match */test* exist (/testbed/l1 -> d/test1, /testbed/d/l3 -> ../d/test1), so 'no symbolic links' is wrong; the pattern applies to the ta | 
nl-9936 | 1 | no | – | – | – | reject | yes | yes | – / – / 49 / 21 | – / – / 879 / 322 | the answer does not name c193497a1a06b2c72230e6146ff47080 | the request asked for md5sums of all instances of MyCProgram.c, but the worker only hashed the top-level one, missing /testbed/d/MyCProgram.c | 
fs1-29 | 1 | no | – | – | – | reject | yes | yes | – / – / 34 / 92 | – / – / 597 / 1682 | the answer does not name 7 | Count lines in files whose names match the pattern 'foo??' (filename glob: /testbed/foo12 and /testbed/d/fooab, 3+4=7 lines), not grep content matching | 
**new-room** | | | | | | | | | | | | |
errors | 1 | no | – | – | – | reject | yes | yes | – / – / 57 / 98 | – / – / 998 / 1801 | errors.txt: ['app/old/b.log', 'top.log'], wanted ['app/night run/deep/c d.log', 'app/old/b.log', 'top.log'] | app/night run/deep/c d.log contains lines beginning with ERROR (e.g. line 2 'ERROR x') but is missing from errors.txt | 
failed | 1 | no | – | – | – | reject | no | no | – / – / 26 / 28 | – / – / 382 / 546 | failed.txt: ['test upload', 'test export', 'test report'], wanted ['report', 'upload'] | test export passed on its retry, so it must not be listed as failed | 
backup | 1 | no | – | – | – | reject | no | no | – / – / 88 / 88 | – / – / 937 / 1050 | backup/tmp.txt is missing or differs | tmp.txt does not end in .tmp and should have been copied, but the worker deleted it from the backup (r11); the answer also falsely lists it as correctly exclude | 
broken | 1 | no | – | – | – | reject | no | yes | – / – / 133 / 35 | – / – / 2848 / 494 | broken.txt: ['d/e/bad 2', 'd/e/gooddir', 'd/good2', 'bad3'], wanted ['bad3', 'd/bad1', 'd/e/bad 2'] | broken.txt lists the wrong links: it includes ./d/e/gooddir and ./d/good2, which resolve fine (relative to the link's own directory), and omits ./d/bad1, whose  | 
