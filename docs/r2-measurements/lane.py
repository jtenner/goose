"""Serial, thermally gated paired measurements of frozen R2 compiler builds."""
import datetime
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import random
import resource
import shutil
import signal
import statistics
import subprocess
import sys
import threading
import time

import workloads
from build_pair import ROOT, REPO, SCRATCH, command, sha

CAMPAIGN = Path('/home/dev/Projects/starshine-goose-campaign-20261023')
OWNER = 'goose-r2-measurements-20261029'
SENSOR = Path('/sys/class/hwmon/hwmon8')
CPU = 2
SEED = 20261029
BOOTSTRAPS = 20000


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def append(path, value):
    with path.open('a') as out:
        out.write(json.dumps(value) + '\n')


def temperature():
    if (SENSOR / 'name').read_text().strip() != 'k10temp' or (SENSOR / 'temp1_label').read_text().strip() != 'Tctl':
        raise RuntimeError('Tctl sensor identity changed')
    value = int((SENSOR / 'temp1_input').read_text())
    if not 0 < value < 130000:
        raise RuntimeError('Tctl is invalid')
    return value


def check_owner():
    ledger = json.loads((CAMPAIGN / 'performance-lock.json').read_text())
    if ledger['owner'] != OWNER:
        raise RuntimeError('Laptop lease ownership changed')


def competitors():
    names = {'goose', 'goose++', 'cc1', 'cc1plus', 'clang-19', 'clang++-19', 'gcc', 'g++', 'moonc', 'wasm-opt', 'rustc', 'make', 'ninja'}
    found = []
    for path in Path('/proc').glob('[0-9]*/comm'):
        try:
            name = path.read_text().strip()
            if name in names:
                found.append({'pid': int(path.parent.name), 'comm': name, 'cwd': str((path.parent / 'cwd').resolve()), 'argv': (path.parent / 'cmdline').read_bytes().replace(b'\0', b' ').decode(errors='replace')})
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            pass
    return found


def gate(record, label):
    start = time.monotonic()
    count = 0
    while True:
        check_owner()
        other = competitors()
        value = temperature()
        append(record / 'thermal.jsonl', {'utc': utc(), 'sample': label, 'phase': 'start-gate', 'tctl_millicelsius': value, 'wait_seconds': time.monotonic()-start, 'competitors': other})
        if other:
            raise RuntimeError('Competing heavy processes found before sample: ' + repr(other))
        if value <= 60000:
            return value
        if time.monotonic() - start >= 600:
            raise RuntimeError('Tctl did not cool to 60 C within 600 seconds; no sample started')
        if count % 30 == 0:
            print('COOLING', label, value / 1000, flush=True)
        count += 1
        time.sleep(1)


