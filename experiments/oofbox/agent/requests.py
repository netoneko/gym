"""The two things meow.py uses of `requests`, on http.client: RustPython has no pip."""
import http.client
import json as _json


class _Response:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def json(self):
        return _json.loads(self._body)

    def close(self):
        pass


def post(url, headers=None, json=None):
    host, _, path = url.partition("://")[2].partition("/")
    c = http.client.HTTPConnection(host, timeout=600)
    try:
        c.request("POST", "/" + path, _json.dumps(json).encode(), {**(headers or {}), "Content-Type": "application/json"})
        r = c.getresponse()
        return _Response(r.status, r.read())
    finally:
        c.close()
