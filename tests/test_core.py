import pytest

from bibtextools.core.duplicates import get_duplicate_index_pairs, merge_entries
from bibtextools.core.fields import (BIBTEX_FIELD_CLEANERS, clean_fields,
                                     month_to_macro, remove_fields)
from bibtextools.core.formats import to_biblatex, to_bibtex
from bibtextools.core.keys import generate_key, rename_duplicate_keys
from bibtextools.core.titles import (TITLE_ACRONYMS, TITLE_KEEP, TITLE_WHOLE,
                                     is_wrapped, protect_title,
                                     protect_title_in_entry,
                                     strip_title_braces)
from bibtextools.core.venues import (has_month, remove_conference_abbr,
                                     sort_by_conference_abbr, sort_by_month,
                                     split_conference_abbr)
from bibtextools.util import Macro, format_bib_entries, read_bib_string


@pytest.mark.parametrize("title,keep,acronyms,whole", [
    ("The IEEE Standard", "The IEEE Standard", "The {IEEE} Standard",
     "{The IEEE Standard}"),
    # no braces in braces, which the old whole-title mode added
    ("A Mathematical Theory", "A Mathematical Theory",
     "{A} Mathematical Theory", "{A Mathematical Theory}"),
    ("{A Title}", "{A Title}", "{A} Title", "{A Title}"),
    # one-letter words are protected too, also where styles keep them
    ("Thing: A thing", "Thing: A thing", "Thing: {A} thing",
     "{Thing: A thing}"),
    ("Type A Errors", "Type A Errors", "Type {A} Errors", "{Type A Errors}"),
    # acronyms with hyphens are one acronym
    ("A-BC: COVID-19 in 5G-NR", "A-BC: COVID-19 in 5G-NR",
     "{A-BC}: {COVID-19} in {5G-NR}", "{A-BC: COVID-19 in 5G-NR}"),
    ("Detection of R-peaks", "Detection of R-peaks",
     "Detection of {R}-peaks", "{Detection of R-peaks}"),
    # braces inside the title are kept
    (r'Caf{\'e} and {MIMO}', r'Caf{\'e} and {MIMO}', r'Caf{\'e} and {MIMO}',
     r'{Caf{\'e} and {MIMO}}'),
    # two groups of braces are not one around the whole title
    ("{A} and {B}", "{A} and {B}", "{A} and {B}", "{{A} and {B}}"),
    ("", "", "", ""),
])
def test_protect_title(title, keep, acronyms, whole):
    assert protect_title(title, TITLE_KEEP) == keep
    assert protect_title(title, TITLE_ACRONYMS) == acronyms
    assert protect_title(title, TITLE_WHOLE) == whole

@pytest.mark.parametrize("title", ["Acro IN mmWave Title", "GANs", "{GANs}",
                                   "{A Title}", "The IEEE Standard"])
def test_protect_title_twice_is_the_same(title):
    for _mode in (TITLE_ACRONYMS, TITLE_WHOLE):
        once = protect_title(title, _mode)
        assert protect_title(once, _mode) == once

def test_protect_title_unknown_mode():
    with pytest.raises(ValueError):
        protect_title("Title", "shield")

def test_is_wrapped():
    assert is_wrapped("{A Title}")
    assert is_wrapped("{{A} Title}")
    assert not is_wrapped("{A} Title")
    assert not is_wrapped("{A} and {B}")
    assert not is_wrapped(r"{A \} B")

def test_protect_title_in_entry_without_title():
    entry = {"ID": "Key", "ENTRYTYPE": "misc"}
    assert protect_title_in_entry(entry, TITLE_WHOLE) == {"ID": "Key",
                                                          "ENTRYTYPE": "misc"}

def test_clean_fields_only_given_fields():
    entry = {"pages": "1-2", "month": "jul", "author": "Paul Erdős"}
    assert clean_fields(dict(entry), ("pages",)) == dict(entry, pages="1--2")
    assert clean_fields(dict(entry), ()) == entry
    # the title is protected with `protect_title`, not cleaned here
    assert clean_fields({"title": "IEEE"}, ("title",)) == {"title": "IEEE"}

@pytest.mark.parametrize("month,macro", [
    ("November", "nov"), ("nov", "nov"), ("aug", "aug"), ("Aug.", "aug"),
    ("8", "aug"), ("08", "aug"), ("12", "dec"), ("Spring", "Spring"),
    ("13", "13")])
def test_month_to_macro(month, macro):
    assert month_to_macro(month) == macro
    # a month that is not known stays text
    assert isinstance(month_to_macro(month), Macro) == (month not in
                                                        ("Spring", "13"))

