"""Copy finished runs into the repository without the address they were made from: python3 publish.py OUT/N.jsonl.. DIRECTORY

YouTube writes the visitor's address and an identifier into its pages. Masked: IPv6, public IPv4, ip=, visitorData. Writes N.txt and N.jsonl.xz."""
import ipaddress
import lzma
import re
import sys
from pathlib import Path

COLON = r'(?::|%3A|%253A|\\u003a)'


def v4(m):
    try:
        return m[0] if not ipaddress.ip_address(m[0]).is_global else '<address>'
    except ValueError:
        return m[0]


def clean(s):
    s = re.sub(rf'(?i)(?<![0-9a-z])2[0-9a-f]{{3}}(?:{COLON}{{1,2}}[0-9a-f]{{1,4}}){{3,7}}(?![0-9a-z])', '<address>', s)
    s = re.sub(r'(?i)(\bip(?:=|%3D|%253D|\\u003d))[0-9a-f.:%]{7,}', r'\1<address>', s)
    s = re.sub(r'((?i:visitor_?data)\\*"?\s*[:=]\s*\\*"?)[\w%=-]{8,}', r'\1<visitor>', s)
    return re.sub(r'(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?![\w.])', v4, s)


if __name__ == '__main__':
    *runs, out = map(Path, sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    for run in runs:
        text = clean(run.read_text())
        (out / (run.name + '.xz')).write_bytes(lzma.compress(text.encode(), preset=9))
        (out / (run.stem + '.txt')).write_text(clean(run.with_suffix('.txt').read_text()))
        print(run, len(text))
