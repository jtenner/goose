"""A single serial lane. Each item checkpoints and cleans before the next build."""
import subprocess
import sys
from pathlib import Path

root=Path(__file__).resolve().parent
for item in sys.argv[1:]:
    p=subprocess.run([sys.executable,str(root/'run_item.py'),item])
    if p.returncode:
        print('QUEUE STOPPED',item,'exit',p.returncode,flush=True)
        raise SystemExit(p.returncode)
    assert (root/item/'cleanup.json').exists()
print('SERIAL QUEUE COMPLETE',flush=True)