def test_clean_fields_for_bibtex():
    entry = {"month": "aug", "pages": "1-2"}
    assert clean_fields(dict(entry), ("month",)) == {"month": "8",
                                                     "pages": "1-2"}
    assert clean_fields(dict(entry), ("month", "pages"),
                        BIBTEX_FIELD_CLEANERS) == {"month": "aug",
                                                   "pages": "1--2"}

def test_month_is_written_without_braces():
    entry = {"ID": "Key", "ENTRYTYPE": "misc", "month": month_to_macro("8"),
             "note": "aug"}
    text = format_bib_entries([entry])
    assert "month = aug," in text and "note = {aug}," in text
    # the entry is not changed for the writer
    assert entry["month"] == "aug" and isinstance(entry["month"], Macro)

def test_remove_fields():
    entry = {"ID": "Key", "abstract": "Text", "note": "Note"}
    assert remove_fields(entry, ("abstract", "file")) == {"ID": "Key",
                                                          "note": "Note"}

@pytest.mark.parametrize("author", ["Claude E. Shannon", "Shannon, Claude E.",
                                    "Claude E. Shannon and Warren Weaver"])
def test_generate_key_without_cleaned_names(author):
    """The key has the last name, also if the names are not cleaned."""
    entry = {"ID": "Key", "author": author, "year": "1948",
             "title": "A Mathematical Theory of Communication"}
    assert generate_key(entry) == "Shannon1948mathematical"

def test_rename_duplicate_keys():
    entries = [{"ID": "A"}, {"ID": "A"}, {"ID": "B"}, {"ID": "A"}]
    entries, renamed = rename_duplicate_keys(entries)
    assert [k["ID"] for k in entries] == ["A", "A:b", "B", "A:c"]
    assert renamed == {"A": 3}

def test_read_strips_values():
    """Whitespace around a value, e.g., a line break before the closing
    brace, is removed, so that a written file is read the same again."""
    bib_str = "@misc{a, note = {Two\n  lines\n  }, title = { Title }}\n"
    entry = read_bib_string(bib_str)[0].entries[0]
    assert entry["note"] == "Two\nlines" and entry["title"] == "Title"
    again = read_bib_string(format_bib_entries([entry]))[0].entries[0]
    assert again == entry

def test_read_keeps_undefined_strings():
    bib_str = ("@string{known = {Known Journal}}\n"
               "@article{a, journal = jacm, title = known # { and } # other}\n"
               "@article{b, journal = known, month = jan}\n")
    database, skipped, undefined = read_bib_string(bib_str)
    entries = database.get_entry_dict()
    assert entries["a"]["journal"] == "jacm"
    assert entries["a"]["title"] == "Known Journal and other"
    assert entries["b"]["journal"] == "Known Journal"
    assert undefined == ["jacm", "other"]
    assert skipped == []


@pytest.mark.parametrize("bibtex,biblatex", [
    ({"ENTRYTYPE": "article", "journal": "J", "address": "Here"},
     {"ENTRYTYPE": "article", "journaltitle": "J", "location": "Here"}),
    ({"ENTRYTYPE": "phdthesis", "school": "Uni"},
     {"ENTRYTYPE": "thesis", "type": "phdthesis", "institution": "Uni"}),
    ({"ENTRYTYPE": "mastersthesis", "school": "Uni"},
     {"ENTRYTYPE": "thesis", "type": "mathesis", "institution": "Uni"}),
    ({"ENTRYTYPE": "techreport", "institution": "Lab"},
     {"ENTRYTYPE": "report", "type": "techreport", "institution": "Lab"}),
    ({"ENTRYTYPE": "misc", "archiveprefix": "arXiv", "primaryclass": "cs.IT"},
     {"ENTRYTYPE": "misc", "eprinttype": "arXiv", "eprintclass": "cs.IT"}),
])
def test_convert_both_ways(bibtex, biblatex):
    assert to_biblatex(dict(bibtex)) == biblatex
    assert to_bibtex(dict(biblatex)) == bibtex

def test_to_biblatex_keeps_existing_fields():
    entry = {"ENTRYTYPE": "techreport", "type": "Memo",
             "journal": "A", "journaltitle": "B"}
    assert to_biblatex(entry) == {"ENTRYTYPE": "report", "type": "Memo",
                                  "journal": "A", "journaltitle": "B"}

