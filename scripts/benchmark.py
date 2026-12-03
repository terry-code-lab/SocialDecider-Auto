"""Evaluate a choice-task JSONL dataset against a native System One endpoint.

Sends only request_json. Saves one prediction per source case, even on errors.
Single-question view is actual separate inference, regrouped into source cases.
No retries, truncation, reference-label leakage or outcome-based filtering.
"""
import argparse
import hashlib
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def labels_from_response(request, response):
    answers = response.get('answers')
    if not isinstance(answers, dict) or set(answers) != set(request['questions']):
        raise ValueError('Response question coverage differs from request')
    labels = {}
    for qid, spec in request['questions'].items():
        answer = answers[qid]
        options = list(spec['criteria'])
        probabilities = answer.get('probabilities')
        if answer.get('type') != 'choice' or not isinstance(probabilities, dict) or set(probabilities) != set(options):
            raise ValueError('Response type or option coverage differs from request')
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 <= v <= 1 for v in probabilities.values()):
            raise ValueError('Invalid probability')
        if abs(sum(probabilities.values()) - 1) > 1e-4:
            raise ValueError('Probabilities do not sum to one')
        # Original option order resolves exact ties, matching the benchmark adapter.
        labels[qid] = max(options, key=probabilities.get)
    return labels


def post(opener, endpoint, payload, timeout):
    headers = {'Content-Type': 'application/json'}
    if os.environ.get('SOCIALDECIDER_API_KEY'):
        headers['Authorization'] = 'Bearer ' + os.environ['SOCIALDECIDER_API_KEY']
    req = urllib.request.Request(endpoint, data=json.dumps(payload, ensure_ascii=False).encode(), headers=headers)
    with opener.open(req, timeout=timeout) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test', required=True, type=Path)
    parser.add_argument('--endpoint', default='http://127.0.0.1:8000/v1/systemone')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--view', choices=['joint', 'single'], default='joint')
    parser.add_argument('--timeout', type=float, default=300)
    args = parser.parse_args()
    with args.test.open(encoding='utf-8') as source:
        rows = [json.loads(line) for line in source if line.strip()]
    if not rows or len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Dataset must be nonempty with unique IDs')
    for row in rows:
        request = json.loads(row['request_json'])
        if not isinstance(request.get('questions'), dict) or not request['questions']:
            raise ValueError('Expected named questions')
        if any(spec.get('type') != 'choice' or not isinstance(spec.get('criteria'), dict) or not spec['criteria'] for spec in request['questions'].values()):
            raise ValueError('This benchmark client supports choice-task datasets only')
    run_path = args.output.with_suffix('.run.json')
    if args.output.exists() or run_path.exists():
        raise FileExistsError('Choose new output paths; existing results are never overwritten')
    # Local service access should not inherit HTTP proxy settings.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    failures = []
    attempts = 0
    started = time.monotonic()
    with args.output.open('x') as output:
        for index, row in enumerate(rows, 1):
            request = json.loads(row['request_json'])
            payloads = [request] if args.view == 'joint' else [dict(request, questions={qid: spec}) for qid, spec in request['questions'].items()]
            labels = {}
            for payload in payloads:
                attempts += 1
                try:
                    response = post(opener, args.endpoint, payload, args.timeout)
                    labels.update(labels_from_response(payload, response))
                except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, TypeError) as exc:
                    # Do not log response bodies, source text, or credentials.
                    failures.append({'id': row['id'], 'questions': list(payload['questions']), 'error_type': type(exc).__name__})
            output.write(json.dumps({'id': row['id'], 'labels': labels}, ensure_ascii=False) + '\n')
            output.flush()
            if index % 100 == 0:
                print(f'{index}/{len(rows)} cases; {len(failures)} failed requests', file=sys.stderr)
    record = {'cases': len(rows), 'requests': attempts, 'view': args.view, 'failures': failures,
              'test_sha256': hashlib.sha256(args.test.read_bytes()).hexdigest(),
              'predictions_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
              'elapsed_seconds': time.monotonic() - started,
              'note': 'Single client; timing is not comparable to published throughput. Failed/missing decisions count as incorrect in scoring.'}
    run_path.write_text(json.dumps(record, indent=2) + '\n')
    print(f'Saved {len(rows)} cases to {args.output}; failed requests: {len(failures)}')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
