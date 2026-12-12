"""The deck page's "Last synced 9 h ago" line: shown only when the last AnkiWeb sync is old."""


def note(ls_ms, now_s, limit_h=6):
    """ls_ms: the collection's last sync (ms), 0 if never. None when recent, or in the future (a clock ahead)."""
    if not ls_ms:
        return "Not synced on this computer yet"
    hours = (now_s - ls_ms / 1000) / 3600
    if hours <= limit_h:
        return None
    if hours < 48:
        return f"Last synced {int(hours)} h ago"
    return f"Last synced {int(hours // 24)} days ago"
