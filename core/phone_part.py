"""Bento's phone part on the person's own note types (helper/phone.py MINE_A..MINE_B, at the end of each template)
comes out again when Bento is switched off or removed, so their templates are as they were. No Anki imports."""
def _cut(text):
    """text without Bento's phone part(s): from a start mark whose line closes ("-->" before the line ends) to the
    first end mark after it, with no other start mark in between, and the one line break before it. With find, not a
    regex: this runs on every card the PC shows, a megabyte each. The same in helper/phone.py and core/phone_part.py."""
    start, end, out, at = "<!-- bento-phone:", "<!-- /bento-phone -->", [], 0
    while True:
        a = text.find(start, at)
        if a < 0:
            break
        h, line = text.find("-->", a), text.find("\n", a)
        b = text.find(end, h + 3) if h >= 0 else -1
        nxt = text.find(start, a + 1)
        if h < 0 or 0 <= line < h or b < 0 or 0 <= nxt < b:  # not a whole part: leave it, look on
            out.append(text[at:a + 1])
            at = a + 1
            continue
        out.append(text[at:a - 1] if a > at and text[a - 1] == "\n" else text[at:a])
        at = b + len(end)
    return "".join(out) + text[at:]


def strip_all(col):
    """Every note type's templates without the part; writes only the ones that had it. How many changed."""
    changed = 0
    for nt in col.models.all_names_and_ids():
        m = col.models.get(nt.id)
        hit = False
        for t in m["tmpls"]:
            for k in ("qfmt", "afmt"):
                v = _cut(t[k] or "")
                if v != t[k]:
                    t[k], hit = v, True
        if hit:
            col.models.update_dict(m)
            changed += 1
    return changed
