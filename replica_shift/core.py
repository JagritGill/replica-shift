"""Partition a finite coordinate domain at successor changes, without sampling."""

from bisect import bisect_left
import re

MAX_SIZE = 1 << 64
MAX_TOKENS = 64
MAX_REPLICAS = 64
NODE = re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,31}', re.ASCII)


class InputError(ValueError):
    """Unsupported or malformed model input."""


def _integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise InputError(f'{label} must be an integer in [{low},{high}]')
    return value


def _ring(value, size, label):
    if type(value) is not list or len(value) > MAX_TOKENS:
        raise InputError(f'{label} must be a list of at most {MAX_TOKENS} tokens')
    ring, positions = [], set()
    for entry in value:
        if type(entry) is not dict or set(entry) != {'at', 'node'}:
            raise InputError(f'{label} tokens require exactly at and node')
        at = _integer(entry['at'], 0, size - 1, 'token at')
        node = entry['node']
        if type(node) is not str or NODE.fullmatch(node) is None:
            raise InputError('node must match [A-Za-z][A-Za-z0-9_-]{0,31}')
        if at in positions:
            raise InputError(f'{label} contains a duplicate token position')
        positions.add(at)
        ring.append((at, node))
    return sorted(ring)


def _placement(ring, positions, coordinate, replicas):
    if not ring:
        return []
    start = bisect_left(positions, coordinate) % len(ring)
    selected, seen = [], set()
    for offset in range(len(ring)):
        node = ring[(start + offset) % len(ring)][1]
        if node not in seen:
            selected.append(node)
            seen.add(node)
            if len(selected) == replicas:
                break
    return selected


def analyze(document):
    """Return schema-1 totals and complete intervals; never mutate document."""
    if type(document) is not dict or set(document) != {'size', 'replicas', 'before', 'after'}:
        raise InputError('document requires exactly size, replicas, before and after')
    size = _integer(document['size'], 1, MAX_SIZE, 'size')
    replicas = _integer(document['replicas'], 1, MAX_REPLICAS, 'replicas')
    before = _ring(document['before'], size, 'before')
    after = _ring(document['after'], size, 'after')
    old_positions = [at for at, _ in before]
    new_positions = [at for at, _ in after]
    # The token itself still belongs to its successor. Only token+1 is a cut.
    cuts = sorted({0, size, *(at + 1 for at, _ in before + after)})
    intervals = []
    for start, stop in zip(cuts, cuts[1:]):
        old = _placement(before, old_positions, start, replicas)
        new = _placement(after, new_positions, start, replicas)
        if intervals and intervals[-1]['before'] == old and intervals[-1]['after'] == new:
            intervals[-1]['stop'] = stop
            intervals[-1]['slots'] += stop - start
            continue
        old_set, new_set = set(old), set(new)
        primary_changed = (old[0] if old else None) != (new[0] if new else None)
        membership_changed = old_set != new_set
        intervals.append({
            'start': start, 'stop': stop, 'slots': stop - start,
            'before': old, 'after': new,
            'added': sorted(new_set - old_set), 'removed': sorted(old_set - new_set),
            'primary_changed': primary_changed,
            'membership_changed': membership_changed,
            'hidden_membership': membership_changed and not primary_changed,
            'order_only': old != new and not membership_changed,
            'no_retained_copy': bool(old) and not (old_set & new_set),
        })
    totals = {name: 0 for name in (
        'primary_changed_slots', 'membership_changed_slots', 'hidden_membership_slots',
        'order_only_slots', 'no_retained_copy_slots', 'under_replicated_before_slots',
        'under_replicated_after_slots', 'added_copy_slots', 'removed_copy_slots',
        'retained_copy_slots')}
    nodes = {node: {'node': node, 'before_copy_slots': 0, 'after_copy_slots': 0,
                    'added_copy_slots': 0, 'removed_copy_slots': 0}
             for node in sorted({node for _, node in before + after})}
    for interval in intervals:
        weight = interval['slots']
        for flag in ('primary_changed', 'membership_changed', 'hidden_membership',
                     'order_only', 'no_retained_copy'):
            totals[flag + '_slots'] += weight * interval[flag]
        for side in ('before', 'after'):
            owners = interval[side]
            totals['under_replicated_' + side + '_slots'] += weight * (len(owners) < replicas)
            for node in owners:
                nodes[node][side + '_copy_slots'] += weight
        for change in ('added', 'removed'):
            totals[change + '_copy_slots'] += weight * len(interval[change])
            for node in interval[change]:
                nodes[node][change + '_copy_slots'] += weight
        totals['retained_copy_slots'] += weight * len(set(interval['before']) & set(interval['after']))
    return {'schema_version': 1, 'size': size, 'replicas': replicas,
            'before_distinct_nodes': len({node for _, node in before}),
            'after_distinct_nodes': len({node for _, node in after}),
            'totals': totals, 'nodes': list(nodes.values()), 'intervals': intervals}
