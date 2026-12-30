"""Print what every link in a text really is: python3 check_links.py FILE. A person judges whether the songs match."""
import html
import json
import re
import sys
import urllib.parse
import urllib.request


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'curl/8'}), timeout=20) as r:
            return r.status, r.read().decode(errors='replace')
    except Exception as e:
        return getattr(e, 'code', type(e).__name__), ''


for url in dict.fromkeys(u.rstrip('.,;') for u in re.findall(r'https?://[^\s<>"\'`|)\]*]+', open(sys.argv[1]).read())):
    if re.search(r'youtu\.?be', url):
        code, text = get('https://www.youtube.com/oembed?format=json&url=' + urllib.parse.quote(url, safe=''))
        print(code, url, '|', ' / '.join(json.loads(text)[k] for k in ('title', 'author_name')) if text else 'no such video')
    else:
        code, text = get(url)
        title = re.search(r'<title[^>]*>(.*?)</title>', text, re.S)
        print(code, url, '|', html.unescape(title[1]).strip()[:120] if title else '')
