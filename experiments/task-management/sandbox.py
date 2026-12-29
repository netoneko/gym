"""A disposable directory seen as /testbed in bubblewrap: read-only system, no network, no home, no access to this repo."""
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile


class Box:
    def __init__(self, root=None, copy=None):
        self.dir = Path(tempfile.mkdtemp(prefix='tm-', dir=root))
        if copy:
            shutil.copytree(copy.dir, self.dir, dirs_exist_ok=True, symlinks=True)

    def run(self, command, timeout=10, limit=5000):
        """The command's output as the agent sees it, and its exit status."""
        args = ['prlimit', '--fsize=1048576', '--as=536870912', '--core=0', '--nofile=128',
                'bwrap', '--tmpfs', '/', '--ro-bind', '/usr', '/usr', '--symlink', 'usr/bin', '/bin',
                '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64',
                '--symlink', 'usr/sbin', '/sbin', '--dir', '/home', '--dir', '/tmp', '--proc', '/proc', '--dev', '/dev',
                '--bind', str(self.dir), '/testbed', '--unshare-all', '--die-with-parent', '--new-session',
                '--chdir', '/testbed', '--clearenv', '--setenv', 'PATH', '/usr/bin:/bin',
                '--setenv', 'HOME', '/home', '--setenv', 'LANG', 'C.UTF-8', 'bash', '-c', command]
        # A capped file avoids buffering arbitrary output in the host process.
        with tempfile.TemporaryFile(dir=self.dir.parent) as stream:
            try:
                status = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=stream,
                                        stderr=subprocess.STDOUT, timeout=timeout).returncode
                suffix = ''
            except subprocess.TimeoutExpired:
                status, suffix = 124, f'\nKilled after {timeout} s'
            stream.seek(0)
            out = stream.read(limit).decode(errors='replace') + suffix
        if out.startswith(('bwrap: ', 'prlimit: ')):
            raise RuntimeError(out)
        return out.strip('\n'), status if status >= 0 else 128 - status

    def holds(self, predicate):
        return self.run(predicate)[1] == 0

    def snapshot(self):
        """Every path with its mode and content, to tell a look from a change."""
        found = {}
        for base, dirs, files in os.walk(self.dir):
            for name in dirs + files:
                p = Path(base, name)
                mode = p.lstat().st_mode
                if stat.S_ISLNK(mode):
                    data = os.readlink(p)
                elif stat.S_ISREG(mode) and os.access(p, os.R_OK):
                    data = p.read_bytes()
                else:
                    data = None
                found[str(p.relative_to(self.dir))] = (mode, data)
        return found

    def close(self):
        subprocess.run(['chmod', '-R', 'u+rwX', str(self.dir)], check=False)
        shutil.rmtree(self.dir, ignore_errors=True)
