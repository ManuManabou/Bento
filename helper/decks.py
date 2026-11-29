"""Which subdeck a new card goes to. Pure, no Anki imports."""
DEFAULTS = {"particle_sub": False, "particle_name": "Particles", "grammar_sub": True, "grammar_name": "Grammar",
            "furigana": "smart"}
CHOICES = {"furigana": ("off", "smart", "all")}  # settings with set values: anything else is ignored


def target(deck_name: str, kind: str, cfg: dict):
    """Full subdeck name off the top-level deck, or None when this kind isn't routed."""
    if kind not in ("particle", "grammar"):
        return None
    get = lambda k: cfg.get(k, DEFAULTS[k])
    if not get(kind + "_sub"):
        return None
    parts = [p.strip() for p in str(get(kind + "_name")).split("::") if p.strip()]
    sub = "::".join(parts) or DEFAULTS[kind + "_name"]
    return deck_name.split("::")[0] + "::" + sub


def merge(cfg: dict, d: dict) -> dict:
    """Deck-screen settings into config. Only known keys; "false"/"0" stay off."""
    c = dict(cfg)
    for k, v in d.items():
        if k in CHOICES:
            if v in CHOICES[k]:
                c[k] = v
        elif k in DEFAULTS:
            c[k] = (v is True or str(v).strip().lower() in ("true", "1", "on", "yes")) if k.endswith("_sub") else str(v).strip()[:60]
    return c
