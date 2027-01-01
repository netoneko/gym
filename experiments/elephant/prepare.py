"""prepare.py SOURCE OUT.txt: the three chapters of the Wikisource edition as plain text: header templates taken out, chapter numbers put in, paragraphs wrapped at 80 columns so that lines can be cited. Six invisible soft hyphens are taken out. No word of the story is touched."""
import re, sys, textwrap
from pathlib import Path
src = Path(sys.argv[1]); out = ['THE TOWER OF THE ELEPHANT', '', 'by Robert E. Howard', '']
for n, c in enumerate(('I', 'II', 'III')):
    t = (src / f'wsChapter{c}.wiki').read_text().replace('\u00ad', ''); t = re.sub(r'^\{\{header.*?\n\}\}', '', t, count=1, flags=re.S); assert '{{' not in t and '[[' not in t and '<' not in t, re.findall(r'.{20}(?:\{\{|\[\[|<).{40}', t)
    out += ['', f'CHAPTER {c}', '']
    for p in re.split(r'\n\s*\n', t.strip()):
        q = textwrap.wrap(' '.join(p.split()), 80, break_long_words=False, break_on_hyphens=False); assert ' '.join(q).split() == p.split(); out += q + ['']
Path(sys.argv[2]).write_text('\n'.join(out).rstrip() + '\n')
