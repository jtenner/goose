#!/usr/bin/env python3
"""Check one qualified completion and one explicitly qualified completion."""
import argparse
import json
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--goose', required=True, type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
fixture = root / 'test' / 'lsp' / 'complete.goose'
uri = fixture.as_uri()
process = subprocess.Popen(
    [str(args.goose.resolve()), 'lsp', '--stdlib', str(root / 'stdlib')],
    cwd=fixture.parent, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
)


def send(method, params, request_id=None):
    message = {'jsonrpc': '2.0', 'method': method, 'params': params}
    if request_id is not None:
        message['id'] = request_id
    payload = json.dumps(message).encode()
    process.stdin.write(b'Content-Length: %d\r\n\r\n' % len(payload) + payload)
    process.stdin.flush()


def reply(request_id):
    while True:
        headers = {}
        while True:
            line = process.stdout.readline()
            if not line:
                raise RuntimeError('Language server closed its output')
            if not line.strip():
                break
            key, value = line.decode().split(':', 1)
            headers[key.lower()] = value.strip()
        message = json.loads(process.stdout.read(int(headers['content-length'])))
        if message.get('id') == request_id:
            if 'error' in message:
                raise RuntimeError(message['error'])
            return message.get('result')


failed = False
try:
    send('initialize', {'processId': None, 'rootUri': fixture.parent.as_uri(),
                       'capabilities': {}}, 1)
    reply(1)
    send('initialized', {})
    send('textDocument/didOpen', {'textDocument': {
        'uri': uri, 'languageId': 'goose', 'version': 1,
        'text': fixture.read_text(),
    }})
    for request_id, line, character, label in (
        (2, 32, 8, 'helper::twice'),
        (3, 35, 20, 'twice'),
    ):
        send('textDocument/completion', {
            'textDocument': {'uri': uri},
            'position': {'line': line, 'character': character},
        }, request_id)
        result = reply(request_id)
        item = next(item for item in result['items'] if item['label'] == label)
        actual = item.get('textEdit', {}).get('newText', item.get('insertText', item['label']))
        ok = actual == label
        print(f'label={label!r}; expected insertion={label!r}; actual={actual!r}; {"PASS" if ok else "FAIL"}')
        failed |= not ok
    send('shutdown', {}, 4)
    reply(4)
    send('exit', {})
    process.stdin.close()
    code = process.wait()
    if code != 0:
        raise RuntimeError(f'Language server exit {code}')
finally:
    if process.poll() is None:
        process.kill()
        process.wait()
    process.stdout.close()
    process.stderr.close()
raise SystemExit(1 if failed else 0)
