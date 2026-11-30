"""Again and Good only. Pure Python so tests can load it; the hooks live in __init__.py."""


def buttons(btns, default):
    """The answer buttons minus Hard and Easy: only Again (1) and the default ease stay."""
    return tuple(b for b in btns if b[0] in (1, default))


def drop_keys(keys):
    """Take the Hard (2) and Easy (4) keys out of the review shortcuts, in place."""
    keys[:] = [k for k in keys if k[0] not in ("2", "4")]
