"""Write guard for messages from card pages: a card's own script can call pycmd() too,
so a note write only goes through right after a real click, Enter or Space in the review screen.
Each new page (a card side, the deck page) starts with no click, so its script can't use the click or Enter that opened it.
ponytail: card JS could still ride a real click on its own page (one write per click);
Enter and Space count too: if they show the next card side instead, that page starts with no click (reset)."""
import json, time

WINDOW = 2.0  # seconds a click stays good for


class Gate:
    def __init__(self):
        self._at = None

    def clicked(self, now=None):
        self._at = time.monotonic() if now is None else now

    def reset(self):
        self._at = None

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