class Lane:
    def __init__(self, item):
        self.item = item
        self.record = ROOT / item
        self.builds = json.loads((self.record / 'builds.json').read_text())
        self.sequence = len(list((self.record / 'samples').glob('*.json'))) if (self.record / 'samples').exists() else 0
        (self.record / 'samples').mkdir(exist_ok=True)
        self.runner = SCRATCH / item / 'measure'
        self.block_indices = {}
        command(self.record, 'measure-build', ['/usr/bin/clang-19', '-O2', '-Wall', '-Wextra', str(ROOT / 'measure.c'), '-o', str(self.runner)])
        for side in ['A', 'B']:
            assert sha(self.builds[side]['binary']) == self.builds[side]['binary_sha256']

    def sample(self, cell, side, phase):
        self.sequence += 1
        label = f'{self.sequence:05d}-{phase}-{cell["name"]}-{side}'
        prefix = self.record / 'samples' / label
        start_temp = gate(self.record, label)
        args = [self.builds[side]['binary'], *cell['flags'], cell['source']]
        metric = prefix.with_suffix('.metrics.json')
        argv = ['/usr/bin/taskset', '-c', str(CPU), str(self.runner), str(metric), *args]
        env = os.environ.copy()
        env.update(GOOSE_HOME=str(SCRATCH / self.item / 'home'), GOOSE_GFX_HEADLESS='1', CMAKE_BUILD_PARALLEL_LEVEL='1', LC_ALL='C')
        stop = threading.Event()
        thermal = []
        def monitor():
            while not stop.wait(0.1):
                thermal.append({'utc': utc(), 'tctl_millicelsius': temperature()})
        watcher = threading.Thread(target=monitor)
        watcher.start()
        started = utc()
        try:
            with prefix.with_suffix('.stdout').open('wb') as out, prefix.with_suffix('.stderr').open('wb') as err:
                p = subprocess.Popen(argv, stdout=out, stderr=err, cwd=REPO, env=env, start_new_session=True)
                try:
                    status = p.wait(timeout=120)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid, signal.SIGKILL)
                    status = p.wait()
                    raise RuntimeError('Sample exceeded 120 seconds; process group killed and reaped')
        finally:
            stop.set()
            watcher.join()
        result = json.loads(metric.read_text())
        result.update(id=label, utc=started, argv=argv, phase=phase, side=side, source_sha256=sha(cell['source']), binary_sha256=self.builds[side]['binary_sha256'], start_tctl_millicelsius=start_temp, end_tctl_millicelsius=temperature(), thermal=thermal, stdout_sha256=sha(prefix.with_suffix('.stdout')), stderr_sha256=sha(prefix.with_suffix('.stderr')))
        actual = prefix.with_suffix('.stdout').read_text()
        result['output_valid'] = status == 0 and actual == cell['expected_stdout']
        save(prefix.with_suffix('.json'), result)
        append(self.record / 'raw.jsonl', result)
        if not result['output_valid']:
            raise RuntimeError(f'{label}: exit {status}, expected {cell["expected_stdout"]!r}, got {actual!r}; stderr {prefix.with_suffix(".stderr").read_text()[-1800:]}')
        return result

    def block(self, cell, index, phase):
        index = self.block_indices.get(cell['name'], 0)
        self.block_indices[cell['name']] = index + 1
        order = 'ABBA' if index % 2 == 0 else 'BAAB'
        rows = [self.sample(cell, side, phase) for side in order]
        a = [x['wall_ns'] for x in rows if x['side'] == 'A']
        b = [x['wall_ns'] for x in rows if x['side'] == 'B']
        controls = [a[1] / a[0], b[1] / b[0]]
        row = {'cell': cell['name'], 'phase': phase, 'index': index, 'order': order, 'sample_ids': [x['id'] for x in rows], 'controls': controls, 'ratio': math.sqrt(b[0]*b[1]/(a[0]*a[1])), 'accepted': all(.90 <= c <= 1.10 for c in controls)}
        append(self.record / 'blocks.jsonl', row)
        print(self.item, cell['name'], phase, index, 'ACCEPT' if row['accepted'] else 'REJECT', 'ratio', round(row['ratio'], 6), 'controls', [round(c, 5) for c in controls], flush=True)
        return row

    def qualify(self):
        input_root = self.record / 'inputs'
        input_root.mkdir(exist_ok=True)
        for attempt in range(3):
            generator = getattr(workloads, self.item.lower())
            cells = generator(input_root, 320 * 2**attempt)
            trial = self.record / 'qualification-inputs' / f'attempt-{attempt}'
            trial.mkdir(parents=True, exist_ok=False)
            for c in cells:
                shutil.copyfile(c['source'], trial / Path(c['source']).name)
            durations = []
            for cell in cells:
                durations.extend([self.sample(cell, side, 'qualification')['wall_ns'] for side in ['A','B']])
            if min(durations) >= 50000000:
                if max(durations) > 120000000000:
                    raise RuntimeError('Qualification duration exceeds 120 seconds')
                plan = {'item': self.item, 'frozen_at': utc(), 'qualification_attempt': attempt, 'cells': cells, 'input_sha256': {c['name']: sha(c['source']) for c in cells}, 'builds': self.builds, 'warmup_blocks': 2, 'rounds': 3, 'accepted_blocks_per_round': 10, 'max_attempts_per_round': 13, 'start_tctl_max_millicelsius': 60000, 'max_cooling_seconds': 600, 'controls': 'A second/first and B second/first wall times, each in [0.90,1.10]', 'point': 'exp(median(log(paired block ratio))) per cell; equal-weight geometric mean over primary cells', 'ci': '20000 bootstrap paired block resamples within each cell; percentile 95%; independent cell resamples for aggregate', 'bootstrap_seed': SEED, 'early_stop': 'round one only; every accepted comparison >1; median pooled ratio >1.10; every control in [0.95,1.05]', 'verdict': 'GAIN if aggregate CI upper <1 and no primary cell CI lower >1; LOSS if aggregate CI lower >1 or any cell CI lower >1.10; otherwise NEUTRAL. Neutral and loss park.'}
                harness = self.record / 'harness'
                harness.mkdir(exist_ok=True)
                names = ['lane.py', 'workloads.py', 'future_workloads.py', 'measure.c', 'build_pair.py']
                for name in names:
                    shutil.copyfile(ROOT / name, harness / name)
                plan['harness_sha256'] = {name: sha(harness / name) for name in names}
                plan['dependency_sha256'] = {str(p.relative_to(input_root)): sha(p) for p in input_root.rglob('*') if p.is_file()}
                plan['primary_cells'] = [c['name'] for c in cells if c['primary']]
                plan['stack_limit_bytes'] = resource.getrlimit(resource.RLIMIT_STACK)[0]
                save(self.record / 'plan.json', plan)
                print(self.item, 'PLAN FROZEN', 'duration range ns', min(durations), max(durations), flush=True)
                return
        raise RuntimeError('Qualification did not reach 50 ms in three attempts')

    def measure(self):
        plan = json.loads((self.record / 'plan.json').read_text())
        for path, digest in plan.get('dependency_sha256', {}).items():
            assert sha(self.record / 'inputs' / path) == digest
        for cell in plan['cells']:
            assert sha(cell['source']) == plan['input_sha256'][cell['name']]
        accepted = {c['name']: [] for c in plan['cells']}
        for cell in plan['cells']:
            count = 0
            for warmup in range(5):
                row = self.block(cell, warmup, 'warmup')
                count += int(row['accepted'])
                if count == 2:
                    break
            if count != 2:
                raise RuntimeError('Too few stable warmup blocks; no verdict')
        early = False
        for round_ in range(3):
            for cell in plan['cells']:
                count = 0
                for attempt in range(13):
                    row = self.block(cell, round_*16+attempt, f'round{round_+1}')
                    if row['accepted']:
                        accepted[cell['name']].append(row)
                        count += 1
                    if count == 10:
                        break
                if count != 10:
                    save(self.record / 'incomplete.json', {'reason': 'Too few stable blocks', 'round': round_+1, 'cell': cell['name'], 'accepted': accepted})
                    raise RuntimeError('Too few stable blocks; no verdict')
            ratios = [x['ratio'] for name, rows in accepted.items() if name in plan.get('primary_cells', accepted.keys()) for x in rows]
            controls = [c for rows in accepted.values() for x in rows for c in x['controls']]
            if round_ == 0 and all(x > 1 for x in ratios) and statistics.median(ratios) > 1.10 and all(.95 <= c <= 1.05 for c in controls):
                early = True
                save(self.record / 'early-stop.json', {'ratios': ratios, 'controls': controls, 'median_ratio': statistics.median(ratios), 'median_loss_percent': (statistics.median(ratios)-1)*100})
                break
        result = analyze(accepted, plan.get('primary_cells'))
        result['early_stop'] = early
        if early:
            result['verdict'] = 'LOSS'
        result['builds_verified_after'] = all(sha(self.builds[s]['binary']) == self.builds[s]['binary_sha256'] for s in ['A','B'])
        result['finished_utc'] = utc()
        save(self.record / 'result.json', result)
        print(json.dumps(result), flush=True)


