"""Offline benchmark scoring. No inference, API calls or publication.
Predictions JSONL: {"id": "sda_...", "labels": {"question_id": "candidate_key"}}
"""
import argparse
import collections
import json
from pathlib import Path


def read_rows(path):
    with Path(path).open() as f:
        return [json.loads(line) for line in f if line.strip()]


def score(rows, predictions):
    expected_ids = {r['id'] for r in rows}
    if len(expected_ids) != len(rows):
        raise ValueError('Duplicate dataset IDs')
    pred = {}
    for r in predictions:
        if r['id'] in pred or r['id'] not in expected_ids:
            raise ValueError('Duplicate or unknown prediction ID: ' + r['id'])
        if not isinstance(r.get('labels'), dict):
            raise ValueError('labels must be an object')
        pred[r['id']] = r['labels']
    tasks = collections.defaultdict(lambda: {'support': 0, 'correct': 0, 'valid': 0, 'schemas': {}})
    exact = 0
    extra_cases = 0
    for r in rows:
        request = json.loads(r['request_json'])
        gold = json.loads(r['reference_labels_json'])
        labels = pred.get(r['id'], {})
        extra = bool(set(labels) - set(gold))
        extra_cases += extra
        exact += not extra and set(labels) == set(gold) and labels == gold
        for q, target in gold.items():
            options = list(request['questions'][q]['criteria'])
            value = labels.get(q)
            valid = isinstance(value, str) and value in options and not extra
            correct = valid and value == target
            task = tasks[q]
            task['support'] += 1
            task['valid'] += valid
            task['correct'] += correct
            # Classes are pooled only within the same task and exact option-key schema.
            key = json.dumps(sorted(options), ensure_ascii=False)
            schema = task['schemas'].setdefault(key, {'support': 0, 'tp': collections.Counter(), 'fp': collections.Counter(), 'fn': collections.Counter()})
            schema['support'] += 1
            if correct:
                schema['tp'][target] += 1
            else:
                schema['fn'][target] += 1
                if valid:
                    schema['fp'][value] += 1
    out_tasks = {}
    schema_f1s = []
    for q, t in tasks.items():
        schemas = []
        for key, s in t['schemas'].items():
            class_f1 = {}
            for c in json.loads(key):
                denominator = 2*s['tp'][c] + s['fp'][c] + s['fn'][c]
                class_f1[c] = 2*s['tp'][c]/denominator if denominator else 0.0
            f1 = sum(class_f1.values())/len(class_f1)
            schema_f1s.append(f1)
            schemas.append({'support': s['support'], 'macro_f1': f1, 'class_f1': class_f1})
        out_tasks[q] = {'support': t['support'], 'correct': t['correct'], 'valid': t['valid'],
                        'accuracy': t['correct']/t['support'], 'schema_macro_f1': sum(s['macro_f1'] for s in schemas)/len(schemas), 'schemas': schemas}
    total = sum(t['support'] for t in tasks.values())
    return {'cases': len(rows), 'decisions': total, 'prediction_cases': len(pred),
            'extra_question_cases': extra_cases, 'valid_decisions': sum(t['valid'] for t in tasks.values()),
            'decision_accuracy': sum(t['correct'] for t in tasks.values())/total if total else None,
            'case_exact_match': exact/len(rows) if rows else None,
            'unweighted_schema_macro_f1': sum(schema_f1s)/len(schema_f1s) if schema_f1s else None,
            'tasks': out_tasks,
            'metric_note': 'Fractions 0..1. Macro-F1 averages all allowed classes (absent classes get zero), then schemas equally. Missing/invalid predictions fail; extra question keys invalidate the case and its decisions. Schema groups use task ID plus sorted option keys, not policy text.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--test', type=Path, default=Path(__file__).parent/'test.jsonl')
    p.add_argument('--predictions', required=True, type=Path)
    p.add_argument('--output', type=Path)
    args = p.parse_args()
    result = score(read_rows(args.test), read_rows(args.predictions))
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        args.output.write_text(text)
    else:
        print(text)

if __name__ == '__main__':
    main()
