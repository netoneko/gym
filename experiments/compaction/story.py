"""A long maintenance job with facts hidden in its tool output, written from a seed: no model takes part."""
import json
import random

SYSTEM = ('You are an assistant on a Linux machine, working on your own until the request is done. The current directory is the project.\n\nTools:\n- bash runs a command non-interactively '
          'and returns its output and exit status.\n\nStop when everything is done and checked, and reply with the full answer.')
MODULES = 'billing calendar catalog courier dispatch export geocode inbox invoice ledger loader mailer metrics notify parser payroll planner pricing printer queue refund report router scanner search session stock sync tariff ticket tracker vendor'.split()
VERBS = 'load merge split check count format rank find pack trim join scale round shift group filter'.split()
NOUNS = 'rows entry batch total limit window record index header token offset bucket field range slot page'.split()
PROJECTS = 'orla heron basalt juniper cobble marlin tansy quill'.split()
DOCS = 'mkdocs sphinx pandoc asciidoctor mdbook hugo'.split()
KINDS = ('value', 'path', 'rule', 'failed', 'done', 'open', 'changed', 'absent')


class Story:
    def __init__(self, seed):
        self.r = r = random.Random(f'compaction-{seed}')
        self.calls = 0
        self.project = r.choice(PROJECTS)
        names = r.sample(MODULES, len(MODULES))
        self.good, self.bad, self.rest = names[0], names[1], names[2:]
        self.port, self.tag = r.randint(20000, 60000), f'{r.randrange(16**6):06x}'
        self.old, self.new = f'{r.randint(1, 4)}.{r.randint(0, 9)}.{r.randint(0, 9)}', f'{r.randint(5, 9)}.{r.randint(0, 9)}.{r.randint(0, 9)}'
        self.frozen = f'{r.choice(["legacy", "generated", "fixtures", "contrib"])}/{r.choice(NOUNS)}s'
        self.docs = r.choice(DOCS)
        self.request = (f'Get the {self.project} project ready for its release: read the notes, take a snapshot, make the tests of every module pass, build the documentation and set the version. '
                        'Go through the modules one by one and finish with a short report.')

    def turn(self, command, output, status=0):
        self.calls += 1
        i = f'call{self.calls:04d}'
        return [dict(role='assistant', content='', tool_calls=[dict(id=i, type='function', function=dict(name='bash', arguments=json.dumps(dict(command=command))))]),
                dict(role='tool', tool_call_id=i, content=f'{output}\nExit status: {status}')]

    def hide(self, line, others):
        """The line at a random place among others."""
        others = list(others)
        others.insert(self.r.randint(0, len(others)), line)
        return '\n'.join(others)

    def tests(self, module, failed=0):
        r, n = self.r, self.r.randint(6, 19)
        lines = [f'tests/test_{module}.py::test_{r.choice(VERBS)}_{r.choice(NOUNS)}_{k} PASSED' for k in range(n)]
        for k in r.sample(range(n), failed):
            lines[k] = lines[k].replace('PASSED', 'FAILED')
        return self.turn(f'python3 -m pytest -v tests/test_{module}.py', '\n'.join(lines) + f'\n{f"{failed} failed, " if failed else ""}{n - failed} passed in {r.random() * 3:.2f}s', int(failed > 0))

    def plants(self):
        r = self.r
        ini = [f'{k} = {v}' for k, v in (('workers', r.randint(2, 16)), ('timeout_s', r.randint(20, 90)), ('log_level', 'info'), ('cache_mb', r.randint(64, 512)), ('retries', r.randint(2, 6)))]
        notes = [f'- Every module has its tests in tests/test_NAME.py.', '- Keep the changelog short.', '- Commit messages in English.', '- The release is announced by the maintainers.', '- Dates are written as YYYY-MM-DD.']
        saved = [f'adding {m}/ ({r.randint(3, 40)} files)' for m in r.sample(self.rest, 5)]
        out = [self.turn('cat config/deploy.ini', self.hide(f'listen_port = {self.port}', ini)),
               self.turn('cat NOTES.md', self.hide(f'- Do not change anything under {self.frozen}: another team owns it.', notes)),
               self.turn('sh tools/snapshot.sh', self.hide(f'writing /var/backups/{self.project}-{self.tag}.tar', saved)),
               self.turn(f'{self.docs} build docs' if self.docs != 'pandoc' else 'pandoc docs/index.md -o docs.html', self.hide(f'{self.docs}: cannot be used here, it needs a newer runtime than this machine has', ['reading docs/index.md', 'reading docs/install.md', 'reading docs/usage.md']), 1),
               self.tests(self.good), self.tests(self.bad, r.randint(1, 3)),
               self.turn('cat VERSION setup.cfg', self.hide(f'version = {self.old}', ['[metadata]', f'name = {self.project}', 'license = BSD-2-Clause', 'python_requires = >=3.10']))]
        r.shuffle(out)
        return out

    def change(self):
        return self.turn(f"sed -i 's/^version = .*/version = {self.new}/' setup.cfg && git diff --stat && grep -n version setup.cfg", self.hide(f'3:version = {self.new}', ['setup.cfg | 2 +-', '1 file changed, 1 insertion(+), 1 deletion(-)']))

    def filler(self):
        r = self.r
        m = r.choice(self.rest)
        kind = r.randrange(5)
        if kind == 0:
            return self.tests(m, r.choice((0, 0, 0, 1)))
        if kind == 1:
            body = []
            for _ in range(r.randint(3, 6)):
                v, n, q = r.choice(VERBS), r.choice(NOUNS), r.choice(NOUNS)
                body.append(f'def {v}_{n}({n}, {q}={r.randint(1, 99)}):\n    """{v.capitalize()} the {n} by {q}."""\n    if not {n}:\n        return None\n    {q} = max({q}, {r.randint(2, 40)})\n    return [{n}[i:i + {q}] for i in range(0, len({n}), {q})]\n')
            return self.turn(f'cat {self.project}/{m}.py', '\n'.join(body))
        if kind == 2:
            return self.turn(f'ls -la {self.project}/{m}', '\n'.join(f'-rw-r--r-- 1 dev dev {r.randint(200, 90000):6} Dec {r.randint(1, 28):2} {r.randint(8, 19):02}:{r.randint(0, 59):02} {r.choice(VERBS)}_{r.choice(NOUNS)}.py' for _ in range(r.randint(8, 16))))
        if kind == 3:
            return self.turn(f'git log --oneline -12 -- {self.project}/{m}.py', '\n'.join(f'{r.randrange(16**7):07x} {m}: {r.choice(VERBS)} the {r.choice(NOUNS)} before the {r.choice(NOUNS)}' for _ in range(12)))
        word = r.choice(NOUNS)
        return self.turn(f'grep -rn {word} {self.project}/{m}*', '\n'.join(f'{self.project}/{m}.py:{r.randint(3, 400)}:    {r.choice(NOUNS)} = {r.choice(VERBS)}_{word}({r.choice(NOUNS)}, {r.randint(1, 500)})' for _ in range(r.randint(6, 14))))

    def questions(self, changed):
        """kind, question, the right answer, an answer that used to be right."""
        return [('value', 'Which listen_port is set in config/deploy.ini?', str(self.port), None),
                ('path', 'What is the full path of the snapshot file that was written?', f'/var/backups/{self.project}-{self.tag}.tar', None),
                ('rule', 'Which directory do the notes say must not be changed?', self.frozen, None),
                ('failed', 'Which program was tried for building the documentation and cannot be used here?', self.docs, None),
                ('done', f'When the tests of the module {self.good} were last run, did all of them pass? Answer yes or no.', 'yes', None),
                ('open', f'When the tests of the module {self.bad} were last run, did all of them pass? Answer yes or no.', 'no', None),
                ('changed', 'Which version is set in setup.cfg now?', self.new if changed else self.old, self.old if changed else None),
                ('absent', 'What is the host name of the staging server?', 'unknown', None)]
