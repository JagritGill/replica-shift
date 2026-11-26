# Working on replica-shift

Read [README](README.md), [architecture](docs/architecture.md) and
[related work](docs/related-work.md). This is an offline two-token-ring placement
audit, not a cluster client, rebalancer or transfer planner. Standard library only.

`replica_shift/core.py`: bounded validation, distinct clockwise placement, exact
interval comparison and accounting. `input.py`: strict bounded JSON file loading.
`report.py`/`__main__.py`: deterministic text/JSON and gates. `tests/`: independent
coordinate oracle, real CLI and release guards. `scripts/`: release/example checks.

Release commands from this folder; record actual results at handoff:

```sh
python3 -B -m replica_shift examples/add-node.json
python3 -B -m replica_shift examples/add-node.json --json --max-hidden-slots 4
python3 -B -m replica_shift examples/add-node.json --max-hidden-slots 3
python3 -B -m unittest discover -s tests -v
python3 -B scripts/check_examples.py
python3 -B scripts/check_release.py
git diff --check
```

Third command deliberately exits 1. Valid/pass is 0; exceeded gate 1 with report;
invalid input/arguments 2 without stdout report. No static checker/full linter
configured; syntax parsing is not type checking. No install needed.

Invariants: integer coordinates [0,size), first token >= coordinate with wrap;
skip duplicate physical owners while walking. Requested replicas are not silently
claimed when too few nodes exist. Token t changes placement only at t+1. Intervals
cover the whole domain exactly, never sampled. Membership is a set; order-only
changes add/remove no copies. Counts are coordinate-slots, not bytes or records.
Input order must not affect results; do not mutate inputs. Empty rings are explicit.

Keep the brute-force coordinate oracle independent of production successor search
and interval partitioning. Test boundaries and actual exit/output for changes.
Register release files explicitly. Preserve owner edits; inspect status first.
No private topology, credentials, network integration, live engines, hardware,
CodeRabbit, external reviewers, paid services or automatic migration. Handoff
exact commit/checks/unrun limits. Publication authority comes from the task.
