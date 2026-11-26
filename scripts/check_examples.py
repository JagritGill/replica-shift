"""Exercise real CLI examples, including deliberate gate failures."""

import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    cases = [
        (['examples/add-node.json'], 0, None),
        (['examples/add-node.json', '--json', '--max-hidden-slots', '4', '--max-added-copy-slots', '6'], 0, ('hidden_membership_slots', 4)),
        (['examples/add-node.json', '--json', '--max-hidden-slots', '3'], 1, ('membership_changed_slots', 6)),
        (['examples/add-node.json', '--json', '--max-added-copy-slots', '5'], 1, ('added_copy_slots', 6)),
        (['examples/order-only.json', '--json'], 0, ('order_only_slots', 8)),
        (['examples/shortfall.json', '--json'], 0, ('under_replicated_after_slots', 8)),
        (['examples/empty.json', '--json'], 0, ('under_replicated_before_slots', 1 << 64)),
        (['examples/order-only.json', '--json', '--max-added-copy-slots', '0'], 0, ('added_copy_slots', 0)),
    ]
    for arguments, expected, check in cases:
        result = subprocess.run([sys.executable, '-B', '-m', 'replica_shift', *arguments],
                                cwd=ROOT, capture_output=True, text=True, timeout=10)
        assert result.returncode == expected, (arguments, result.stderr)
        assert result.stderr == '', (arguments, result.stderr)
        if check:
            report = json.loads(result.stdout)
            assert report['totals'][check[0]] == check[1], (arguments, report)
        else:
            assert 'primary changed=2; membership changed=6; hidden membership=4' in result.stdout
    print('8 CLI examples passed, including intentional gate exits 1')


if __name__ == '__main__':
    main()
