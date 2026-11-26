# replica-shift

**A primary can stay put while its backups change.** Compare two explicit token
rings and count that hidden replica churn across the entire integer coordinate
space. No sampled keys, hash generation, cluster connection or data movement.

Useful when reviewing a ring-placement change or explaining replication in an
interview. Python 3.13/3.15 standard library only; no installation required.
This is a declared placement model, not a production database compatibility tool.

## Run the example

From this repository:

```sh
python3 -B -m replica_shift examples/add-node.json
```

Exact output:

```text
replica-shift: size=16 replicas=2
primary changed=2; membership changed=6; hidden membership=4
order-only=0; added copy-slots=6; removed copy-slots=6
under-replicated before=0; after=0; no retained copy=0
[0,4): A,B -> A,X; added=X; removed=B
[4,6): B,C -> X,B; added=X; removed=C
[6,8): B,C -> B,C; added=-; removed=-
[8,12): C,D -> C,D; added=-; removed=-
[12,16): D,A -> D,A; added=-; removed=-
Coordinate counts only; not observed records, bytes or a migration plan.
```

Adding X at token 5 changes the primary of coordinates 4 and 5. Coordinates 0..3
still have primary A, but replace backup B with X. A primary-only comparison misses
four of the six membership changes. The report shows proposed placement, not
whether any copy actually exists or is healthy.

```sh
python3 -B -m replica_shift examples/add-node.json --json --max-hidden-slots 4 --max-added-copy-slots 6
python3 -B -m replica_shift examples/add-node.json --max-hidden-slots 3
python3 -B -m replica_shift examples/add-node.json --max-added-copy-slots 5
python3 -B -m replica_shift examples/order-only.json --json
python3 -B -m replica_shift examples/shortfall.json
python3 -B -m replica_shift examples/empty.json
```

Commands two and three intentionally exit **1**. The rest exit **0**. Order-only
swaps primaries but retains the same replica set: no added or removed copy-slots.
Shortfall shows that two virtual tokens owned by A are still only one physical
copy. Empty covers a 2^64 domain without iterating its coordinates.

## Explicit policy and inputs

The input has exactly `size`, `replicas`, `before`, `after`. For example:

```json
{"size":8,"replicas":2,"before":[{"at":3,"node":"A"},{"at":7,"node":"B"}],"after":[{"at":3,"node":"B"},{"at":7,"node":"A"}]}
```

- Coordinates are integers **0 <= x < size**, with size in 1..2^64.
- Requested replicas is an integer in 1..64, shared by both snapshots.
- Each ring has 0..64 tokens, each with exactly integer `at` in [0,size) and
  `node` matching ASCII `[A-Za-z][A-Za-z0-9_-]{0,31}`. Node IDs are case-sensitive.
- Positions within a ring must be unique. Many positions may name the same node.
  Input token order does not matter; the same position may change owner between
  snapshots. Unknown fields, booleans, floats and malformed values are rejected.
- Starting at the **first token >= x**, wrap clockwise, collecting distinct node
  IDs until the requested count or all tokens are exhausted. The first collected
  node is the model's primary. A token at x includes x; boundaries are not shifted.
- Empty ring: no primary, no copies. Insufficient distinct nodes: return the
  shorter list and report under-replication, without inventing placements.

The CLI reads one stable trusted local regular UTF-8 JSON file of at most 65,536
bytes. Duplicate object keys, BOM, non-finite JSON and final symlinks are rejected
on tested Mac/Linux systems. No stdin/URL input. This is not an atomic snapshot of
an adversarially changing filesystem. Node IDs and topology are exposed in output,
not anonymized; use synthetic/public-safe inputs before sharing a report.

## API and report semantics

```python
from replica_shift import analyze, InputError

model = {"size": 8, "replicas": 2,
         "before": [{"at": 3, "node": "A"}, {"at": 7, "node": "B"}],
         "after": [{"at": 3, "node": "B"}, {"at": 7, "node": "A"}]}
report = analyze(model)
assert report["totals"]["order_only_slots"] == 8
assert report["totals"]["added_copy_slots"] == 0
```

`analyze` does not mutate input; unsupported models raise `InputError`. API bounds
match the model bounds above, without a file-byte limit. JSON schema version 1:

| Field | Meaning |
| --- | --- |
| `primary_changed_slots` | Coordinates whose first owner differs, including transitions to/from no owner |
| `membership_changed_slots` | Coordinates with a changed unordered replica set |
| `hidden_membership_slots` | Membership changed but primary stayed identical |
| `order_only_slots` | Ordered lists differ while unordered sets are equal |
| `no_retained_copy_slots` | A nonempty before list has no node in common with after, including an emptied ring |
| `under_replicated_before_slots`, `under_replicated_after_slots` | Coordinates with fewer distinct owners than requested |
| `added_copy_slots`, `removed_copy_slots`, `retained_copy_slots` | Sum of added/removed/shared owners per coordinate |

These counters can overlap; primary and order-only changes are not disjoint.
They count coordinates or coordinate-owner pairs, **not actual keys, bytes,
network transfers, failures or outages**. A fraction of the domain is only an
expected fraction of data under an additional uniform-distribution assumption.
No health, freshness, transfer source, transfer order or live migration is inferred.

`nodes` gives per-node before/after/added/removed copy-slot totals, sorted by ID.
`intervals` covers the domain completely using `[start,stop)` with ordered before/
after lists, added/removed IDs, flags and integer widths. Adjacent equal list pairs
merge; the domain seam stays at zero. No evidence is truncated or randomly sampled.
Use exact-integer JSON tooling: values can exceed JavaScript's safe integer range.

Gates are inclusive: `--max-hidden-slots` and `--max-added-copy-slots` accept
nonnegative decimal integers up to 2^70. When both are supplied, both must pass.
Exit **0** means valid/pass, **1** means exceeded gate with the full report,
**2** means invalid input/arguments with stderr and no stdout report. Invalid input
is not silently interpreted as an empty ring.

## Verification and limits

```sh
python3 -B -m unittest discover -s tests -v
python3 -B scripts/check_examples.py
python3 -B scripts/check_release.py
git diff --check
```

Tests compare every coordinate of 2,457 exhaustive models (7,074 coordinate
comparisons), plus 300 seeded ring pairs, to an independent modular-distance
oracle. They cover exact token boundaries, wrap, duplicates of physical owners,
empty/insufficient rings, order-only changes, huge domains and actual CLI failures.
Release negative controls and eight CLI example runs supplement model checks.
CI uses pinned actions on standard hosted Python 3.13/3.15 runners. No static
checker/full linter configured; syntax parsing is not type checking.

No hash functions, token generators, weighted traffic, racks/zones, quorum logic,
sloppy placement, failure detectors, storage, real topology import or SDK execution.
An unchanged placement does not prove unchanged contents or safe deployment.
See [architecture](docs/architecture.md), [research](docs/related-work.md),
[agent guidance](AGENTS.md), [NOTICE](NOTICE.md) and [MIT license](LICENSE).
Independently implemented with Codex assistance; no global novelty claim.
Machine-specific verification evidence stays outside the public release.
