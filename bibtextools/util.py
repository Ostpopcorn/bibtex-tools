import logging
import re
from collections import Counter, OrderedDict

import bibtexparser
from bibtexparser.bparser import BibTexParser
from bibtexparser.bwriter import BibTexWriter
from bibtexparser.bibdatabase import BibDatabase, BibDataString

from .const import KEY_ID

def parse_abbr_string(abbr_str):
    """Return the abbreviations (`@string`) of the content of a bib file."""
    parser = BibTexParser(homogenize_fields=True, common_strings=True)
    abbr_database = bibtexparser.loads(abbr_str, parser=parser)
    return abbr_database.strings

def load_abbr(abbr_file, encoding="utf-8"):
    with open(abbr_file, encoding=encoding) as _abbr_file:
        return parse_abbr_string(_abbr_file.read())

def strip_comments(bib_str):
    """Remove `%` comments between the fields of an entry, e.g., a commented
    out field, which make bibtexparser silently skip the entry. Commented
    lines between entries are removed as well. Field values are not changed.
    """
    stripped = []
    depth = 0
    in_quotes = False
    idx = 0
    while idx < len(bib_str):
        char = bib_str[idx]
        if char == "%" and not in_quotes and bib_str[idx-1] != "\\":
            _line_start = bib_str.rfind("\n", 0, idx) + 1
            if depth == 1 or (depth == 0 and
                              not bib_str[_line_start:idx].strip()):
                idx = bib_str.find("\n", idx)
                if idx < 0:
                    break
                continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth = max(depth-1, 0)
            if depth == 0:
                in_quotes = False
        elif char == '"' and depth == 1:
            in_quotes = not in_quotes
        stripped.append(char)
        idx += 1
    return "".join(stripped)

_RE_ENTRY_HEAD = re.compile(r'^[ \t]*@[ \t]*(\w+)[ \t]*(?P<open>[{(])\s*(?P<id>[^\s,{}]+)\s*,',
                            re.MULTILINE)
_RE_COMMENT_HEAD = re.compile(r'^[ \t]*@[ \t]*comment[ \t]*\{',
                              re.MULTILINE | re.IGNORECASE)

_RE_BRACE = re.compile(r'[{}]')

def _find_closing_brace(bib_str, idx):
    """Return the index after the brace that closes the one before `idx`."""
    depth = 1
    for _match in _RE_BRACE.finditer(bib_str, idx):
        depth += 1 if _match.group() == "{" else -1
        if depth == 0:
            return _match.end()
    return len(bib_str)

def _comment_spans(bib_str):
    return [(_match.start(), _find_closing_brace(bib_str, _match.end()))
            for _match in _RE_COMMENT_HEAD.finditer(bib_str)]

def get_entry_spans(bib_str):
    """Return the ID, start, and end index of all entries that start on a
    new line in a bib string. Unlike a full parser, this does not depend on
    the content of the entries being valid."""
    comment_spans = _comment_spans(bib_str)
    heads = []
    for _match in _RE_ENTRY_HEAD.finditer(bib_str):
        if _match.group(1).lower() in ("comment", "preamble", "string"):
            continue
        if any(_start < _match.start() < _end
               for _start, _end in comment_spans):
            continue
        heads.append(_match)
    spans = []
    for _idx, _match in enumerate(heads):
        _next = heads[_idx+1].start() if _idx+1 < len(heads) else len(bib_str)
        _end = len(bib_str[:_next].rstrip())
        if _match.group("open") == "{":
            _end = min(_find_closing_brace(bib_str, _match.end("open")), _end)
        spans.append((_match.group("id"), _match.start(), _end))
    return spans

_RE_STRING_HEAD = re.compile(
    r'^[ \t]*@[ \t]*string[ \t]*(?P<open>[{(])\s*(?P<name>[^\s=,{}()"#%]+)\s*=',
    re.MULTILINE | re.IGNORECASE)

def _find_closing_paren(bib_str, idx):
    """Return the index after the parenthesis that closes `@string(` before
    `idx`, outside of braces and quotes."""
    depth = 0
    in_quotes = False
    for _idx in range(idx, len(bib_str)):
        _char = bib_str[_idx]
        if _char == "{":
            depth += 1
        elif _char == "}":
            depth = max(depth-1, 0)
        elif _char == '"' and depth == 0:
            in_quotes = not in_quotes
        elif _char == ")" and depth == 0 and not in_quotes:
            return _idx + 1
    return len(bib_str)

