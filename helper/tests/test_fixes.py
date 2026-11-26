import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
from notes import add_row, has_row, row, new_note_fields
from decks import DEFAULTS, merge


def test_wiktionary_row_has_no_empty_brackets_and_is_found():
    back = add_row("", "run", "", "to move fast")
    assert back == "run = to move fast"
    assert has_row(back, "run")


def test_kana_only_word_not_doubled():
    assert row("の", "の", "possessive") == "の = possessive"
    assert has_row(add_row("", "の", "の", "possessive"), "の")
    assert new_note_fields("<b>の</b>", "", "の", "の", "の", "possessive")[1] == "の = possessive"


def test_kanji_row_unchanged_and_old_rows_still_found():
    assert row("後押し", "あとおし", "push") == "後押し (あとおし) = push"
    assert has_row("の (の) = possessive", "の")


def test_note_lines_are_not_rows():
    assert not has_row("英語：push", "英語")
    assert not has_row("a=b", "a")


def test_string_false_stays_off():
    c = merge(DEFAULTS, {"grammar_sub": "false", "particle_sub": "true", "particle_name": " Parts ", "x": 1})
    assert c["grammar_sub"] is False and c["particle_sub"] is True and c["particle_name"] == "Parts" and "x" not in c
