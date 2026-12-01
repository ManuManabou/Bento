"""The add-ons in the bundle, in Anki's own load order (folder name order). Pure, no Anki imports."""
# (key in bundle/mods, original folder in addons21, name)
MODS = [
    ("study_stats", "1247171202", "Study Stats"),
    ("ankiconnect", "2055492159", "AnkiConnect"),
    ("fsrs_helper", "759844606", "FSRS Helper"),
    ("passfail", "876946123", "PassFail"),
    ("bento_helper", "bento_helper", "Bento Helper"),
]


def has_config(key, root):
    """An add-on gets a Settings button when it is on and ships a config.json (root = the bundle folder)."""
    import os
    return os.path.isfile(os.path.join(root, "mods", key, "config.json"))