@pytest.mark.parametrize("biblatex,bibtex", [
    ({"ENTRYTYPE": "online", "url": "u", "date": "2020-07-15"},
     {"ENTRYTYPE": "misc", "url": "u", "year": "2020", "month": "jul"}),
    ({"ENTRYTYPE": "article", "date": "2020"},
     {"ENTRYTYPE": "article", "year": "2020"}),
    # a different year keeps the date
    ({"ENTRYTYPE": "article", "year": "2019", "date": "2020"},
     {"ENTRYTYPE": "article", "year": "2019", "date": "2020"}),
    # a date range is not converted
    ({"ENTRYTYPE": "article", "date": "2020/2021"},
     {"ENTRYTYPE": "article", "date": "2020/2021"}),
    ({"ENTRYTYPE": "thesis", "type": "Habilitation", "institution": "Uni"},
     {"ENTRYTYPE": "phdthesis", "type": "Habilitation", "school": "Uni"}),
    ({"ENTRYTYPE": "collection", "editor": "E"},
     {"ENTRYTYPE": "book", "editor": "E"}),
])
def test_to_bibtex(biblatex, bibtex):
    assert to_bibtex(biblatex) == bibtex
    if "month" in bibtex:
        assert isinstance(biblatex["month"], Macro)


_PAPER = {"ID": "li2020federated", "ENTRYTYPE": "article",
          "author": "Li, Tian and Sahu, Anit Kumar and Zaheer, Manzil and "
                    "Sanjabi, Maziar and Talwalkar, Ameet and Smith, Virginia",
          "title": "Federated optimization in heterogeneous networks",
          "journal": "Proceedings of Machine learning and systems",
          "pages": "429--450", "volume": "2", "year": "2020"}

def _as_type(entry, entry_type, **fields):
    entry = dict(entry, ID=entry["ID"] + "b", ENTRYTYPE=entry_type, **fields)
    if entry_type != "article":
        entry["booktitle"] = entry.pop("journal")
    return entry

@pytest.mark.parametrize("other,duplicate", [
    # a conference paper, also exported as @article with the proceedings
    (_as_type(_PAPER, "inproceedings",
              journal="Proceedings of Machine Learning and Systems"), True),
    (_as_type(_PAPER, "conference"), True),
    # the journal version of a conference paper is another work
    (_as_type(_PAPER, "inproceedings", year="2019"), False),
    (_as_type(_PAPER, "inproceedings", pages="1--12"), False),
    (_as_type(_PAPER, "inproceedings",
              journal="IEEE Transactions on Communications"), False),
    # only papers are compared across types
    (_as_type(_PAPER, "book"), False),
])
def test_duplicate_papers_of_different_types(other, duplicate):
    pairs = get_duplicate_index_pairs([_PAPER, other])
    assert pairs == ([(0, 1)] if duplicate else [])


@pytest.mark.parametrize("name,without,abbr", [
    ("Advances in Neural Information Processing Systems (NeurIPS)",
     "Advances in Neural Information Processing Systems", "NeurIPS"),
    ("Proc. IEEE Int. Conf. Commun. (ICC 2020)", "Proc. IEEE Int. Conf. Commun.",
     "ICC"),
    ("Proc. CVPR (CVPR'20)", "Proc. CVPR", "CVPR"),
    ("Proc. SIGCOMM (SIGCOMM '19)", "Proc. SIGCOMM", "SIGCOMM"),
    ("Proc. ICASSP ({ICASSP})", "Proc. ICASSP", "ICASSP"),
    ("Proc. (SysML)", "Proc.", "SysML"),
    ("Proc. (EMNLP-IJCNLP) ", "Proc.", "EMNLP-IJCNLP"),
    # braces around the whole name are kept
    ("{Advances in NIPS (NeurIPS)}", "{Advances in NIPS}", "NeurIPS"),
    # not abbreviations
    ("Proceedings (Part 1)", "Proceedings (Part 1)", None),
    ("Proceedings (Volume 2)", "Proceedings (Volume 2)", None),
    ("Proceedings (Short Papers)", "Proceedings (Short Papers)", None),
    ("Proceedings (Workshops)", "Proceedings (Workshops)", None),
    ("Name (IEEE ICC)", "Name (IEEE ICC)", None),
    ("(ICML) Proceedings", "(ICML) Proceedings", None),
    ("Proceedings", "Proceedings", None),
])
def test_split_conference_abbr(name, without, abbr):
    assert split_conference_abbr(name) == (without, abbr)

