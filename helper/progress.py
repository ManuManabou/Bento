"""Progress numbers and text. Pure, no Anki imports."""


def coverage(known, rank_fn, top=20000):
    # ponytail: Zipf approximation (word at rank r ~ 1/r of all text). Rough, not a measured figure.
    total = sum(1 / r for r in range(1, top + 1))
    ranks = [rank_fn(w) for w in known]
    got = sum(1 / r for r in ranks if r and r <= top)
    if not any(ranks):
        return None
    return got / total


def summary_text(learned_week, known_count, cov):
    n = len(learned_week)
    shown = "、".join(learned_week[:20])
    more = f" (and {n - 20} more)" if n > 20 else ""
    learned = f"{n} words learned this week" + (f": {shown}{more}" if n else "")
    read = "Add a frequency list to see this" if cov is None else f"You can read about {round(cov * 100)}% of a typical sentence"
    return f"{learned}\n\nAbout {known_count:,} known words\n\n{read}"