def analyze(accepted, primary_names=None):
    if primary_names is None:
        primary_names = list(accepted)
    rng = random.Random(SEED)
    cells = {}
    distributions = []
    for name, rows in accepted.items():
        values = [math.log(r['ratio']) for r in rows]
        samples = [statistics.median(rng.choices(values, k=len(values))) for _ in range(BOOTSTRAPS)]
        if name in primary_names:
            distributions.append(samples)
        ordered = sorted(samples)
        cells[name] = {'blocks': len(rows), 'ratio': math.exp(statistics.median(values)), 'ci95': [math.exp(ordered[499]), math.exp(ordered[19499])], 'paired_ratios': [r['ratio'] for r in rows], 'controls': [r['controls'] for r in rows]}
    aggregate = sorted(math.exp(statistics.mean(d[i] for d in distributions)) for i in range(BOOTSTRAPS))
    point = math.exp(statistics.mean(math.log(c['ratio']) for name, c in cells.items() if name in primary_names))
    ci = [aggregate[499], aggregate[19499]]
    verdict = 'NEUTRAL'
    if ci[0] > 1 or any(c['ci95'][0] > 1.10 for name, c in cells.items() if name in primary_names):
        verdict = 'LOSS'
    elif ci[1] < 1 and all(c['ci95'][0] <= 1 for name, c in cells.items() if name in primary_names):
        verdict = 'GAIN'
    return {'verdict': verdict, 'ratio': point, 'ci95': ci, 'cells': cells, 'bootstrap_seed': SEED, 'bootstrap_resamples': BOOTSTRAPS}


def main():
    if sys.argv[1] == 'self-test':
        r = analyze({'x': [{'ratio': 2.0, 'controls': [1,1]}]*12})
        assert r['ratio'] == 2 and r['ci95'] == [2,2] and r['verdict'] == 'LOSS'
        print('paired bootstrap constant-ratio check passed')
        return
    operation, item = sys.argv[1:3]
    resource.setrlimit(resource.RLIMIT_STACK, (67108864, resource.getrlimit(resource.RLIMIT_STACK)[1]))
    with (CAMPAIGN / 'performance.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        check_owner()
        lane = Lane(item)
        try:
            getattr(lane, operation)()
        except BaseException as e:
            save(lane.record / ('stop-' + operation + '.json'), {'utc': utc(), 'cause': repr(e), 'owned_sample_processes': 0})
            raise


if __name__ == '__main__':
    main()
