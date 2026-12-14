import json

import pytest

from bibtextools import web
from bibtextools.const import DEFAULT_REMOVE


def _source(bib_file):
    with open(bib_file, encoding="utf-8") as _file:
        return {"name": bib_file, "text": _file.read()}

def _read(name):
    with open(name, encoding="utf-8") as _file:
        return _file.read()

def _run(request):
    return json.loads(web.run(json.dumps(request)))


def test_defaults():
    defaults = json.loads(web.defaults())
    assert defaults["remove_fields"] == DEFAULT_REMOVE
    assert "month" in defaults["clean_fields"]

def test_run_marks_changes_in_both_files():
    response = _run({"sources": [_source("old.bib")],
                     "options": {"clean_fields": ["month"],
                                 "remove_fields": ["abstract"]}})
    out = next(e for e in response["entries"] if e["id"] == "Key123")
    assert out["changed"] == ["month"] and out["removed"] == ["abstract"]
    assert out["fields"]["month"][0] == out["fields"]["month"][1]
    lines = response["text"].split("\n")
    assert lines[out["line"]-1] == "@article{Key123,"
    original = response["sources"][0]["entries"][0]
    assert original["origin"] == out["origin"] and original["lines"] == [0, 14]
    source_lines = _read("old.bib").split("\n")
    first, last = original["fields"]["month"]
    assert source_lines[first] == source_lines[last] == "month = {aug},"

def test_run_filter_and_abbreviations():
    response = _run({"sources": [_source("dirty.bib"), _source("old.bib")],
                     "abbr": _read("abbr.bib"), "bbl": _read("cited.bbl"),
                     "options": {}})
    cited = response["cited"]
    assert {k: cited[k] for k in ("count", "backend", "kept", "missing")} == {
        "count": 3, "backend": "biblatex", "kept": 2, "missing": ["NotInBib"]}
    assert len(cited["origins"]) == 2 and cited["both_cited"] == []
    assert set(response["removed"].values()) == {"not cited"}
    response = _run({"sources": [_source("dirty.bib")],
                     "abbr": _read("abbr.bib"), "options": {}})
    # expanded abbreviations are changes
    assert response["entries"][0]["changed"] == ["journal"]

def test_run_undefined_abbreviation():
    """An undefined abbreviation is kept as text with a warning, instead of
    failing the whole run."""
    response = _run({"sources": [_source("dirty.bib")], "options": {}})
    assert "error" not in response
    assert "my_abbr" in response["undefined_strings"]
    assert any(_level == "warning" and "my_abbr" in _msg
               for _level, _msg in response["messages"])
    assert len(response["entries"]) == len(response["sources"][0]["entries"])

def test_run_choose_duplicates():
    request = {"sources": [_source("duplicate_content.bib")],
               "options": {"duplicates": "choose"}}
    response = _run(request)
    pairs = response["duplicate_pairs"]
    assert len(pairs) == 2 and response["unresolved_pairs"] == pairs
    assert set(response["pair_entries"]) == set(sum(pairs, []))
    request["options"]["decisions"] = [[pairs[0], pairs[0][1]],
                                       [pairs[1], None]]
    response = _run(request)
    assert list(response["removed"]) == [pairs[0][1]]
    assert response["unresolved_pairs"] == []
    assert response["decided_pairs"] == pairs

@pytest.mark.parametrize("titles,expected", [
    (None, "On the IEEE Standard"),
    ("keep", "On the IEEE Standard"),
    ("acronyms", "On the {IEEE} Standard"),
    ("whole", "{On the IEEE Standard}"),
])
def test_run_titles(titles, expected):
    options = {} if titles is None else {"titles": titles}
    response = _run_text("@misc{Key, title = {On the IEEE Standard}}\n",
                         options)
    assert "title = {" + expected + "}" in response["text"]

def test_run_arxiv_categories():
    request = {"sources": [_source("old.bib")],
               "options": {"arxiv": True}}
    response = _run(request)
    assert response["eprints"] == ["2009.09852"]
    request["arxiv_categories"] = {"2009.09852": "cs.IT"}
    response = _run(request)
    out = next(e for e in response["entries"] if e["id"] == "Besser2020CLpart1")
    assert out["added"] == ["archiveprefix", "primaryclass"]

def _run_text(text, options=None):
    return _run({"sources": [{"name": "test.bib", "text": text}],
                 "options": options or {}})

def test_run_highlights_fields_on_one_line():
    response = _run_text("@misc{Key, title={A}, year=2020, month=jan}\n",
                         {"clean_fields": ["month"]})
    out = response["entries"][0]
    original = response["sources"][0]["entries"][0]
    assert out["changed"] == ["month"] and original["fields"]["month"] == [0, 0]

