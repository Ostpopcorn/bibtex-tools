"""Protect titles with braces, so that bibliography styles keep their case,
e.g., `{IEEE}` instead of "Ieee"."""
import re

from ..const import KEY_TITLE
from ..util import Macro

#: Keep the titles as they are
TITLE_KEEP = "keep"
#: Put braces around acronyms, e.g., `The {IEEE} Standard`
TITLE_ACRONYMS = "acronyms"
#: Put braces around the whole title, e.g., `{The IEEE Standard}`
TITLE_WHOLE = "whole"
TITLE_MODES = (TITLE_KEEP, TITLE_ACRONYMS, TITLE_WHOLE)

# An acronym, also with hyphens, e.g., `IEEE` and `COVID-19`, a word with
# capitals inside, e.g., `mmWave`, or math
_RE_ACRONYM = re.compile(r'((?:[0-9A-Z]+-)*[0-9A-Z]+\b)|([a-zA-Z]+[A-Z0-9]+[a-zA-Z\b]*)|(\$[\w\\+-=]*\$)')
_RE_DOUBLE = re.compile(r'\{{2}((?:\{??[^\{]*?))\}{2}')
_RE_INNER = re.compile(r'\{((?:\{??[^\{]*?))\}')

def _surrounded_by_curly(title):
    return title.startswith(r"{") and title.endswith(r"}")

def is_wrapped(title):
    """Whether one pair of braces encloses the whole title, e.g.,
    `{A Title}`, but not `{A} and {B}`."""
    if not _surrounded_by_curly(title):
        return False
    depth = 0
    for _idx, _char in enumerate(title):
        if _idx > 0 and title[_idx-1] == "\\":
            continue
        depth += {"{": 1, "}": -1}.get(_char, 0)
        if depth == 0:
            return _idx == len(title) - 1
    return False

# A LaTeX command, e.g., the accent `\H` in `Erd\H{o}s` or `\AA`, which is
# not an acronym
_RE_COMMAND = re.compile(r'\\[A-Za-z]+')

def _command_placeholder(idx):
    """A command of lowercase letters for the command `idx`, which is not an
    acronym, e.g., `\\zqzaab`."""
    letters = ""
    for _ in range(3):
        idx, rest = divmod(idx, 26)
        letters = chr(ord("a") + rest) + letters
    return "\\zqz" + letters

def _shield_acronyms(title):
    commands = _RE_COMMAND.findall(title)
    names = iter(range(len(commands)))
    _shielded = _RE_COMMAND.sub(lambda _match: _command_placeholder(next(names)),
                                title)
    _shielded = _RE_ACRONYM.sub(r'{\g<0>}', _shielded)
    _shielded = _RE_DOUBLE.sub(r'{\g<1>}', _shielded)
    for _idx, _command in enumerate(commands):
        _shielded = _shielded.replace(_command_placeholder(_idx), _command, 1)
    return _shielded

def protect_acronyms(title):
    """Put braces around the acronyms of a title, e.g., `IEEE`, `5G`,
    `A-BC`, and `mmWave`, and around math. Braces around the whole title are
    removed, unless they are the braces of an acronym, e.g., of `{GANs}`, so
    that protecting a title again changes nothing."""
    _shielded = _shield_acronyms(title)
    _without_inner = _RE_INNER.sub(r"\g<1>", _shielded)
    _remove_curly_w_acros = _surrounded_by_curly(_without_inner)
    _remove_curly_wo_acros = ((len(_RE_INNER.findall(_shielded)) == 1)
                              and _surrounded_by_curly(title))
    if ((_remove_curly_w_acros or _remove_curly_wo_acros)
            and _shield_acronyms(_shielded[1:-1]) == _shielded[1:-1]):
        _shielded = _shielded[1:-1]
    return _shielded

def protect_title(title, mode):
    """Protect a title in a mode of `TITLE_MODES`. Braces inside the title,
    e.g., around an acronym or of `{\\"a}`, are kept."""
    if mode not in TITLE_MODES:
        raise ValueError("Unknown way to protect titles: {}".format(mode))
    if mode == TITLE_ACRONYMS:
        return protect_acronyms(title)
    if mode == TITLE_WHOLE and title.strip() and not is_wrapped(title):
        return "{" + title + "}"
    return title

# A command before a brace, whose argument the brace starts, e.g., `\emph`
# or `\"`
_RE_COMMAND_END = re.compile(r'\\(?:[a-zA-Z]+\s*|[^a-zA-Z\s])$')

def strip_title_braces(title):
    """Remove the braces that only protect the case of a title, which some
    exporters add, e.g., `{{Deep Learning} for {MIMO}}` becomes `Deep
    Learning for MIMO`. Braces of LaTeX stay: around a special character,
    e.g., `{\\"a}`, of the argument of a command, e.g., `\\emph{word}`,
    and in math."""
    out = []
    kept = []  # for each open brace, whether it is kept
    in_math = False
    idx = 0
    while idx < len(title):
        char = title[idx]
        if char == "\\" and idx + 1 < len(title):
            # a command or an escaped character, e.g., `\{`
            end = idx + 1
            if title[end].isalpha():
                while end < len(title) and title[end].isalpha():
                    end += 1
            else:
                end += 1
            out.append(title[idx:end])
            idx = end
            continue
        if char == "$":
            in_math = not in_math
        elif char == "{" and not in_math:
            keep = (title[idx+1:idx+2] == "\\"
                    or bool(_RE_COMMAND_END.search("".join(out[-3:]))))
            kept.append(keep)
            if not keep:
                idx += 1
                continue
        elif char == "}" and not in_math and kept:
            if not kept.pop():
                idx += 1
                continue
        out.append(char)
        idx += 1
    return "".join(out)

def strip_title_braces_in_entry(entry):
    """Remove the braces that only protect the case of the title of an entry
    with `strip_title_braces`. A title that is an abbreviation (`Macro`) is
    kept."""
    if KEY_TITLE in entry and not isinstance(entry[KEY_TITLE], Macro):
        entry[KEY_TITLE] = strip_title_braces(entry[KEY_TITLE])
    return entry

def protect_title_in_entry(entry, mode):
    """Protect the title of an entry in a mode of `TITLE_MODES`. A title that
    is an abbreviation (`Macro`) is kept."""
    if KEY_TITLE in entry and not isinstance(entry[KEY_TITLE], Macro):
        entry[KEY_TITLE] = protect_title(entry[KEY_TITLE], mode)
    return entry
