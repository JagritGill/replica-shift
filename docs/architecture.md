# Architecture and tradeoffs

The API validates a bounded document, normalizes both rings by token coordinate,
partitions the domain, evaluates the two preference lists on each interval, and
aggregates exact integer accounting. The CLI only adds bounded file reading,
formatting and exit gates. No network or database access is part of the runtime.

## Why token + 1, not token

For integer x, successor is the first token >= x, wrapping if absent. Thus a
token at t remains the successor at x=t and ceases to be that successor at t+1.
Take the union of both snapshots' t+1 boundaries with 0 and size. Between two
consecutive boundaries, both successor indexes are constant. A complete clockwise
walk from either index therefore yields a constant ordered distinct-owner list.
Evaluate at each interval start and weight by stop-start. No iteration depends
on domain magnitude; even size 2^64 is handled by the bounded token inventory.

Empty rings return []. Duplicate positions are invalid rather than tie-broken.
Repeated physical IDs are skipped while walking, not treated as extra replicas.
Walking at most one complete ring guarantees termination when the request exceeds
distinct ownership. No rack or health constraints alter that list.

Adjacent intervals with equal before/after ordered lists coalesce. The first and
last intervals remain separate at zero even if they agree; each interval is an
ordinary nonwrapping half-open range. All output is bounded and complete.

## Accounting and interpretation

Set differences yield added/removed owners. Ordered equality is tracked separately:
[A,B] to [B,A] changes primary/order but adds no symbolic copies. [A,B] to [A,X]
changes membership while hiding from a primary-only metric. Per-coordinate flags
are multiplied by interval width. Each node obeys:

`before_copy_slots + added_copy_slots == after_copy_slots + removed_copy_slots`.

The model's primary label is only the first preference. Real multi-master systems
need not use that role as a unique writer or coordinator. Retained-copy evidence
means a common placement ID, not data existence/freshness. No-retained-copy counts
only coordinates that had at least one owner before; empty-to-filled is a fresh
assignment, and empty-to-empty is under-replicated, not a lost old copy.

Let T be the combined token count (at most 128), R requested replicas (at most 64).
There are at most T+1 elementary intervals. Sorting takes O(T log(T+1)); walks cost
O(T) per interval, giving O(T^2 + T log(T+1)) time, plus bounded owner sorting.
Detailed evidence requires O(T*R) storage. Integer arithmetic is exact; bit lengths
are bounded by the input limits. This favors inspectability over million-token
production rings. Counts do not estimate bytes, wall time or deployment safety.

## Verification boundaries

The independent test oracle sorts tokens by modular distance from each coordinate
and removes repeated IDs, then exhaustively compares small finite domains. It
does not call production placement, binary search or partition helpers. Larger
seeded cases, huge-domain regressions and real subprocess CLI tests cover different
failure surfaces. Release tests deliberately introduce disclosure and inventory
errors in temporary synthetic copies.

The file reader opens a nonblocking, final-symlink-rejecting descriptor on tested
systems, verifies regular-file status and reads at most 65,537 bytes. JSON decoder
failures, including integer conversion limits and recursion, are invalid-input
errors. It changes no interpreter limits. Stable trusted local paths remain an
assumption. Release patterns are heuristic disclosure checks, not guarantees.