def get_string_spans(bib_str):
    """Return the name, start, and end index of all abbreviations
    (`@string`) that start on a new line in a bib string, outside of
    `@comment`."""
    comment_spans = _comment_spans(bib_str)
    spans = []
    for _match in _RE_STRING_HEAD.finditer(bib_str):
        if any(_start < _match.start() < _end
               for _start, _end in comment_spans):
            continue
        if _match.group("open") == "{":
            _end = _find_closing_brace(bib_str, _match.end("open"))
        else:
            _end = _find_closing_paren(bib_str, _match.end("open"))
        spans.append((_match.group("name"), _match.start(), _end))
    return spans

# Field names as the parser uses them, see `parse_bib_string`
_FIELD_ALIASES = {k: v for k, v in BibTexParser().alt_dict.items()
                  if k != "keywords"}
_RE_FIELD_NAME = re.compile(r'[^\s=,{}()"#%]+')
_RE_BARE_VALUE = re.compile(r'[^\s,#{}()"%]+')

def _skip_space(bib_str, idx, end):
    """Skip whitespace and `%` comments."""
    while idx < end:
        if bib_str[idx].isspace():
            idx += 1
        elif bib_str[idx] == "%":
            _newline = bib_str.find("\n", idx, end)
            idx = end if _newline < 0 else _newline + 1
        else:
            break
    return idx

def _skip_value_part(bib_str, idx, end):
    """Return the index after a braced, quoted, or bare value."""
    if bib_str[idx] == "{":
        return min(_find_closing_brace(bib_str, idx+1), end)
    if bib_str[idx] == '"':
        depth = 0
        for idx in range(idx+1, end):
            if bib_str[idx] == '"' and depth == 0:
                return idx + 1
            depth += {"{": 1, "}": -1}.get(bib_str[idx], 0)
        return end
    _match = _RE_BARE_VALUE.match(bib_str, idx, end)
    return _match.end() if _match else idx

def get_field_spans(bib_str, start=0, end=None):
    """Return the fields of the entry between `start` and `end` of a bib
    string, as name -> (start, end, value start, value end), by the field
    names that the parser uses. A field spans from its name to the end of
    its value. Unlike a full parser, this does not depend on the fields being
    on separate lines, and skips `%` comments between fields."""
    if end is None:
        end = len(bib_str)
    spans = {}
    _match = _RE_ENTRY_HEAD.match(bib_str, start, end)
    idx = bib_str.find(",", _match.end("id") if _match else start, end)
    while 0 <= idx < end:
        idx = _skip_space(bib_str, idx+1, end)
        _name = _RE_FIELD_NAME.match(bib_str, idx, end)
        if not _name:
            break
        idx = _skip_space(bib_str, _name.end(), end)
        if idx >= end or bib_str[idx] != "=":
            break
        idx = value_start = value_end = _skip_space(bib_str, idx+1, end)
        # a value can be a concatenation, e.g., "IEEE " # jnl
        while idx < end:
            value_end = _skip_value_part(bib_str, idx, end)
            if value_end == idx:
                break
            idx = _skip_space(bib_str, value_end, end)
            if idx < end and bib_str[idx] == "#":
                idx = _skip_space(bib_str, idx+1, end)
            else:
                break
        _key = _name.group().lower()
        spans[_FIELD_ALIASES.get(_key, _key)] = (_name.start(), value_end,
                                                 value_start, value_end)
        idx = _skip_space(bib_str, value_end, end)
        if idx >= end or bib_str[idx] != ",":
            break
    return spans

def get_entry_ids(bib_str):
    """Return the IDs of all entries that start on a new line in a bib
    string. Unlike a full parser, this does not depend on the content of the
    entries being valid."""
    return [_id for _id, _start, _end in get_entry_spans(bib_str)]

def _read_abbr(abbr, encoding="utf-8"):
    if abbr is None or isinstance(abbr, dict):
        return abbr
    return load_abbr(abbr, encoding=encoding)