def test_run_highlights_without_comments():
    response = _run_text("@article{Key,\n  title = {A},\n"
                         "  % note = {Commented out},\n  year = {2020},\n}\n",
                         {"remove_fields": ["title"]})
    original = response["sources"][0]["entries"][0]
    assert response["entries"][0]["removed"] == ["title"]
    assert original["fields"] == {"title": [1, 1], "year": [3, 3]}

def test_run_changed_is_what_is_shown():
    text = ("@article{Key,\n  title = \"A  title\",\n  month = nov,\n"
            "  Link = {http://a.org},\n  year = 2020,\n}\n")
    out = _run_text(text)["entries"][0]
    # quotes, spaces, and bare numbers are not changes, but abbreviations
    # that are expanded and renamed fields are
    assert out["changed"] == ["month", "url"]
    assert out["fields"]["month"] == [1, 1]

@pytest.mark.parametrize("output,expected", [
    ("bibtex", {"a": ("nov", []), "b": ("aug", ["month"]),
                "c": ("nov", ["month"])}),
    ("biblatex", {"a": ("{11}", ["month"]), "b": ("{8}", ["month"]),
                  "c": ("{11}", [])}),
])
def test_run_months_for_the_output(output, expected):
    text = ("@misc{a, month = nov}\n@misc{b, month = {aug}}\n"
            "@misc{c, month = {11}}\n")
    response = _run({"sources": [{"name": "a.bib", "text": text}],
                     "options": {"output": output, "clean_fields": ["month"]}})
    for out in response["entries"]:
        month, changed = expected[out["id"]]
        assert "month = {},".format(month) in out["text"]
        # `aug` and `{aug}` differ, but `nov` and `nov` do not
        assert out["changed"] == changed

def test_run_conference_abbrs():
    text = ("@inproceedings{a, booktitle = {Conf. on Things (CoT)}}\n"
            "@inproceedings{b, booktitle = {Conf. on Things}}\n"
            "@inproceedings{c, booktitle = {Conf. on Things}}\n"
            "@article{d, journal = {Journal (JJ)}}\n")
    response = _run_text(text)
    groups = response["conference_abbrs"]
    assert groups["with"] == [{"venue": "Conf. on Things (CoT)", "abbr": "CoT",
                               "entries": [{"id": "a", "origin": "0:0"}]}]
    assert groups["without"] == [{"venue": "Conf. on Things", "abbr": None,
                                  "entries": [{"id": "b", "origin": "0:1"},
                                              {"id": "c", "origin": "0:2"}]}]
    response = _run_text(text, {"conference_abbr": "remove"})
    groups = response["conference_abbrs"]
    assert groups["with"] == [] and len(groups["without"][0]["entries"]) == 3
    assert [e["changed"] for e in response["entries"]] == [["booktitle"], [],
                                                            [], []]

_EVERYTHING = {"clean_fields": ["pages", "month", "eprint", "author"],
               "titles": "acronyms", "iso4": True, "replace_unicode": True,
               "convert_fields": True, "rename_duplicate_keys": True,
               "conference_abbr": "remove", "arxiv_style": "eprint"}

@pytest.mark.parametrize("bib_file", ["old.bib", "dirty.bib", "duplicates.bib",
                                      "duplicate_content.bib", "arxiv.bib",
                                      "unicode.bib", "cited_a.bib"])
@pytest.mark.parametrize("options", [
    {"clean_fields": ["pages", "month", "eprint", "author"], "titles": "whole"},
    _EVERYTHING, dict(_EVERYTHING, output="bibtex", arxiv_style="journal")])
def test_run_twice_changes_nothing(bib_file, options):
    """The result of a file is the same if it is cleaned again, e.g., the
    journal names that are abbreviated with ISO 4."""
    once = _run({"sources": [_source(bib_file)], "options": options})["text"]
    twice = _run({"sources": [{"name": bib_file, "text": once}],
                  "options": options})["text"]
    assert twice == once

_PAIR = ("@inproceedings{a, author = {Li, Tian}, title = {Federated Optimization},"
         " booktitle = {MLSys}, year = {2020}, pages = {429-450}, month = {3}}\n"
         "@article{b, author = {Li, Tian}, title = {Federated optimization},"
         " journal = {MLSys}, year = {2020}, doi = {10.1/x}, pages = {429--450}}\n")

