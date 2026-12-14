"""Abbreviate the names of journals and conferences with ISO 4."""
import functools
import logging
import re

from pyiso4 import ltwa
from pyiso4.ltwa import Abbreviate

from ..const import KEY_BOOKTITLE, KEY_ENTRYTYPE, KEYS_JOURNAL
from ..util import Macro
from .arxiv import match_arxiv_venue


def _open_utf8(file, mode="r", *args, **kwargs):
    if "b" not in mode:
        kwargs.setdefault("encoding", "utf-8")
    return open(file, mode, *args, **kwargs)

@functools.lru_cache(maxsize=None)
def get_abbreviator():
    """Load the ISO4 abbreviation list (LTWA) once, since this takes about a
    second. pyiso4 opens its UTF-8 data files with the default encoding,
    which fails on Windows (cp1252), so its open() is made to use UTF-8."""
    ltwa.open = _open_utf8
    try:
        return Abbreviate.create()
    finally:
        del ltwa.open

_RE_SPACED_DASH = re.compile(r"(\s+(?:-{1,3}|\u2013|\u2014)\s+)")
# A word that is already abbreviated, e.g., `Trans.` or the initial `A.`
_RE_ABBREVIATED_WORD = re.compile(r"(?<![\w.])[^\W\d_][\w'-]*\.(?=\s|$)")

def _placeholder(idx):
    """A word for the already abbreviated word `idx`, which pyiso4 keeps as it
    is, e.g., `Zqza`."""
    letters = ""
    while True:
        idx, rest = divmod(idx, 26)
        letters += chr(ord("a") + rest)
        if not idx:
            return "Zqz" + letters

def abbreviate_name(name):
    """Abbreviate a journal or conference name according to ISO4. Words that
    are already abbreviated are kept, e.g., in `IEEE Trans. on Wireless
    Communications`, since ISO 4 replaces the dots of a full name by commas,
    e.g., `Phys. Rev. Lett.` would become `Phys, Rev, Lett,`. So a name that
    is abbreviated stays the same. The parts of a name between dashes with
    spaces are abbreviated on their own, so that the dash stays. Names that
    pyiso4 fails on are kept, e.g., "Transactions on Different Work"."""
    parts = _RE_SPACED_DASH.split(name)
    if len(parts) > 1:
        return "".join(_part if _idx % 2 else abbreviate_name(_part)
                       for _idx, _part in enumerate(parts))
    words = _RE_ABBREVIATED_WORD.findall(name)
    words_iter = iter(range(len(words)))
    hidden = _RE_ABBREVIATED_WORD.sub(
        lambda _match: _placeholder(next(words_iter)), name)
    try:
        abbreviation = get_abbreviator()(hidden)
    except Exception:
        logging.getLogger('modernize_bib_file').warning(
            "Could not abbreviate %r, so it is kept", name)
        return name
    for _idx, _word in enumerate(words):
        abbreviation = re.sub(r"\b{}\b".format(_placeholder(_idx)),
                              lambda _match: _word, abbreviation, count=1)
    # pyiso4 removes the commas of a name and replaces its dots by commas,
    # e.g., of an abbreviated word that is not found above, so a comma shows
    # a name that is already abbreviated
    if "," in abbreviation or any(_placeholder(_idx) in abbreviation
                                  for _idx in range(len(words))):
        return name
    return abbreviation

def abbreviate_journalname(entry):
    """Return a copy of the entry with its journal, or the conference of
    @inproceedings, abbreviated. arXiv as the journal is kept, and so are
    abbreviations (`Macro`), e.g., `IEEE_J_IT`."""
    entry = entry.copy()
    if entry[KEY_ENTRYTYPE] == "inproceedings":
        conf = entry.get(KEY_BOOKTITLE, False)
        if conf and not isinstance(conf, Macro):
            entry[KEY_BOOKTITLE] = abbreviate_name(conf)
    for _key in KEYS_JOURNAL:
        journal = entry.get(_key, False)
        if (not journal or isinstance(journal, Macro)
                or match_arxiv_venue(journal)):
            continue
        entry[_key] = abbreviate_name(journal)
    return entry