class _KeepUndefined(OrderedDict):
    """Abbreviations (`@string`), where an undefined name is kept between
    markers and listed in `undefined`, instead of failing."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.undefined = []

    def __missing__(self, name):
        if name not in self.undefined:
            self.undefined.append(name)
        return _UNDEFINED_MARK.format(name)

# An undefined abbreviation in a value, until it is a `Macro` or text
_UNDEFINED_MARK = "{}"
_RE_UNDEFINED_MARK = re.compile("([^]*)")
# Bare names in values, i.e., abbreviations, with the case of the file
_RE_BARE_NAME = re.compile(r'[=#]\s*([^\W\d][^\s,#{}()"=%]*)')

def _keep_undefined(value, names):
    """The value with its undefined abbreviations: a `Macro` if it is one,
    which is written without braces, or their names as text."""
    match = _RE_UNDEFINED_MARK.fullmatch(value)
    if match:
        return Macro(names.get(match.group(1), match.group(1)))
    return _RE_UNDEFINED_MARK.sub(
        lambda m: names.get(m.group(1), m.group(1)), value)

def _parse(bib_str, abbr, source, keep_undefined):
    logger = logging.getLogger('load_bib_file')
    bib_str = strip_comments(bib_str)
    parser = BibTexParser(homogenize_fields=True, common_strings=True,
                          ignore_nonstandard_types=False)
    parser.alt_dict.pop("keywords")
    if abbr is not None:
        parser.bib_database.strings.update(abbr)
    if keep_undefined:
        parser.bib_database.strings = _KeepUndefined(
            parser.bib_database.strings)
    bib_database = bibtexparser.loads(bib_str, parser=parser)
    undefined = list(getattr(parser.bib_database.strings, "undefined", []))
    names = {}
    if undefined:
        for _name in _RE_BARE_NAME.findall(bib_str):
            names.setdefault(_name.lower(), _name)
    # Without whitespace around the values, e.g., a line break before the
    # closing brace, which bibtexparser only keeps sometimes, so that reading
    # a written file again gives the same values
    for _entry in bib_database.entries:
        for _key, _value in _entry.items():
            if isinstance(_value, str):
                _value = _value.strip()
                if undefined and "" in _value:
                    _value = _keep_undefined(_value, names)
                _entry[_key] = _value
    skipped = (Counter(get_entry_ids(bib_str))
               - Counter([x[KEY_ID] for x in bib_database.entries]))
    if skipped:
        logger.warning("Could not read %d entries from %s. They are NOT "
                       "included in the result. Check them for syntax "
                       "errors, e.g., a missing comma between fields: %s",
                       sum(skipped.values()), source,
                       ", ".join(skipped.elements()))
    undefined = sorted(names.get(_name, _name) for _name in undefined)
    return bib_database, list(skipped.elements()), undefined

def parse_bib_string(bib_str, abbr=None, source="<string>",
                     return_skipped=False):
    """Parse the content of a bib file. The abbreviations `abbr`, e.g., from
    `load_abbr`, are expanded in addition to the common strings, without
    changing the strings of later calls. An undefined abbreviation raises
    `bibtexparser.bibdatabase.UndefinedString`. Entries that cannot be read
    are listed in a warning, and returned if `return_skipped` is set."""
    bib_database, skipped, _undefined = _parse(bib_str, abbr, source, False)
    if return_skipped:
        return bib_database, skipped
    return bib_database

def read_bib_string(bib_str, abbr=None, source="<string>"):
    """Parse the content of a bib file like `parse_bib_string`, but keep an
    undefined abbreviation (`@string`) instead of failing: a value that is
    one is a `Macro` with its name, which is written without braces, and
    its name is text in a longer value. Returns the database, the IDs of the
    entries that could not be read, and the sorted names of the undefined
    abbreviations."""
    return _parse(bib_str, abbr, source, True)

def read_strings(sources, abbr=None):
    """Read the abbreviations (`@string`) of the sources, a list of
    `(name, text)` of bib files, as if they were one file: a definition can
    use the ones before it, also from an earlier file, and the last
    definition of a name is used for all files. The abbreviations `abbr`,
    e.g., from `load_abbr`, come before all files.

    Returns the definitions, the texts of the sources with their definitions
    blanked out (so that the positions stay), the number of definitions of
    each source, and the names that are defined with different values, each
    with a list of `(index of the source or None for abbr, value)`."""
    parser = BibTexParser(homogenize_fields=True, common_strings=True,
                          ignore_nonstandard_types=False)
    parser.expect_multiple_parse = True
    strings = _KeepUndefined(parser.bib_database.strings)
    parser.bib_database.strings = strings
    definitions = OrderedDict()
    names = {}
    for _name, _value in (abbr or {}).items():
        strings[_name.lower()] = _value
        definitions.setdefault(_name.lower(), []).append((None, _value))
    texts, counts = [], []
    for _src_idx, (_source, _text) in enumerate(sources):
        spans = get_string_spans(_text)
        for _name, _start, _end in spans:
            _key = _name.lower()
            _before = strings.pop(_key, None)
            parser.parse(_text[_start:_end])
            if _key not in strings:
                # Not readable, e.g., with a missing quote
                if _before is not None:
                    strings[_key] = _before
                continue
            _value = _RE_UNDEFINED_MARK.sub(lambda m: m.group(1),
                                            strings[_key])
            strings[_key] = _value
            definitions.setdefault(_key, []).append((_src_idx, _value))
            names.setdefault(_key, _name)
        _blanked = list(_text)
        for _name, _start, _end in spans:
            _blanked[_start:_end] = re.sub(r"[^\n]", " ", _text[_start:_end])
        texts.append("".join(_blanked))
        counts.append(len(spans))
    defined = OrderedDict((_key, strings[_key]) for _key in definitions)
    conflicts = OrderedDict(
        (names.get(_key, _key), _defs) for _key, _defs in definitions.items()
        if len(set(_value for _idx, _value in _defs)) > 1)
    return defined, texts, counts, conflicts

def load_bib_file(bib_file, abbr=None, encoding="utf-8"):
    abbr = _read_abbr(abbr, encoding=encoding)
    with open(bib_file, encoding=encoding) as _bib_file:
        bib_str = _bib_file.read()
    return parse_bib_string(bib_str, abbr=abbr, source=bib_file)


class Macro(str):
    """A value that is written without braces, since it is the name of a
    string that the style defines, e.g., the month `nov`. It is the name as
    a string otherwise."""

def _for_writer(entry):
    """The entry with each `Macro` as a string of bibtexparser, which it
    writes without braces."""
    if not any(isinstance(_value, Macro) for _value in entry.values()):
        return entry
    return {_key: _bare(_value) if isinstance(_value, Macro)
            else _value for _key, _value in entry.items()}

def _bare(name):
    """A string of bibtexparser with the case of `name`, which it would
    lower otherwise."""
    string = BibDataString(None, name)
    string.name = str(name)
    return string

def get_bib_writer(order_entries_by=(KEY_ID,)):
    writer = BibTexWriter()
    writer.order_entries_by = order_entries_by
    writer.add_trailing_comma = True
    writer.indent = "\t"  # "  "
    return writer

def format_bib_entries(entries, order_entries_by=(KEY_ID,)):
    """Return the content of a bib file with the given entries."""
    clean_database = BibDatabase()
    clean_database.entries = [_for_writer(_entry) for _entry in entries]
    return get_bib_writer(order_entries_by).write(clean_database)

def write_bib_database(entries, out_file, encoding="utf-8",
                       order_entries_by=(KEY_ID,)):
    with open(out_file, 'w', encoding=encoding) as _out_file:
        _out_file.write(format_bib_entries(entries, order_entries_by))

def getnames(names):
    """This function is a slight modification of the function from bibtexparser
    `bibtexparser.customization.getnames`.
    """
    tidynames = []
    for namestring in names:
        namestring = namestring.strip()
        if len(namestring) < 1:
            continue
        if ',' in namestring:
            namesplit = namestring.split(',', 1)
            last = namesplit[0].strip()
            firsts = [i.strip() for i in namesplit[1].split()]
        elif namestring[0] == "{" and namestring[-1] == "}":
            tidynames.append(namestring)
            continue
        else:
            #shielded_names = re.findall(r'[{].*?[}]', namestring)
            shielded_names = re.findall(r'(\s|^)([{].*?[}])', namestring)
            if shielded_names:
                last = shielded_names.pop()
                last = last[1]
                if namestring.endswith(last):
                    firsts = namestring[:-len(last)].split()
                else:
                    firsts = [last]
                    last = namestring[len(last):] #removeprefix in Python 3.9+
            else:
                namesplit = namestring.split()
                last = namesplit.pop()
                firsts = [re.sub(r"\.(?=\w)", ". ", i) for i in namesplit]
        if last in ['jnr', 'jr', 'junior']:
            last = firsts.pop()
        for item in firsts:
            if item in ['ben', 'van', 'der', 'de', 'la', 'le']:
                last = firsts.pop() + ' ' + last
        if not firsts:
            tidynames.append(last)
        else:
            tidynames.append(last + ", " + ' '.join(firsts))
    return tidynames
