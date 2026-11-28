# SPDX-License-Identifier: Apache-2.0
"""Fail-closed acceptance gate for functionality and v0.1 release evidence."""
import argparse
import json
from pathlib import Path


def evaluate(ledger, feature):
    criteria = ledger['criteria']
    required = ledger['features'][feature]
    if not required or len(required) != len(set(required)):
        raise ValueError('feature requires explicit distinct acceptance criteria')
    blocked = []
    for name in required:
        item = criteria[name]
        evidence = item.get('evidence')
        if item['result'] != 'passed' or not isinstance(evidence, str) or not evidence.strip():
            blocked.append(name)
    return {'feature': feature, 'accepted': not blocked, 'unmet': blocked}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--feature', default='v0.1')
    parser.add_argument('--ledger', type=Path, default=Path('docs/phase-2/gates.json'))
    args = parser.parse_args()
    try:
        result = evaluate(json.loads(args.ledger.read_text()), args.feature)
    except (KeyError, ValueError, TypeError):
        result = {'feature': args.feature, 'accepted': False, 'unmet': ['invalid-or-unknown-gate']}
    print(json.dumps(result))
    return 0 if result['accepted'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
