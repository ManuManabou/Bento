"""Again and Good only. Pure Python so tests can load it; the bundle __init__.py adds the hooks, theme on or off."""
import re
from functools import partial


def buttons(btns, default):
    """The answer buttons minus Hard and Easy: only Again (1) and the default ease stay."""
    return tuple(b for b in btns if b[0] in (1, default))


def named(btns, say):
    """PassFail's own English names (Fail, Pass, maybe in a <font> tag) in the menu language; names the user typed stay."""
    return tuple((e, re.sub(r"(^|>)(Fail|Pass)(<|$)", lambda m: m[1] + say(m[2]) + m[3], s) if isinstance(s, str) else s)
                 for e, s in btns)


def _hard_or_easy(key, fn):
    # Anki 26: (any key the user picked, partial(reviewer._answerCard, ease)); older Anki: ("2", lambda ...)
    if isinstance(fn, partial):
        return getattr(fn.func, "__name__", "") == "_answerCard" and fn.args[:1] in ((2,), (4,))
    return key in ("2", "4")


def drop_keys(keys):
    """Take the Hard (2) and Easy (4) answer keys out of the review shortcuts, in place."""
    keys[:] = [k for k in keys if not _hard_or_easy(*k[:2])]


def good_key(pm, ease):
    """The key that answers Good: Anki 26 lets people remap it; older Anki always uses the ease number."""
    get = getattr(pm, "get_answer_key", None)
    return (get and get(ease)) or str(ease)
