"""What a command wrote, seen by the runtime: small text files whole, anything else by name and size. An observation, not a check that it is right.
Runs on the host after the command's sandbox is gone (it dies with all its processes), reads only inside the box's own directory, follows no link and writes nothing."""
import os, stat
EACH, ALL, FILES, ENTRIES = 1024, 4096, 8, 2000   # bytes a file, bytes a receipt, files named, entries looked at

def _walk(root):
    """(path, directory handle, name, lstat) of everything below root, through directory handles, so that no link is ever followed."""
    n = 0
    for base, dirs, files, fd in os.fwalk(root, follow_symlinks=False, onerror=lambda e: None):
        dirs.sort()
        for name in sorted(files):
            n += 1
            if n > ENTRIES: return
            try: yield os.path.relpath(os.path.join(base, name), root), fd, name, os.stat(name, dir_fd=fd, follow_symlinks=False)
            except OSError: continue

def look(root): return {p: (s.st_ino, s.st_size, s.st_mtime_ns) for p, _, _, s in _walk(root) if stat.S_ISREG(s.st_mode)}

def _read(fd, name, was):
    """The bytes, or why not. The opened file must be the one that was looked at."""
    try: h = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=fd)
    except OSError: return None, 'not readable'
    try:
        s = os.fstat(h)
        if not stat.S_ISREG(s.st_mode) or (s.st_ino, s.st_dev) != (was.st_ino, was.st_dev): return None, 'not a plain file'
        b = os.read(h, EACH + 1)
    finally: os.close(h)
    if len(b) > EACH or len(b) != s.st_size: return None, 'too large'
    try: t = b.decode()
    except UnicodeDecodeError: return None, 'not text'
    return (None, 'not text') if any(c < ' ' and c not in '\n\t' for c in t) else (t, None)

def receipt(root, before, output):
    """(text for the receipt, record). Empty text if no plain file was written."""
    lines, record, left, more = [], [], ALL, 0
    for path, fd, name, s in _walk(root):
        if not stat.S_ISREG(s.st_mode) or before.get(path) == (s.st_ino, s.st_size, s.st_mtime_ns): continue
        if len(record) == FILES: more += 1; continue
        what = 'changed' if path in before else 'created'; shown = ''.join(c if c.isprintable() else '?' for c in path)[:200]
        text, why = _read(fd, name, s)
        if text is not None and text.strip() and text.strip('\n') in output: text, why = None, 'content is in the output above'
        elif text is not None and len(text.encode()) > left: text, why = None, 'content left out, the receipt is full'
        elif text is None: why = 'content left out: ' + why
        head = f'File {what}: {shown} ({s.st_size} bytes, ' + ('empty)' if text == '' else 'complete)' if text is not None else why + ')')
        lines.append(head + ('\n' + text.rstrip('\n') if text else '')); left -= len((text or '').encode()); record.append(dict(path=path, what=what, bytes=s.st_size, shown=text is not None, why=why))
    if more: lines.append(f'{more} more files written, not listed')
    return '\n'.join(lines), record
