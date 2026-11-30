"""Write guard for messages from card pages: a card's own script can call pycmd() too,
so a note write only goes through right after a real click or Enter in the review screen.
ponytail: card JS could still ride a real click on its own page (one write per click);
space on a focused button isn't counted, so those writes get turned away."""
import json, time

WINDOW = 2.0  # seconds a click stays good for


class Gate:
    def __init__(self):
        self._at = None

    def clicked(self, now=None):
        self._at = time.monotonic() if now is None else now

    def allow(self, now=None):
        now = time.monotonic() if now is None else now
        ok = self._at is not None and 0 <= now - self._at <= WINDOW
        self._at = None  # one click, one write
        return ok


GATE = Gate()


def parse(message, prefix):
    """The JSON object after prefix, or ValueError."""
    d = json.loads(message[len(prefix):])
    if not isinstance(d, dict):
        raise ValueError("not an object")
    return d