def test_run_merge_duplicates():
    merge = {"remove": "0:1", "fields": {
        "ENTRYTYPE": "0:0", "author": "0:0", "title": "0:1", "booktitle": "0:0",
        "year": "0:0", "doi": "0:1", "pages": "0:1"}}
    response = _run_text(_PAIR, {"duplicates": "choose",
                                 "decisions": [[["0:0", "0:1"], merge]]})
    assert response["removed"] == {"0:1": "merged into a"}
    assert response["decided_pairs"] == [["0:0", "0:1"]]
    out = response["entries"][0]
    assert out["id"] == "a"
    # the month is left out, and the DOI is taken from the other entry
    assert out["added"] == ["doi"] and out["removed"] == ["month"]
    assert "title = {Federated optimization}," in out["text"]
    # the fields of both entries, to choose from
    assert response["pair_fields"]["0:1"]["doi"] == "10.1/x"

def test_run_merge_keeps_cited_key():
    """With a .bbl file, the merged entry takes over the cited key of the
    removed one, like when it is removed."""
    merge = {"remove": "0:1", "fields": {"ENTRYTYPE": "0:0", "title": "0:0",
                                          "doi": "0:1"}}
    response = _run_text(_PAIR, {"duplicates": "choose", "output": "biblatex",
                                 "decisions": [[["0:0", "0:1"], merge]]})
    bbl = "\\entry{b}{article}{}\n\\endentry\n"
    response = _run({"sources": [{"name": "t.bib", "text": _PAIR}], "bbl": bbl,
                     "options": {"duplicates": "choose", "output": "biblatex",
                                 "decisions": [[["0:0", "0:1"], merge]]}})
    out = response["entries"][0]
    assert out["id"] == "b" and "doi = {10.1/x}" in out["text"]

def test_run_conference_months():
    text = ("@inproceedings{a, booktitle = {Conf}, month = {7}}\n"
            "@inproceedings{b, booktitle = {Conf}}\n"
            "@article{c, journal = {J}}\n")
    groups = _run_text(text)["conference_months"]
    assert [g["venue"] for g in groups["with"]] == ["Conf"]
    assert [e["id"] for e in groups["without"][0]["entries"]] == ["b"]

def test_run_strip_title_braces():
    text = "@article{a, title = {{{Deep} {Learning} for {MIMO}}}}\n"
    out = _run_text(text, {"strip_title_braces": True, "titles": "acronyms"})
    assert "title = {Deep Learning for {MIMO}}," in out["text"]

def test_run_arxiv_style():
    request = {"sources": [_source("arxiv.bib")],
               "options": {"arxiv_style": "eprint", "arxiv": True}}
    response = _run(request)
    out = next(e for e in response["entries"] if e["id"] == "GoogleScholar")
    assert out["type_changed"] and out["removed"] == ["journal"]
    assert out["added"] == ["archiveprefix", "eprint"]
    # the converted preprints need their categories as well
    assert "2101.00001" in response["eprints"]
    request["options"]["arxiv_style"] = "journal"
    response = _run(request)
    assert "2101.00001" not in response["eprints"]
    assert "2009.09852" in response["eprints"]  # the published article

_USES_ABBR = "@article{Key,\n  title = {T},\n  journal = IEEE_J_IT,\n  year = {2020},\n}\n"
_ABBR = '@string{IEEE_J_IT = "IEEE Trans. Inf. Theory"}\n'
_FULL = '@string{IEEE_J_IT = "IEEE Transactions on Information Theory"}\n'

def test_run_abbreviations_from_another_file():
    """The @string definitions of a bib file are used for all bib files."""
    response = _run({"sources": [{"name": "refs.bib", "text": _USES_ABBR},
                                 {"name": "IEEEabbr.bib", "text": _ABBR}],
                     "options": {}})
    assert "journal = {IEEE Trans. Inf. Theory}" in response["text"]
    assert response["undefined_strings"] == []
    assert [_source["strings"] for _source in response["sources"]] == [0, 1]
    assert not response["messages"]

def test_run_abbreviation_defined_twice():
    """The last definition is used, with an error."""
    response = _run({"sources": [{"name": "IEEEabbr.bib", "text": _ABBR},
                                 {"name": "refs.bib", "text": _USES_ABBR},
                                 {"name": "IEEEfull.bib", "text": _FULL}],
                     "options": {}})
    assert "{IEEE Transactions on Information Theory}" in response["text"]
    assert any(_level == "error" and "IEEE_J_IT in IEEEabbr.bib and IEEEfull.bib" in _msg
               for _level, _msg in response["messages"])

def test_run_keeps_undefined_abbreviation():
    """Without its definition, an abbreviation is written as it is, so that
    it still works with the file of its definition in LaTeX."""
    response = _run({"sources": [{"name": "refs.bib", "text": _USES_ABBR}],
                     "options": {"iso4": True, "titles": "acronyms"}})
    assert "journal = IEEE_J_IT," in response["text"]
    assert response["undefined_strings"] == ["IEEE_J_IT"]
