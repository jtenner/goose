"""Run the R2 regression and controls, retaining exact child results."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
root = Path(__file__).resolve().parents[4]
ev = Path(__file__).resolve().parent
phase = sys.argv[1]
exe = root / 'build-r2-fix/goose'
cases = [
    ('original-repro', ev / 'original-repro.goose', '12\n', None),
    ('original-explicit', ev / 'original-explicit.goose', '12\n', None),
    ('flow', root / 'test/typing/struct_infer_flow.goose', (root / 'test/expected/struct_infer_flow.out').read_text(), None),
    ('reassign', root / 'test/errors_tc/struct_infer_flow_reassign.goose', None, '    x = 3;'),
    ('double', root / 'test/errors_tc/struct_infer_flow_double.goose', None, None),
    ('uninit', root / 'test/errors_tc/struct_infer_flow_uninit.goose', None, None),
    ('default-control', root / 'test/typing/struct_literal_default_inference.goose', (root / 'test/expected/struct_literal_default_inference.out').read_text(), None),
]
results = []
for level in ('0', '2'):
    for name, path, output, errorline in cases:
        command = [str(exe), str(path.relative_to(root)), '-O' + level]
        p = subprocess.run(command, cwd=root, capture_output=True, text=True)
        label = f'{phase}-{name}-O{level}'
        (ev / (label + '.stdout')).write_text(p.stdout)
        (ev / (label + '.stderr')).write_text(p.stderr)
        expected_error = next((l.removeprefix('// error: ') for l in path.read_text().splitlines() if l.startswith('// error: ')), None)
        passed = (p.returncode == 0 and p.stdout == output) if output is not None else (p.returncode == 1 and expected_error in p.stderr and (errorline is None or errorline in p.stderr))
        results.append(dict(name=name, level=level, command=command, exit=p.returncode,
                            stdout=p.stdout, stderr=p.stderr, expected_stdout=output,
                            expected_error=expected_error, expected_errorline=errorline, passed=passed,
                            source_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        print(label, 'PASS' if passed else 'FAIL', 'exit', p.returncode)
record = {'compiler_sha256': hashlib.sha256(exe.read_bytes()).hexdigest(), 'results': results,
          'passed': sum(r['passed'] for r in results), 'failed': sum(not r['passed'] for r in results)}
(ev / (phase + '-cases.json')).write_text(json.dumps(record, indent=2) + '\n')
sys.exit(bool(record['failed']))
