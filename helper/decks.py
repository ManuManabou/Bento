"""Which subdeck a new card goes to. Pure, no Anki imports."""
DEFAULTS = {"particle_sub": False, "particle_name": "Particles", "grammar_sub": True, "grammar_name": "Grammar"}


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
