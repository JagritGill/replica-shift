"""Read one bounded JSON document from a stable, trusted local regular file."""

import json
import os
import stat

from .core import InputError

MAX_BYTES = 65536


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError('duplicate JSON key')
        result[key] = value
    return result


def _constant(_):
    raise InputError('non-finite JSON is unsupported')


def load(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, 'O_NOFOLLOW', 0))
        with os.fdopen(fd, 'rb') as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise InputError('input must be a regular file')
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise InputError('input exceeds 65536 bytes')
        return json.loads(data.decode('utf-8'), object_pairs_hook=_object,
                          parse_constant=_constant)
    except InputError:
        raise
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        raise InputError('cannot read a supported UTF-8 JSON document') from exc
