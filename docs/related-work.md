# Related work and implementation provenance

Research date: November 26, 2026, before implementation. Searches included
`consistent hashing virtual nodes replica placement visualization simulator ring replicas movement`,
`github consistent hash ring replica set change audit primary unchanged`,
`github hash ring simulator replicas preference list migration diff`,
`consistent hash ring replica set migration calculator` and `"replica-shift" consistent hashing`.
The local catalog and public personal repository metadata showed no duplicate.
Search is not proof of worldwide novelty or permanent name availability.

## Overlaps and intended distinction

- [Partitioning and replication lab](https://geekychris.github.io/tools/partitioning-lab/)
  is a particularly close teaching comparator: placement movement, distinct-node
  preference lists, and a much broader animated Dynamo-style store. Our scope is
  a bounded two-snapshot audit, counting every coordinate rather than simulating
  requests, failures, quorum protocols or version reconciliation.
- [Consistent_Hashing_Visualizer](https://github.com/devs-diaries/Consistent_Hashing_Visualizer)
  documents virtual nodes, sample-key migration previews and distribution statistics.
  Its README lists replication-factor display as future work at research time.
  We compare explicit ordered replica lists, not only primary or vnode identity.
- [Lee Johnson's visualiser](https://leej.uk/tools/consistent-hashing-visualiser)
  compares ring/rendezvous/jump schemes and sampled key movement. Our policy is
  deliberately fixed, with exact integer interval weights and no hashing of keys.
- [uhashring](https://github.com/ultrabug/uhashring) is an established Python ring
  library with unique-node range selection, continuum and distribution facilities.
  Our replica-walk concept is not new; our artifact explains a particular before/
  after placement change and distinguishes membership churn from ordering alone.
- [ZQK ring fabric documentation](https://docs.zqk.dev/docs/architecture/CONSISTENT_HASHING_RING_FABRIC.html)
  describes distinct replica selection, partition migration and handoff plans.
  This substantially overlaps topology-change analysis. We do not implement a
  rebalancer or claim real data movement; interval totals are symbolic copy-slots.
  Its documented performance/guarantee claims were not independently verified.

[Apache Cassandra's SimpleStrategy documentation](https://cassandra.apache.org/doc/stable/cassandra/architecture/dynamo.html)
explains walking the ring until distinct nodes are collected, ignoring racks and
datacenters. This is an established placement idea. Our unsigned finite domain,
explicit tokens and empty-ring rules are a declared model, not Cassandra export
compatibility or advice to deploy SimpleStrategy. Real strategies differ.

## Concrete value and scope

With 16 coordinates, factor 2 and tokens A:3, B:7, C:11, D:15, adding X:5 changes
only two primary positions. Four other positions retain A as primary but replace
B with X as backup. The report exposes all six membership changes and distinguishes
them from order-only changes that require no new symbolic copy. Tests compare
interval results to independent coordinate-by-coordinate placement.

We independently write the implementation, synthetic fixtures, tests and prose
with Codex assistance. No comparator source files, tests or fixtures were cloned
or copied; research used public primary documentation/READMEs, including algorithm
descriptions. No simulator was run or installed. No competitor feature-exhaustive
audit, absence-of-feature guarantee or globally unique idea claim. Existing
portfolio projects model offsets, time, layouts and other problems, not this
replica-membership audit. Routine personal portfolio release and pinned CI
conventions are credited in [NOTICE](../NOTICE.md).
