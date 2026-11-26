"""CLI: valid=0, exceeded gate=1 with report, invalid=2 without report."""

import argparse
import json
import sys

from .core import InputError, MAX_SIZE, MAX_REPLICAS, analyze
from .input import load
from .report import render


def _limit(value):
    if not value.isascii() or not value.isdecimal() or len(value) > 22:
        raise argparse.ArgumentTypeError('limit must be a nonnegative decimal integer')
    number = int(value)
    if number > MAX_SIZE * MAX_REPLICAS:
        raise argparse.ArgumentTypeError('limit exceeds 2^70')
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description='Compare explicit replica-placement rings offline.')
    parser.add_argument('input', help='stable local UTF-8 JSON file')
    parser.add_argument('--json', action='store_true', help='emit schema-1 JSON')
    parser.add_argument('--max-hidden-slots', type=_limit)
    parser.add_argument('--max-added-copy-slots', type=_limit)
    args = parser.parse_args(argv)
    try:
        result = analyze(load(args.input))
    except InputError as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, sort_keys=True, indent=2) if args.json else render(result))
    totals = result['totals']
    exceeded = ((args.max_hidden_slots is not None and totals['hidden_membership_slots'] > args.max_hidden_slots)
                or (args.max_added_copy_slots is not None and totals['added_copy_slots'] > args.max_added_copy_slots))
    return int(exceeded)


if __name__ == '__main__':
    sys.exit(main())
