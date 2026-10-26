#!/usr/bin/env python3
"""Verify only R10. Exit 0 means both reported failures and both controls match."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--goose', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    evidence = root / 'docs/r2-verification/evidence/R10'
    fixture_dir = root / 'test/bug_hunt_r2/types_exprs'
    compiler = args.goose.resolve()
    compiler_hash = hashlib.sha256(compiler.read_bytes()).hexdigest()
    results = []
    for name, expected_exit in [
        ('pending_push_recheck', 1), ('typed_push_control', 0),
        ('pending_append_recheck', 1), ('typed_append_control', 0),
    ]:
        fixture = fixture_dir / (name + '.goose')
        argv = [str(compiler), str(fixture), '-O0']
        result = subprocess.run(argv, cwd=root, capture_output=True)
        (evidence / (name + '.stdout')).write_bytes(result.stdout)
        (evidence / (name + '.stderr')).write_bytes(result.stderr)
        (evidence / (name + '.exit')).write_text(str(result.returncode) + '\n')
        observed = result.stdout.decode()
        diagnostic = result.stderr.decode()
        matched = result.returncode == expected_exit
        if expected_exit:
            matched = matched and observed == '' and 'cannot assign to let x' in diagnostic
            matched = matched and f'{name}.goose:4:' in diagnostic
        else:
            matched = matched and observed == '[1]2\n' and 'typechecked ok:' in diagnostic and 'error:' not in diagnostic
        results.append({
            'case': name, 'argv': argv, 'cwd': str(root),
            'source': fixture.read_text(),
            'source_sha256': hashlib.sha256(fixture.read_bytes()).hexdigest(),
            'exit_status': result.returncode, 'stdout': observed, 'stderr': diagnostic,
            'required_behavior_output': '[1]2\n',
            'matches_R10_report': matched,
        })
        print(f'{name}: exit={result.returncode}; stdout={observed!r}; matches R10={matched}')
    stable = compiler_hash == hashlib.sha256(compiler.read_bytes()).hexdigest()
    record = {'compiler': str(compiler), 'compiler_sha256': compiler_hash,
              'compiler_hash_unchanged_after_cases': stable, 'cases': results}
    (evidence / 'results.json').write_text(json.dumps(record, indent=2) + '\n')
    return 0 if stable and all(r['matches_R10_report'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
