"""The deck page's "Last synced 9 h ago" line: shown only when the last AnkiWeb sync is old."""


def note(ls_ms, now_s, limit_h=6, t=lambda s, **v: s.format(**v)):
    """ls_ms: the collection's last sync (ms), 0 if never. None when recent, or in the future (a clock ahead).
    t: the theme's word table (helper i18n.py), so the line reads in the language picked; English by default."""
    if not ls_ms:
        return t("Not synced on this computer yet")
    hours = (now_s - ls_ms / 1000) / 3600
    if hours <= limit_h:
        return None
    if hours < 48:
        return t("Last synced {n} h ago", n=int(hours))
    return t("Last synced {n} days ago", n=int(hours // 24))
