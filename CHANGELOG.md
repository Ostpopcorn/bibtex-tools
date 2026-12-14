# Changelog
All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](http://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](http://semver.org/spec/v2.0.0.html).

## Unreleased
### Added
- Web app: Upload, Paste, drop, and Ctrl+V take bib files and the `.bbl` file
  alike and tell them apart by their content, e.g., a `.bbl` file in the
  Upload of the bib files. The `.bbl` file is shown under LaTeX files.
- The `@string` definitions of all bib files are used for all of them, like
  `\bibliography{IEEEabbr,refs}` in LaTeX, so a file of abbreviations, e.g.,
  `IEEEabbr.bib`, is opened like any bib file. If a name is defined with
  different values, the last definition is used, with an error. In the web
  app, a file with only definitions shows their number, and the setting
  _Expand `@string` abbreviations_ with its own file is gone. In Python, use
  `util.read_strings`, which the pipeline uses.
- Web app: _Remove extra braces_, under the titles, removes the braces that
  only keep the case, e.g., `{{Deep} {Learning}}` becomes `Deep Learning`,
  before the titles are protected as chosen. The braces of LaTeX commands
  and math stay, e.g., `{\"a}`. In Python, use `titles.strip_title_braces` or
  the option `strip_title_braces` of the pipeline.
- Web app: merge a pair of duplicate entries field by field. _Merge fields…_
  in the dialog of duplicates lists the fields of both entries. Each field
  takes the value of one entry or is left out, and a value that both entries
  have is shown once. _Select all_ above an entry takes all of its fields and
  leaves out the others. The entry with the chosen key is kept, and the other
  one is removed. In Python, use `duplicates.merge_entries` or a
  `MergeDecision` of the pipeline.
- Web app: a warning when some conference papers have a month and some do
  not, which lists both, like the one for the abbreviations of conferences.
  In Python, use `venues.has_month` and `venues.sort_by_month`.
- Web app: the bib files and the `.bbl` file are at the top of the panel on
  the left, which stands out from the settings below
  them, with Upload and Paste for each. Share settings is at the end of the
  settings, next to Reset all settings.
- Web app: a switch in the top bar between the original, both side by side,
  and the preview, like in TeX Tools, with the fold button next to it. A pane
  that is shown again starts at the entry that was shown, or the next one
  for a removed entry, and the view is remembered. The parts of the top bar
  are spread evenly, and in smaller windows the search moves to a second row
  first, and then the views show only their icons.
- Add a web app, which runs all commands in the browser with a live preview
  of the result next to the original. It can be built with `web/build.py` and
  is published with GitHub Pages.
- Add `pipeline` module, which runs the steps of all commands at once on the
  content of bib files, without asking for input. It keeps track of where each
  entry comes from and which fields changed.
- Add `util.parse_bib_string`, `util.parse_abbr_string`,
  `util.format_bib_entries`, `util.get_entry_spans`, and
  `util.get_field_spans`, which work on strings instead of files.
- Add a `resolver` argument to `remove_duplicate_entries`, a function that
  decides which entry of a pair of duplicate entries to remove.
- Add `modernize_bib_file.modernize_entry`,
  `filter_bib_file.filter_cited_entries`, and
  `filter_bib_file.parse_bbl_keys`.
- In the removal of duplicate entries, typing `0` will continue the process
  without deletig any of the two entries. A skipped pair is not asked about
  again.
- Add `KEY_DATE`, `KEY_DOI`, and `KEY_ISBN` keywords to constants
- Add `--arxiv-style` option to `modernize`, which writes all arXiv preprints
  as `@misc` with the ID in the `eprint` field (`eprint`), like arXiv exports
  them, or as `@article` with `arXiv preprint arXiv:<ID>` as journal
  (`journal`), like Google Scholar exports them. Preprints from DBLP (`CoRR`),
  ADS, and arXiv DOIs are recognized as well. Published papers with an eprint
  are not changed. In Python, use `modernize_entry(..., arxiv_style=...)` or
  `convert_arxiv_style`.
- Add new `filter-cited` command that keeps only the entries of a bib file
  that are cited in a `.bbl` file (biblatex/biber or BibTeX). Entries that
  cited entries refer to, e.g., via `crossref` or `xdata`, are kept as well.
  It filters several bib files at once, and with `--remove-duplicates` or
  `-i`, it removes duplicates of the cited entries so that every cited key
  stays: the kept entry takes over the cited key of the removed one, or gets
  it in its `ids` field if both keys are cited (biblatex). With BibTeX, both
  entries are kept then. Of different entries with the same key, the first
  one is kept. In Python, use `filter_bib_file.resolve_cited_duplicates`.
- Add the `core` package with the steps of all commands as independent
  functions, one module per topic: `fields`, `titles`, `arxiv`, `journals`,
  `latex`, `keys`, `duplicates`, and `cited`. Each function takes only its own
  settings. The command modules use them and keep their names.
- Add `core.titles.protect_title` with three ways to protect titles: keep
  them (`keep`), braces around acronyms (`acronyms`), or braces around the
  whole title (`whole`).
- Add `core.venues`, for the abbreviations of conferences in parentheses at
  the end of `booktitle` and `eventtitle`, e.g., `Advances in Neural
  Information Processing Systems (NeurIPS)`, also with a year, e.g.,
  `(ICC 2020)`. `remove_conference_abbr` removes them from conference papers
  and proceedings, and `sort_by_conference_abbr` sorts the entries into those
  with and without one. `(Part 1)` and `(Workshops)` are not abbreviations.
  `PipelineOptions.conference_abbr` is `"keep"` or `"remove"`.
- Web app: a switch for the abbreviations of conferences, Keep or Remove. If
  some conference papers of the output have one and some do not, a warning
  above the switch opens a list of both, side by side, where a click on a
  key shows its entry.
- Web app: _Reset all settings_ at the end of the settings, which asks
  first. The files stay open, and a loaded `.bbl` or abbreviation file is
  used again.
- Web app: a clear button in the search box, in all browsers. The head of
  the settings hides them, like the bar on the left shows them: the title,
  the button, and the space between them.
- Web app: a fold button in the top bar, which folds the runs of unchanged
  entries in both panes, so that you see only what changes. An entry is
  unchanged if nothing in it is highlighted: its key, type, and fields are
  the same. Possible duplicates and removed entries are always shown. A click
  on a fold shows its entries, and the search finds the folded entries too.
  The number of changed entries above the preview counts the same entries,
  now also those with only a new type.
- Web app: a fuzzy search in both panes at once, in the top bar (Ctrl+F). It
  finds the entries with all the words of the query in any order, as a part
  of a word or with a typo, without regard to case, accents, and LaTeX, e.g.,
  "erdos" finds `Erd{\H o}s`. The spyglass button next to it shows only the
  entries that match on both sides (the default), or all entries. The words
  that match are marked, and Enter shows the next match at the same height
  on both sides.
- Web app: a switch at the top of the settings between output for biblatex
  and for BibTeX. In BibTeX mode, the settings that BibTeX styles cannot use
  are off, with the reason on hover: arXiv preprints as `@misc` with
  `eprint`, and the arXiv categories. They keep their value for biblatex. A
  loaded `.bbl` file sets the output to its backend.
- Months for BibTeX are written as the abbreviations that BibTeX styles
  define, without braces, e.g., `{August}`, `{aug}`, and `{8}` as `aug`, which
  the style prints in its own way, e.g., as "Aug." or "August". This is the
  month setting in BibTeX mode (`core.fields.BIBTEX_FIELD_CLEANERS`), and the
  month of a converted `date`. In braces, `{aug}` was printed as it is. The
  new `util.Macro` is a value that is written without braces.
- Add the `output` option to `PipelineOptions` ("biblatex" or "bibtex"),
  which decides whether the other cited keys of a duplicate go into `ids`
  (biblatex only). By default, the backend of the `.bbl` file decides.
- Add `core.formats` with `to_biblatex` and `to_bibtex`, which convert the
  fields and entry types, e.g., `journal` and `journaltitle`, `@phdthesis`
  and `@thesis`, `@misc` and `@online`, and `year` and `month` from `date`.
  In the pipeline, `convert_fields` converts to the output. In the web app,
  it is the first setting of Fields: "Convert to biblatex fields", or
  "Convert to BibTeX fields" in BibTeX mode.
- Add `util.read_bib_string`, which keeps an undefined abbreviation
  (`@string`) instead of failing, and lists it. A value that is one is
  written as it is, e.g., `journal = IEEE_J_IT`, so that it still works with
  the file of its definition in LaTeX, and its name is text in a longer
  value.
- Add an `among` argument to `get_duplicate_index_pairs`, which only searches
  the pairs with one of the given entries, e.g., the cited ones, and
  `get_duplicate_index_pairs_of`, which also searches the duplicates of
  their duplicates, up to groups of `MAX_DUPLICATES` (5) copies.

### Changed
- Python 3.11 or newer is required. Python 3.8 to 3.10 are no longer
  supported.
- Web app: the settings are in a sidebar on the left, which can be hidden to
  a bar. Every setting works on its own, instead of in groups that were
  switched on and off, e.g., ISO 4 journal names without the other steps of
  `modernize`. Titles have one setting: Keep, Acronyms, or Whole title. The
  review of duplicate entries shows how many pairs are decided. Saved
  settings and shared links of the earlier version still work.
- Web app: the settings of arXiv and eprints are in one section, including
  removing "arXiv:" from eprints.
- In the pipeline, the settings `shield_title`, `replace_ids`, and
  `rename_duplicate_ids` are now `titles`, `generate_keys`, and
  `rename_duplicate_keys`. Each step runs on its own, see
  `pipeline.entry_steps`.
- Protecting whole titles (`modernize --shield_title`) puts one pair of braces
  around the title, e.g., `{A Mathematical Theory}` instead of
  `{{A} Mathematical Theory}`.
- Generated keys use the last name of the first author also if the names are
  written as "First Last".
- Move `DEFAULT_REMOVE` from the command line modules to `const`.
- Finding duplicate entries is several times faster for large bib files. The
  duplicates are found only once instead of after every removed entry, and
  titles are compared with a quick upper bound of their similarity first.
- When renaming duplicate IDs in `clean` and `combine`, the first entry keeps
  its ID, e.g., `key` and `key:b` instead of `key:a` and `key:b`. BibTeX and
  biber use the first entry as well, so citations of `key` keep working. New
  IDs no longer collide with existing ones, and the renamed IDs are shown as a
  warning.
- Duplicate entries are no longer removed by default in `clean`, `modernize`,
  and `combine`, so entries are only removed when this is intended. The
  `--force` option is replaced by `--remove-duplicates`, which removes the
  entry with less fields of each pair, and `-i`/`--interactive`, which asks for
  each pair (the previous default).
- The `force` argument of `remove_duplicate_entries` is replaced by
  `interactive` (default `False`), and the `force` argument of the main
  functions by `remove_duplicates` and `interactive` (both default `False`).

### Fixed
- Running the tools again on their own output no longer changes it:
  - ISO 4 abbreviations (`modernize --iso4`) keep journal names that are
    already abbreviated. Before, pyiso4 turned their dots into commas, e.g.,
    `IEEE Trans. Inf. Theory` became `IEEE Trans, Inf, Theory`, and the
    commas were dropped the next time. A name with a spaced dash is
    abbreviated on both sides of the dash, e.g., `J. Phys. A - Math. Gen.`
    instead of `J. Phys. A- Math. Gen.`.
  - The values of fields are read without spaces and line breaks at their
    ends, so a value that ends with a line break is not changed the second
    time.
  - Protecting the acronyms of titles no longer adds and removes the braces
    around a title in turns, e.g., `{GANs}`, and keeps LaTeX commands, e.g.,
    `{Erd\H{o}s}`, `\AA`, and `\L`, which it broke before.
  - Names with hyphenated initials stay together, e.g., `J.-P.` instead of
    `J. -P.`.
- Protecting the acronyms of titles puts one pair of braces around
  acronyms with hyphens, e.g., `{A-BC}` and `{COVID-19}` instead of
  `{A}-{BC}` and `{COVID}-{19}`.
- Web app: a bare value, e.g., `month = aug`, is marked as changed from the
  same text in braces, `{aug}`, since BibTeX reads them differently.
- Web app: in short windows, e.g., a zoomed in browser, the settings scroll
  by themselves again, with their own scrollbar. Before, they made the page
  taller, and newer versions of Chrome did not scroll the page with the
  mouse over them.
- Duplicate entries of different types are found if both are papers, e.g., a
  conference paper as `@inproceedings` and as `@article` with the
  proceedings as journal, like Google Scholar exports it. They must be from
  the same year, in a similar venue, and have similar pages if both have
  pages, so that the journal version of a conference paper is kept.
- Web app: an undefined abbreviation (`@string`) no longer stops the preview.
  It is kept as it is, e.g., `journal = IEEE_J_IT`, and listed in a warning.
- Replacing unicode characters (`clean`, `replace_unicode_in_entry`) converts
  only the non-ASCII characters, e.g., `é` to `{\'e}`, and a bare `&`, `%`,
  or `#` outside of math. Before, it removed all braces, e.g., of shielded
  titles and acronyms like `{IEEE}`, and changed ASCII characters, e.g.,
  `Newton's` to `Newton\textquotesingle s` and `_` in URLs and DOIs to `\_`.
  The fields `url`, `doi`, `eprint`, and `file` are no longer changed.
- Cleaning the `eprint` field removes only the prefix `arXiv:`. Before,
  letters of `arXiv:` were removed from both ends, e.g., `arXiv:astro-ph/0601001`
  became `stro-ph/0601001`.
- `modernize --iso4` no longer abbreviates arXiv as a journal, e.g., in
  `arXiv preprint arXiv:2009.09852`.
- `modernize --iso4` no longer crashes on journal names that pyiso4 fails to
  abbreviate, e.g., "Transactions on Different Work". They are kept, and a
  warning is shown.
- Abbreviations from an abbreviation file (`clean -a`) are no longer added to
  the global strings of bibtexparser, where they were used for all bib files
  that were loaded later.
- Invalid input in the interactive prompt for removing duplicate entries (in
  all commands), e.g., `3`, no longer crashes the program. The prompt is
  repeated instead.
- Entries containing `%` comments, e.g., a commented out field, are no longer
  silently dropped when loading a bib file. Entries that still cannot be read,
  e.g., due to a missing comma, are listed in a warning.
- The removal of duplicate entries no longer treats different works as
  duplicates: entries with different DOIs, arXiv IDs, or ISBNs, and entries
  other than articles and conference papers from different years, e.g., two
  editions of a book, are kept. Automatically removed entries are listed in
  a warning.
- The removal of duplicate entries no longer crashes on entries without a
  title or author. The editor is used for entries without an author.
- `modernize --iso4` no longer crashes with a `UnicodeDecodeError` on Windows,
  where pyiso4 read its abbreviation list with the cp1252 encoding. The list
  is also loaded only once instead of for every entry, which took about a
  second per entry.

## [0.5.0] - 2024-10-15
### Added
- Add `KEY_EDITOR` and `KEY_BOOKTITLE` keywords to constants
- Add `clean_bib_file.get_duplicate_entries` function that returns duplicate
  entries based on their similar titles, authors, and other information
- Add `clean_bib_file.remove_duplicate_entries` function that removes duplicate
  entries based on the content (similar titles, authors, ...). Additionally,
  this function is applied to all main functions after loading the bib files.
- Add new `--force` option for the CLI commands, which skip the interactive
  prompt for removing duplicate citations.

### Changed
- Rename the `clean_bib_file.get_duplicates` function to
  `clean_bib_file.get_duplicate_ids`.
- Rename the `clean_bib_file.replace_duplicates` function to
  `clean_bib_file.replace_duplicate_ids`.
- Move `modernize_bib_file.getnames()` to `util.getnames()`



## [0.4.0] - 2024-02-14
### Added
- Added function to abbreviate journal names based on the ISO4 standard using
  the `pyiso4` implementation as part of the `modernize` command. 

### Changed
- Update packaging structure and metadata from old `setup.py` to
  `pyproject.toml`
- Change minimum Python version requirement to 3.8 due to the pyiso4 dependency



## [0.3.1] - 2022-02-17
### Added
- A completely refactored command line interface using the `click` library is
  added. This will replace the current CLI in a future version.

### Fixed
- Fixed a bug in getting author names when shielded umlauts were already
  present.



## [0.3.0] - 2021-11-29
### Added
- It is now possible to change the sorting of the entries when writing to a
  file
- Added the `shield_title` argument for modernizing the title field, which
  allows adding/removing curly brackets around the title field.
  The argument can be used by setting the `--shield_title` flag in the
  `modernize` command.

### Changed
- The fields `keyword` and `keywords` do not get removed by default
- Surrounding curly brackets in the title field are removed by default. Use the
  `--shield_title` argument to avoid this.



## [0.2.2] - 2021-01-22
### Fixed
- Already converted unicode symbols are not touched when cleaning unicode 
  characters.
- Improve author name cleaning in `modernize` subcommand. Names that are
  shielded by `{}` are now split into first and last names respecting the
  grouping.



## [0.2.1] - 2021-01-11
### Fixed
- Acronyms that are already shielded by `{}` will not be shielded again when
  modernizing a bib file.



## [0.2.0] - 2021-01-04
### Added
- Added subcommand functionality. Available subcommands are `clean`, `combine`,
  and `modernize`.
- Added `clean` functionality, that e.g., allows renaming duplicate IDs.
- Added `combine` functionality that allows combining multiple bib files into a
  single one.
- The minimum required version of Python is 3.7.



## [0.1.1] - 2020-12-17
### Fixed
- Fix issue when using `--replace_ids` with author names that already contain
  unicode characters in ASCII LaTeX format, e.g., \"{O} instead of Ö.



## [0.1.0] - 2020-12-17
### Added
- Script to clean bib files with the following features
- Page field is cleaned (en-dash `--` is used to separate numbers)
- Month field is cleaned (numbers are used instead of the old `jan` format)
- Eprint field is cleaned ("arXiv:" is stripped)
- Title field is cleaned (acronyms are shielded with curly brackets)
- Support for adding `primaryClass` field for arXiv articles
- Entry-IDs can be replaced with the scheme `<Author><year><firstWordOfTitle>`
