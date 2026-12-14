import pytest

import bibtexparser
from bibtexparser.bparser import BibTexParser

from bibtextools.util import (load_bib_file, load_abbr, get_entry_spans,
                              get_field_spans)


ABBR = "abbr.bib"
DIRTY_BIB = "dirty.bib"

def test_replace_abbr_from_file():
    bib_data = load_bib_file(DIRTY_BIB, abbr=ABBR)
    entry = bib_data.get_entry_dict()["Cesar2013"]
    assert entry['journal'] == "Super Long Text"

def test_load_abbr_from_file():
    abbr = load_abbr(ABBR)
    assert abbr["my_abbr"] == "Super Long Text"

COMMENTS_BIB = "comments.bib"

def test_load_entries_with_comments():
    entries = load_bib_file(COMMENTS_BIB).get_entry_dict()
    assert set(entries) == {"FullLineComment", "TrailingComment",
                            "PercentInValues", "ParenEntry"}
    assert "note" not in entries["FullLineComment"]
    assert entries["FullLineComment"]["journal"] == "Journal Name"
    assert entries["TrailingComment"]["journal"] == "Journal Name"

def test_load_keeps_percent_in_values():
    entry = load_bib_file(COMMENTS_BIB).get_entry_dict()["PercentInValues"]
    assert entry["title"] == r'50\% of "Everything"'
    assert entry["note"] == "Improves by 20% on average"
    assert entry["url"] == "https://example.com/some%20file.pdf"

def test_load_warns_about_unreadable_entries(caplog):
    load_bib_file(COMMENTS_BIB)
    warnings = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert len(warnings) == 1
    assert ("MissingComma" in warnings[0] and "InComment" not in warnings[0]
            and "CommentedOut" not in warnings[0])

def test_load_no_warning_for_valid_file(caplog):
    load_bib_file("duplicates.bib")
    assert not [r for r in caplog.records if r.levelname == "WARNING"]


def _fields(bib_str):
    (_id, start, end), = get_entry_spans(bib_str)
    return {k: bib_str[v[0]:v[1]] for k, v in
            get_field_spans(bib_str, start, end).items()}

def test_entry_and_field_spans():
    with open("old.bib", encoding="utf-8") as _file:
        bib_str = _file.read()
    _id, start, end = get_entry_spans(bib_str)[0]
    assert _id == "Key123" and bib_str[start:end].endswith("}")
    fields = get_field_spans(bib_str, start, end)
    assert "author" in fields and "keywords" in fields
    _start, _end, _vstart, _vend = fields["pages"]
    assert bib_str[_start:_end] == "pages = {22--29}"
    assert bib_str[_vstart:_vend] == "{22--29}"

def test_field_spans_on_one_line():
    fields = _fields("@misc{Key, title={A}, author={B, C}, year=2020, month=jan}")
    assert fields == {"title": "title={A}", "author": "author={B, C}",
                      "year": "year=2020", "month": "month=jan"}

def test_field_spans_skip_comments():
    fields = _fields("@article{Key,\n  title = {A}, % a = comment\n"
                     "  % note = {Commented out},\n  year = {2020},\n}")
    assert fields == {"title": "title = {A}", "year": "year = {2020}"}

def test_field_spans_values():
    fields = _fields('@article(Key,\n  journal = "IEEE " # jnl,\n'
                     '  Link = {http://a.org/?b=c},\n'
                     '  title = "{Quoted} x = y",\n'
                     '  abstract = {Line\nx = 5}\n)')
    assert fields == {"journal": 'journal = "IEEE " # jnl',
                      "url": "Link = {http://a.org/?b=c}",
                      "title": 'title = "{Quoted} x = y"',
                      "abstract": "abstract = {Line\nx = 5}"}


@pytest.mark.parametrize("name,expected", [
    ("C.E. Shannon", "Shannon, C. E."),
    ("C. E. Shannon", "Shannon, C. E."),
    # hyphenated initials stay together
    ("J.-P. Sartre", "Sartre, J.-P."),
    ("Ludwig van Beethoven", "van Beethoven, Ludwig"),
])
def test_getnames(name, expected):
    from bibtextools.util import getnames
    assert getnames([name]) == [expected]
    # cleaning the clean name again changes nothing
    assert getnames([expected]) == [expected]


STRINGS_A = """@STRING{IEEE_J_IT = "IEEE Trans. Inf. Theory"}
@string(IEEE_J_COM = {IEEE Trans. } # "Commun.")
% @string{commented = "no"}
@comment{ @string{in_comment = "no"} }
@string{twice = "first"}
"""
STRINGS_B = """@string{Twice = "second"}
@string{uses = IEEE_J_IT # " (old)"}
@article{Key, journal = IEEE_J_IT, title = {T}}
"""

def test_get_string_spans():
    from bibtextools.util import get_string_spans
    spans = get_string_spans(STRINGS_A)
    assert [_name for _name, _start, _end in spans] == ["IEEE_J_IT", "IEEE_J_COM", "twice"]
    for _name, _start, _end in spans:
        assert STRINGS_A[_start:_end].lower().startswith("@string")
        assert STRINGS_A[_end-1] in "})"

def test_read_strings_of_all_files():
    from bibtextools.util import read_strings
    defined, texts, counts, conflicts = read_strings(
        [("a.bib", STRINGS_A), ("b.bib", STRINGS_B)])
    assert defined["ieee_j_com"] == "IEEE Trans. Commun."
    # a definition uses one of an earlier file, and the last one is used
    assert defined["uses"] == "IEEE Trans. Inf. Theory (old)"
    assert defined["twice"] == "second"
    assert "commented" not in defined and "in_comment" not in defined
    assert counts == [3, 2]
    assert dict(conflicts) == {"twice": [(0, "first"), (1, "second")]}
    # the definitions are blanked out, so that the positions stay
    assert [len(_text) for _text in texts] == [len(STRINGS_A), len(STRINGS_B)]
    assert "@string" not in texts[1].lower() and "@article{Key" in texts[1]
    # the same value twice is not a conflict
    assert not read_strings([("a.bib", STRINGS_A), ("c.bib", STRINGS_A)])[3].get("IEEE_J_IT")

def test_undefined_abbreviation_is_written_as_it_is():
    from bibtextools.util import Macro, format_bib_entries, read_bib_string
    bib_str = ('@article{Key, journal = IEEE_J_IT, publisher = My_Pub,\n'
               '  note = "Seen in " # My_Pub}\n')
    bib_database, skipped, undefined = read_bib_string(bib_str)
    entry = bib_database.entries[0]
    assert undefined == ["IEEE_J_IT", "My_Pub"]
    assert isinstance(entry["journal"], Macro) and entry["journal"] == "IEEE_J_IT"
    # in a longer value, the name is text
    assert entry["note"] == "Seen in My_Pub" and not isinstance(entry["note"], Macro)
    text = format_bib_entries([entry])
    assert "journal = IEEE_J_IT," in text and "publisher = My_Pub," in text
    # reading the written file again gives the same
    assert format_bib_entries(read_bib_string(text)[0].entries) == text
