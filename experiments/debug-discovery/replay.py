"""replay.py DIR CASE..: are the cases reproducible? Runs the recorded calls again and names the turns that print something else."""
import sys, tempfile
from pathlib import Path
import lab
for n in sys.argv[2:]: w = lab.World(Path(sys.argv[1]) / n, lab.CASES[n], None, None); print(n, lab.CASES[n]['task'], 'turns', len(w.S) - 1, 'differ', w.differs, 'seconds', w.seconds, flush=True); w.close()
