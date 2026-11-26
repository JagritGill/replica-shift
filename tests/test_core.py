import copy
import itertools
import json
from pathlib import Path
import random
import unittest

from replica_shift import InputError, analyze

ROOT = Path(__file__).resolve().parents[1]


def fixture(name):
    return json.loads((ROOT / 'examples' / (name + '.json')).read_text())


def walk(ring, coordinate, size, factor):
    # Independent point oracle: rank each token by modular distance, no cuts,
    # successor binary search or production placement function.
    ordered = sorted(ring, key=lambda token: (token['at'] - coordinate) % size)
    answer = []
    for token in ordered:
        if token['node'] not in answer:
            answer.append(token['node'])
    return answer[:factor]


class CoreTests(unittest.TestCase):
    def compare_points(self, data):
        result = analyze(data)
        intervals = result['intervals']
        self.assertEqual(intervals[0]['start'], 0)
        self.assertEqual(intervals[-1]['stop'], data['size'])
        for left, right in zip(intervals, intervals[1:]):
            self.assertEqual(left['stop'], right['start'])
            self.assertNotEqual((left['before'], left['after']), (right['before'], right['after']))
        self.assertLessEqual(len(intervals), len(data['before']) + len(data['after']) + 1)
        counts = {key: 0 for key in result['totals']}
        expected_nodes = {entry['node']: {key: 0 for key in entry if key != 'node'} for entry in result['nodes']}
        for coordinate in range(data['size']):
            old = walk(data['before'], coordinate, data['size'], data['replicas'])
            new = walk(data['after'], coordinate, data['size'], data['replicas'])
            interval = next(item for item in intervals if item['start'] <= coordinate < item['stop'])
            self.assertEqual(interval['before'], old)
            self.assertEqual(interval['after'], new)
            self.assertEqual(interval['slots'], interval['stop'] - interval['start'])
            self.assertEqual(interval['added'], sorted(node for node in new if node not in old))
            self.assertEqual(interval['removed'], sorted(node for node in old if node not in new))
            primary = old[:1] != new[:1]
            members = sorted(old) != sorted(new)
            flags = {'primary_changed': primary, 'membership_changed': members,
                     'hidden_membership': members and not primary,
                     'order_only': old != new and not members,
                     'no_retained_copy': bool(old) and all(node not in new for node in old)}
            for key, value in flags.items():
                self.assertEqual(interval[key], value)
                counts[key + '_slots'] += value
            counts['under_replicated_before_slots'] += len(old) < data['replicas']
            counts['under_replicated_after_slots'] += len(new) < data['replicas']
            counts['added_copy_slots'] += sum(node not in old for node in new)
            counts['removed_copy_slots'] += sum(node not in new for node in old)
            counts['retained_copy_slots'] += sum(node in new for node in old)
            for node, values in expected_nodes.items():
                values['before_copy_slots'] += node in old
                values['after_copy_slots'] += node in new
                values['added_copy_slots'] += node in new and node not in old
                values['removed_copy_slots'] += node in old and node not in new
        self.assertEqual(result['totals'], counts)
        self.assertEqual(result['nodes'], [dict(node=node, **counts) for node, counts in sorted(expected_nodes.items())])
        for entry in result['nodes']:
            self.assertEqual(entry['before_copy_slots'] + entry['added_copy_slots'],
                             entry['after_copy_slots'] + entry['removed_copy_slots'])
        return result

    def test_exhaustive_small_rings(self):
        models = coordinates = 0
        for size in range(1, 4):
            rings = [[{'at': at, 'node': node} for at, node in enumerate(labels) if node]
                     for labels in itertools.product([None, 'A', 'B'], repeat=size)]
            for old, new in itertools.product(rings, repeat=2):
                for factor in [1, 2, 3]:
                    self.compare_points(dict(size=size, replicas=factor, before=old, after=new))
                    models += 1
                    coordinates += size
        self.assertEqual((models, coordinates), (2457, 7074))

    def test_seeded_point_comparisons(self):
        rng = random.Random(261126)
        for _ in range(300):
            size = rng.randint(1, 40)
            rings = [[{'at': at, 'node': rng.choice('ABCDE')}
                      for at in rng.sample(range(size), rng.randint(0, min(size, 12)))] for _ in range(2)]
            self.compare_points(dict(size=size, replicas=rng.randint(1, 6), before=rings[0], after=rings[1]))

    def test_demo_hidden_membership(self):
        result = self.compare_points(fixture('add-node'))
        for key, value in [('primary_changed_slots', 2), ('membership_changed_slots', 6),
                           ('hidden_membership_slots', 4), ('added_copy_slots', 6),
                           ('removed_copy_slots', 6), ('order_only_slots', 0)]:
            self.assertEqual(result['totals'][key], value)
        self.assertEqual(result['intervals'][0]['before'], ['A', 'B'])
        self.assertEqual(result['intervals'][0]['after'], ['A', 'X'])

    def test_order_only_is_not_copy_movement(self):
        result = self.compare_points(fixture('order-only'))
        t = result['totals']
        self.assertEqual(t['order_only_slots'], 8)
        self.assertEqual(t['primary_changed_slots'], 8)
        self.assertEqual(t['membership_changed_slots'], 0)
        self.assertEqual(t['added_copy_slots'], 0)

    def test_distinct_nodes_and_shortfall(self):
        result = self.compare_points(fixture('shortfall'))
        self.assertEqual(result['before_distinct_nodes'], 2)
        self.assertEqual(result['after_distinct_nodes'], 1)
        self.assertEqual(result['totals']['under_replicated_after_slots'], 8)
        self.assertEqual(result['totals']['removed_copy_slots'], 8)

    def test_empty_and_disjoint(self):
        for old, new in [([], []), ([{'at': 0, 'node': 'A'}], []),
                         ([], [{'at': 0, 'node': 'A'}]),
                         ([{'at': 0, 'node': 'A'}], [{'at': 0, 'node': 'B'}])]:
            result = self.compare_points(dict(size=4, replicas=2, before=old, after=new))
            self.assertEqual(result['totals']['no_retained_copy_slots'], 4 if old else 0)

    def test_exact_token_boundary_and_wrap(self):
        data = dict(size=8, replicas=1, before=[{'at': 0, 'node': 'A'}, {'at': 7, 'node': 'B'}], after=[])
        result = self.compare_points(data)
        self.assertEqual([(i['start'], i['stop'], i['before']) for i in result['intervals']],
                         [(0, 1, ['A']), (1, 8, ['B'])])
        data['before'][1]['at'] = 5
        result = self.compare_points(data)
        self.assertEqual(result['intervals'][-1]['before'], ['A'])

    def test_huge_domain_is_not_enumerated(self):
        size = 1 << 64
        data = dict(size=size, replicas=64, before=[{'at': size - 1, 'node': 'A'}], after=[])
        result = analyze(data)
        self.assertEqual(len(result['intervals']), 1)
        self.assertEqual(result['totals']['removed_copy_slots'], size)
        self.assertEqual(result['totals']['no_retained_copy_slots'], size)
        empty = analyze(fixture('empty'))
        self.assertEqual(empty['totals']['under_replicated_after_slots'], size)

    def test_maximum_token_and_replica_counts(self):
        ring = [{'at': i * 2, 'node': f'N{i}'} for i in range(64)]
        result = analyze(dict(size=128, replicas=64, before=ring, after=list(reversed(ring))))
        self.assertEqual(result['totals']['retained_copy_slots'], 8192)
        self.assertEqual(result['totals']['membership_changed_slots'], 0)
        self.assertEqual(len(result['nodes']), 64)

    def test_permutation_and_input_preservation(self):
        original = fixture('add-node')
        saved = copy.deepcopy(original)
        result = analyze(original)
        self.assertEqual(original, saved)
        original['before'].reverse()
        original['after'].reverse()
        self.assertEqual(analyze(original), result)

    def test_invalid_schema_and_values(self):
        good = fixture('add-node')
        invalid = [None, [], {}, dict(good, extra=0), dict(good, size=True), dict(good, size=0),
                   dict(good, size=(1 << 64) + 1), dict(good, replicas=0), dict(good, replicas=65),
                   dict(good, replicas=2.0), dict(good, before={}), dict(good, before=[{}]),
                   dict(good, before=[{'at': 1, 'node': 'A'}] * 2),
                   dict(good, before=[{'at': 16, 'node': 'A'}]),
                   dict(good, before=[{'at': True, 'node': 'A'}]),
                   dict(good, before=[{'at': 1, 'node': 'A', 'rack': 'x'}]),
                   dict(good, before=[{'at': 1, 'node': node} for node in 'A' * 65])]
        invalid += [dict(good, before=[{'at': 1, 'node': node}]) for node in ['', 'a/b', 'é', 'A\n', 'a' * 33, 1, None]]
        for data in invalid:
            with self.subTest(data=data), self.assertRaises(InputError):
                analyze(data)


if __name__ == '__main__':
    unittest.main()
