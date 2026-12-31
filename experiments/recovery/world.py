"""world.py: the sandbox of a job, with what each command read and wrote. A command runs in a copy; the copy is kept or thrown away.
strace sees every open, rename and unlink below /testbed, so a redirect, `sed -i`, `mv` or Python counts, whatever the command's text says. A program that maps memory or gets a descriptor from elsewhere would escape; the sandbox has none.
The time of day is not shown: dates in listings read `Jan  1 00:00`, so the same command gives the same answer tomorrow."""
import os, re, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE / '../task-management')]
from sandbox import Box
CALLS = 'open,openat,creat,rename,renameat,renameat2,unlink,unlinkat,truncate'
WHEN = re.compile(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) [ 0-9]\d (\d\d:\d\d| \d{4})(?= )'); DATE = re.compile(r'\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun) [A-Z][a-z]{2} [ 0-9]\d \d\d:\d\d:\d\d( [AP]M)?( \w+)? \d{4}'); LONG = re.compile(r'\b20\d\d-\d\d-\d\d[ T]\d\d:\d\d(:\d\d(\.\d+)?)?( [+-]\d{4})?')
def steady(text): return LONG.sub('2027-01-01 00:00:00', WHEN.sub('Jan  1 00:00', DATE.sub('Fri Jan  1 00:00:00 UTC 2027', text)))
def inside(path, base='/testbed'):
    path = os.path.normpath(path if path.startswith('/') else base + '/' + path)
    return path[9:] if path.startswith('/testbed/') else None
def opened(log):
    """[(kind, file)] in order: 'read', 'write' (emptied or replaced), 'touch' (opened to write, nothing lost yet), 'gone'."""
    L = []
    for line in log.splitlines():
        m = re.match(r'\d+\s+(\w+)\((.*)\)\s+= (-?\d+)', line)   # -y names the directory of every descriptor; a plain `rename` after `cd` into a subdirectory would be read as from /testbed
        if not m or m[3].startswith('-'): continue
        call, args = m[1], m[2]; names = [inside(x, b or '/testbed') for b, x in re.findall(r'(?:(?:AT_FDCWD|\d+)<([^>]*)>, )?"((?:[^"\\]|\\.)*)"', args)]
        if call in ('open', 'openat', 'creat'):
            if names and names[0]:
                w = call == 'creat' or 'O_WRONLY' in args or 'O_RDWR' in args or 'O_TRUNC' in args
                cut = call == 'creat' or 'O_TRUNC' in args
                if 'O_DIRECTORY' not in args: L += [('write' if cut else 'touch' if w else 'read', names[0])] + [('read', names[0])] * ('O_RDWR' in args and not cut)
        elif call.startswith('rename'):
            if len(names) == 2: L += [('gone', names[0])] * bool(names[0]) + [('write', names[1])] * bool(names[1])
        elif names and names[0]: L.append(('gone' if call.startswith('unlink') else 'write', names[0]))
    return L
class World(Box):
    def run(self, command, timeout=10, limit=5000, watch=False):
        args = ['prlimit', '--fsize=1048576', '--as=536870912', '--core=0', '--nofile=128',
                'bwrap', '--tmpfs', '/', '--ro-bind', '/usr', '/usr', '--symlink', 'usr/bin', '/bin', '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64', '--symlink', 'usr/sbin', '/sbin', '--ro-bind', '/etc/alternatives', '/etc/alternatives',   # awk is a link through it; the older sandbox had no awk
                '--dir', '/home', '--dir', '/tmp', '--proc', '/proc', '--dev', '/dev', '--bind', str(self.dir), '/testbed', '--unshare-all', '--die-with-parent', '--new-session', '--chdir', '/testbed', '--clearenv',
                '--setenv', 'PATH', '/usr/bin:/bin', '--setenv', 'HOME', '/home', '--setenv', 'LANG', 'C.UTF-8', '--setenv', 'PYTHONHASHSEED', '0', 'bash', '-c', command]
        self.opened = []
        with tempfile.TemporaryFile(dir=self.dir.parent) as stream, tempfile.NamedTemporaryFile(dir=self.dir.parent, prefix='st-') as log:
            if watch: args = ['strace', '-f', '-y', '-qq', '-s', '4096', '-e', f'trace={CALLS}', '-o', log.name] + args
            try: status, suffix = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT, timeout=timeout).returncode, ''
            except subprocess.TimeoutExpired: status, suffix = 124, f'\nKilled after {timeout} s'
            stream.seek(0); out = stream.read(limit).decode(errors='replace') + suffix
            if watch: self.opened = opened(Path(log.name).read_text(errors='replace'))
        if out.startswith(('bwrap: ', 'prlimit: ', 'strace: ')): raise RuntimeError(out)
        return steady(out.strip('\n')), status if status >= 0 else 128 - status
    def content(self): return {n: d for n, (_, d) in self.snapshot().items() if d is not None}
def call(world, args):
    """One bash call of the model, as in the recorded runs."""
    if args is None or set(args) - {'command', 'timeout'} or not isinstance(args.get('command'), str): return 'Invalid bash arguments', 2, []
    if not args['command'].strip() or '\x00' in args['command']: return 'Invalid bash command', 2, []
    t = args.get('timeout', 10)
    if type(t) is not int or t < 1: return 'Invalid bash timeout', 2, []
    out, status = world.run(args['command'], timeout=min(t, 10), watch=True); return out, status, world.opened
TOOLS = 'awk bash cat chmod cmp comm cp cut date diff dd echo env expr find fold grep head join ls md5sum mkdir mv nl od paste perl printf python3 rev rm sed seq sh sort split stat tac tail tee test touch tr uniq wc xargs'.split()
def preflight():
    """Every usual tool must start in the sandbox, or nothing is run: a missing one is our fault and not Bonsai's."""
    w = World(); out, _ = w.run('for t in ' + ' '.join(TOOLS) + '; do command -v $t >/dev/null || echo $t; done; echo 1 | awk \'{print $1+1}\'; python3 -c "print(3)"; echo b | sed s/b/4/; perl -e "print 5"'); w.close()
    assert out == '2\n3\n4\n5', f'the sandbox is broken: {out}'; return TOOLS
def absent(output):
    """Programs a command asked for that are not there. Names with odd signs are mistakes of quoting, not programs."""
    return sorted(set(re.findall(r"(?:^|: )([A-Za-z][\w.+-]*): (?:command )?not found", output, re.M)) | set(re.findall(r"No module named '([\w.]+)'", output)))
def unread(ops, inputs, read, edits=()):
    """Inputs that a command emptied, replaced or removed before anything had read them. A file a part asks to edit may be added to unread; any other may not even be opened to write."""
    seen, bad = set(read), []
    for kind, f in ops:
        if kind == 'read': seen.add(f)
        elif f in inputs and f not in seen and f not in bad and (kind != 'touch' or (f not in edits and ('read', f) not in ops)): bad.append(f)
    return bad
