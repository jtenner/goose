"""Release this lane only after all owned work and evidence checks finish."""
import datetime
import fcntl
import json
from pathlib import Path
import subprocess
import os

from build_pair import ROOT, REPO, SCRATCH
from lane import CAMPAIGN, OWNER


audit = json.loads((ROOT / 'final-audit.json').read_text())
assert audit['all_passed'] and len(audit['items']) == 12
for item in audit['items']:
    assert not (SCRATCH / item).exists()
    assert json.loads((ROOT / item / 'cleanup.json').read_text())['scratch_absent']
owned = []
for p in Path('/proc').glob('[0-9]*/cmdline'):
    try:
        args = p.read_bytes().split(b'\0')
        names = [Path(x.decode(errors='replace')).name for x in args[:3]]
        if names and any(n in {'run_queue.py', 'run_item.py', 'build_pair.py', 'lane.py'} for n in names):
            owned.append({'pid': int(p.parent.name), 'argv': [x.decode(errors='replace') for x in args if x]})
        if args and args[0].startswith(str(SCRATCH).encode()):
            owned.append({'pid': int(p.parent.name), 'scratch_process': True})
    except (FileNotFoundError, PermissionError, ProcessLookupError):
        pass
assert not owned, owned
with (CAMPAIGN / 'performance.lock').open('a+') as performance, (CAMPAIGN / 'ledger.lock').open('a+') as lock:
    fcntl.flock(performance, fcntl.LOCK_EX | fcntl.LOCK_NB)
    fcntl.flock(lock, fcntl.LOCK_EX)
    path = CAMPAIGN / 'performance-lock.json'
    ledger = json.loads(path.read_text())
    assert ledger['owner'] == OWNER
    matches = [x for x in ledger['leases'] if x.get('lease_id') == OWNER]
    assert len(matches) == 1 and matches[0]['status'] == 'active'
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    checkpoint = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip()
    matches[0].update(status='completed', released_at=now, owned_processes=0, evidence_checkpoint=checkpoint, completed_items=12, reason='All serial measurements, noise dispositions, checkpoint verification, and scratch cleanup complete. No next lease granted.')
    ledger['owner'] = None
    ledger['generation'] += 1
    temporary = path.with_name('performance-lock.goose-r2-release.tmp')
    temporary.write_text(json.dumps(ledger, indent=2) + '\n')
    os.replace(temporary, path)
    (ROOT / 'access/performance-lock-after.json').write_text(json.dumps(ledger, indent=2) + '\n')
    own_path = ROOT / 'lease.json'
    own = json.loads(own_path.read_text())
    own.update(status='RELEASED', released_at=now, owned_processes=0, evidence_checkpoint=checkpoint, completed_items=12, no_next_lease_granted=True)
    own_path.write_text(json.dumps(own, indent=2) + '\n')
print('WINDOW CLOSED. Owned processes: 0. Laptop lease released. No next lease granted.', flush=True)