def test_remove_conference_abbr():
    entry = {"ENTRYTYPE": "inproceedings", "booktitle": "Proc. (ICC 2020)",
             "eventtitle": "Conference (ICC)", "title": "A Study (ABC)"}
    assert remove_conference_abbr(entry) == {
        "ENTRYTYPE": "inproceedings", "booktitle": "Proc.",
        "eventtitle": "Conference", "title": "A Study (ABC)"}
    # only conference papers and proceedings
    entry = {"ENTRYTYPE": "incollection", "booktitle": "Book (ABC)"}
    assert remove_conference_abbr(dict(entry)) == entry

def test_sort_by_conference_abbr():
    entries = [{"ENTRYTYPE": "inproceedings", "booktitle": "Conf. (ABC)"},
               {"ENTRYTYPE": "article", "journal": "Journal (JJ)"},
               {"ENTRYTYPE": "inproceedings", "booktitle": "Conf."},
               # an abbreviation in eventtitle counts too
               {"ENTRYTYPE": "inproceedings", "booktitle": "PMLR",
                "eventtitle": "Conference (ICML)"},
               {"ENTRYTYPE": "proceedings", "eventtitle": "Workshop"},
               {"ENTRYTYPE": "inproceedings"}]
    assert sort_by_conference_abbr(entries) == (
        [(0, "Conf. (ABC)", "ABC"), (3, "Conference (ICML)", "ICML")],
        [(2, "Conf.", None), (4, "Workshop", None)])


@pytest.mark.parametrize("title,stripped", [
    # braces that exporters add
    ("{{Deep Learning} for {MIMO}}", "Deep Learning for MIMO"),
    ("{Deep Learning for MIMO}", "Deep Learning for MIMO"),
    ("{Deep} {Learning}", "Deep Learning"),
    # braces of LaTeX stay: special characters, commands, and math
    (r"Caf{\'e} and {MIMO}", r"Caf{\'e} and MIMO"),
    ('{\\"A}rger with \\emph{Emphasis}', '{\\"A}rger with \\emph{Emphasis}'),
    ("$\\mathcal{O}(n)$ {Bounds}", "$\\mathcal{O}(n)$ Bounds"),
    ("\\{Escaped\\}", "\\{Escaped\\}"),
    ("Plain title", "Plain title"),
])
def test_strip_title_braces(title, stripped):
    assert strip_title_braces(title) == stripped
    assert strip_title_braces(stripped) == stripped

def test_strip_then_protect_acronyms():
    stripped = strip_title_braces("{{Deep} {Learning} for {MIMO}}")
    assert protect_title(stripped, TITLE_ACRONYMS) == "Deep Learning for {MIMO}"

def test_merge_entries():
    first = {"ID": "a", "ENTRYTYPE": "article", "title": "T", "pages": "1-2",
             "year": "2020"}
    second = {"ID": "b", "ENTRYTYPE": "inproceedings", "title": "T2",
              "doi": "10/x", "year": "2021"}
    merged = merge_entries(first, second, {"ENTRYTYPE": 1, "title": 0,
                                           "doi": 1, "year": 1})
    # the key of the first entry, fields from both, and pages left out
    assert merged == {"ID": "a", "ENTRYTYPE": "inproceedings", "title": "T",
                      "doi": "10/x", "year": "2021"}

def test_sort_by_month():
    entries = [{"ENTRYTYPE": "inproceedings", "booktitle": "Conf", "month": "7"},
               {"ENTRYTYPE": "inproceedings", "booktitle": "Conf"},
               # only conference papers and proceedings
               {"ENTRYTYPE": "article", "month": "1"},
               # a date with a month is a month
               {"ENTRYTYPE": "inproceedings", "date": "2020-07"},
               {"ENTRYTYPE": "inproceedings", "date": "2020"}]
    assert sort_by_month(entries) == ([(0, "Conf"), (3, "")],
                                      [(1, "Conf"), (4, "")])
    assert has_month({"month": "jul"}) and not has_month({"month": " "})

@pytest.mark.parametrize("title,acronyms", [
    (r"On Erd\H{o}s-type Results", r"On Erd\H{o}s-type Results"),
    (r"{\AA}ngstr{\"o}m Units", r"{\AA}ngstr{\"o}m Units"),
    (r"Ko{\L}odziej and the IEEE", r"Ko{\L}odziej and the {IEEE}"),
    (r"The \LaTeX{} Companion for MIMO", r"The \LaTeX{} Companion for {MIMO}"),
])
def test_protect_acronyms_keeps_latex_commands(title, acronyms):
    """The capitals of LaTeX commands, e.g., the accent `\\H`, are not
    acronyms."""
    assert protect_title(title, TITLE_ACRONYMS) == acronyms
