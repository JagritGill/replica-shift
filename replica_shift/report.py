"""Human-readable complete placement evidence with bounded ASCII identifiers."""


def render(result):
    t = result['totals']
    lines = [f"replica-shift: size={result['size']} replicas={result['replicas']}",
             f"primary changed={t['primary_changed_slots']}; membership changed={t['membership_changed_slots']}; hidden membership={t['hidden_membership_slots']}",
             f"order-only={t['order_only_slots']}; added copy-slots={t['added_copy_slots']}; removed copy-slots={t['removed_copy_slots']}",
             f"under-replicated before={t['under_replicated_before_slots']}; after={t['under_replicated_after_slots']}; no retained copy={t['no_retained_copy_slots']}"]
    for interval in result['intervals']:
        old = ','.join(interval['before']) or '-'
        new = ','.join(interval['after']) or '-'
        added = ','.join(interval['added']) or '-'
        removed = ','.join(interval['removed']) or '-'
        lines.append(f"[{interval['start']},{interval['stop']}): {old} -> {new}; added={added}; removed={removed}")
    lines.append('Coordinate counts only; not observed records, bytes or a migration plan.')
    return '\n'.join(lines)
