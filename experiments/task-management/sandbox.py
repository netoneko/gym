"""A disposable directory seen as /testbed in bubblewrap: read-only system, no network, no home, no access to this repo."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


class Box:
    def __init__(self, root=None, copy=None):
        self.dir = Path(tempfile.mkdtemp(prefix='tm-', dir=root))
        if copy:
            shutil.rmtree(self.dir)
            shutil.copytree(copy.dir, self.dir, symlinks=True)

    def run(self, command, timeout=10, limit=5000):
        """The command's output as the agent sees it, and its exit status."""
        args = ['bwrap', '--tmpfs', '/', '--ro-bind', '/usr', '/usr', '--symlink', 'usr/bin', '/bin', '--symlink', 'usr/lib', '/lib',
                '--symlink', 'usr/lib64', '/lib64', '--symlink', 'usr/sbin', '/sbin', '--dir', '/home', '--dir', '/tmp', '--proc', '/proc', '--dev', '/dev',
                '--bind', str(self.dir), '/testbed', '--unshare-all', '--die-with-parent', '--new-session', '--chdir', '/testbed', '--clearenv',
                '--setenv', 'PATH', '/usr/bin:/bin', '--setenv', 'HOME', '/home', '--setenv', 'LANG', 'C.UTF-8', 'bash', '-c', command]
        try:
            p = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
            out, status = p.stdout.decode(errors='replace'), p.returncode
        except subprocess.TimeoutExpired as e:
            out, status = (e.stdout or b'').decode(errors='replace') + f'\nKilled after {timeout} s', 124
        if out.startswith('bwrap: '):
            raise RuntimeError(out)
        return out[:limit].strip('\n'), status

    def holds(self, predicate):
        return self.run(predicate)[1] == 0

    def snapshot(self):
        """Every path with its mode and content, to tell a look from a change."""
        found = {}
        for base, dirs, files in os.walk(self.dir):
            for name in dirs + files:
                p = Path(base, name); mode = p.lstat().st_mode
                data = os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() and os.access(p, os.R_OK) else None
                found[str(p.relative_to(self.dir))] = (mode, data)
        return found

    def close(self):
        subprocess.run(['chmod', '-R', 'u+rwX', str(self.dir)], check=False)
        shutil.rmtree(self.dir, ignore_errors=True)
