#!/usr/bin/env python3
"""Run only R2 and its controls; exit 0 means the R2 claim is confirmed."""
from pathlib import Path
import hashlib
import json
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / 'docs/r2-verification/evidence/R2'


def main():
    provenance = json.loads((EVIDENCE / 'provenance.json').read_text())
    binary = ROOT / 'build-r2-verify/goose'
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    assert digest == provenance['sha256']
    records = []
    cases = [
        ('struct_infer_recheck', 'test/bug_hunt_r2/types_exprs/struct_infer_recheck.goose', True),
        ('struct_explicit_type', 'test/bug_hunt_r2/types_exprs/struct_explicit_type.goose', False),
        ('inferred_bound_field', 'test/r2_verification/R2/inferred_bound_field.goose', False),
    ]
    for name, source, defect in cases:
        command = [str(binary), source, '-O0']
        result = subprocess.run(command, cwd=ROOT, capture_output=True)
        (EVIDENCE / (name + '.stdout')).write_bytes(result.stdout)
        (EVIDENCE / (name + '.stderr')).write_bytes(result.stderr)
        out = result.stdout.decode()
        err = result.stderr.decode()
        observed_claim = (result.returncode == 1 and out == '' and 'cannot assign to let x' in err
                          if defect else result.returncode == 0 and out == '12\n')
        record = {
            'name': name, 'command': command, 'shell_command': shlex.join(command),
            'cwd': str(ROOT), 'source': source,
            'source_sha256': hashlib.sha256((ROOT / source).read_bytes()).hexdigest(),
            'compiler_sha256': digest, 'expected_correct_exit': 0, 'expected_correct_stdout': '12\n',
            'exit': result.returncode, 'stdout': out, 'stderr': err,
            'stdout_log': name + '.stdout', 'stderr_log': name + '.stderr',
            'matches_R2_claim_or_control': observed_claim,
        }
        records.append(record)
        print(f'{name}: exit={result.returncode}; stdout={out!r}; claim/control={observed_claim}')
        if err:
            print(err, end='')
    (EVIDENCE / 'reproduction.json').write_text(json.dumps(records, indent=2) + '\n')
    assert hashlib.sha256(binary.read_bytes()).hexdigest() == digest
    product = ['CMakeLists.txt', 'cmake', 'src', 'third_party']
    subprocess.run(['git', 'diff', '--exit-code', provenance['baseline'], '--', *product], cwd=ROOT, check=True)
    assert not subprocess.check_output(['git', 'status', '--porcelain=v1', '--untracked-files=all', '--', *product], cwd=ROOT)
    for name, before in json.loads((EVIDENCE / 'source-sha256.json').read_text()).items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == before, name
    return 0 if all(record['matches_R2_claim_or_control'] for record in records) else 1


if __name__ == '__main__':
    sys.exit(main())
