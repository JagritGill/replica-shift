"""Explicit public release inventory and heuristic disclosure/link/syntax checks."""

import ast
from pathlib import Path
import re
import stat
from urllib.parse import unquote, urlsplit

FILES = set('''
.github/workflows/verify.yml
.gitignore
AGENTS.md
LICENSE
NOTICE.md
README.md
docs/architecture.md
docs/related-work.md
examples/add-node.json
examples/order-only.json
examples/shortfall.json
examples/empty.json
replica_shift/__init__.py
replica_shift/__main__.py
replica_shift/core.py
replica_shift/input.py
replica_shift/report.py
scripts/check_examples.py
scripts/check_release.py
tests/test_core.py
tests/test_cli.py
tests/test_release.py
'''.split())
PATTERNS = [r'AKIA[0-9A-Z]{16}', r'gh[pousr]_[A-Za-z0-9]{30,}',
            r'github_pat_[A-Za-z0-9_]{30,}', r'-----BEGIN [A-Z ]*PRIVATE KEY-----',
            r'/(?:Users|home)/[A-Za-z0-9_.-]+/']


def check(root):
    root = Path(root).resolve()
    actual = set()
    for path in root.rglob('*'):
        relative = path.relative_to(root)
        if relative.parts[0] == '.git':
            continue
        if path.is_symlink():
            raise ValueError(f'symlink in release: {relative}')
        if path.is_file():
            actual.add(relative.as_posix())
        elif not path.is_dir():
            raise ValueError(f'nonregular release entry: {relative}')
    if actual != FILES:
        raise ValueError(f'inventory mismatch: missing={sorted(FILES-actual)}, extra={sorted(actual-FILES)}')
    links = syntax = 0
    for name in sorted(FILES):
        path = root / name
        if stat.S_IMODE(path.stat().st_mode) != 0o644:
            raise ValueError(f'unexpected file mode: {name}')
        raw = path.read_bytes()
        if len(raw) > 65536:
            raise ValueError(f'oversize release file: {name}')
        text = raw.decode('utf-8')
        if any(ord(c) < 32 and c not in '\n\t' or ord(c) == 127 for c in text):
            raise ValueError(f'control bytes: {name}')
        if any(re.search(pattern, text) for pattern in PATTERNS):
            raise ValueError(f'possible disclosure: {name}')
        if name.endswith('.py'):
            ast.parse(text, filename=name)
            syntax += 1
        if name.endswith('.md'):
            for target in re.findall(r'\[[^\]]*\]\(([^)]+)\)', text):
                parsed = urlsplit(target)
                if parsed.scheme or parsed.netloc:
                    continue
                destination = (path.parent / unquote(parsed.path)).resolve() if parsed.path else path
                if not destination.is_relative_to(root) or not destination.is_file():
                    raise ValueError(f'invalid local link in {name}')
                links += 1
    return {'files': len(actual), 'local_links': links, 'python_syntax_files': syntax}


if __name__ == '__main__':
    print(check(Path(__file__).resolve().parents[1]))
