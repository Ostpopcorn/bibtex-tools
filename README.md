# BibTeX Tools

[![PyPI - Version](https://img.shields.io/pypi/v/bibtextools)](https://pypi.org/project/bibtextools/)
[![Pytest](https://github.com/klb2/bibtex-tools/actions/workflows/pytest.yml/badge.svg)](https://github.com/klb2/bibtex-tools/actions/workflows/pytest.yml)
![GitHub License](https://img.shields.io/github/license/klb2/bibtex-tools)

This repository contains a collection of functions that might be helpful when
working with BibTeX files (`*.bib`).

The main purpose is to clean up bib files such that match the format for the
[biblatex](https://ctan.org/pkg/biblatex) package.

## Web App
All commands are also available as a web app, which shows the original file
next to the result with the current settings, before you download it:
[ostpopcorn.github.io/bibtex-tools](https://ostpopcorn.github.io/bibtex-tools/)

The web app is a web version of bibtex-tools by Karl-Ludwig Besser
([klb2/bibtex-tools](https://github.com/klb2/bibtex-tools)), whose code does
all the work.  It was made by Ostpopcorn, and its code is in
[Ostpopcorn/bibtex-tools](https://github.com/Ostpopcorn/bibtex-tools).

![Screenshot of the web app](web/screenshot.png)

* The panel on the left has your files at the top: the bib files and the
  `.bbl` file of your document.  Upload, paste (Ctrl+V), or drop them, and
  they are told apart by their content.  Multiple bib files are combined
  like with `combine`, and the `@string` definitions of each, e.g., of
  `IEEEabbr.bib`, are used for all of them.  Abbreviations without a
  definition are kept as they are.
* Every setting works on its own and is in the settings below the files: keep
  only the entries cited in your `.bbl` file, duplicate entries, cleaning of
  fields, titles, abbreviations of conferences, e.g., `(NeurIPS)`, ISO 4
  journal names, unicode to LaTeX, arXiv preprints, keys, and removing
  fields.  Extra braces in titles, e.g., `{{Deep} {Learning}}`, can be
  removed.  If some conference papers have an abbreviation of their
  conference or a month and some do not, a warning lists both.  Choose
  whether the output is for biblatex or BibTeX: in BibTeX mode, the settings
  that BibTeX styles cannot use are off, and a `.bbl` file sets the mode.
  Fields can be converted to the names of biblatex or BibTeX, e.g.,
  `journaltitle` and `journal`.  _Share settings_ at the end copies a link
  with your settings (not your files) for your colleagues, and _Reset all
  settings_ brings back the defaults.  Hide the panel to a bar on the left to
  give the files more room.
* Show the original, both side by side, or the preview, with the switch in
  the top bar, like in TeX Tools.
* Changed fields are highlighted on both sides, and removed fields and entries
  are marked in the original.  Click an entry to show it at the same height on
  the other side.  With the fold button, the unchanged entries are folded on
  both sides, so that you see only what changes.  Click a fold to show its
  entries.
* Search both sides at once (Ctrl+F): the search is fuzzy, so it finds the
  entries with all the words in any order, also with a typo or without
  accents.  With the spyglass button, only the entries that match are
  shown, or all entries with the matches marked.  Enter shows the next match
  on both sides.
* Choose which entry of each pair of duplicate entries to remove, or merge
  them field by field, with the number of decided pairs.

The web app runs `bibtextools` in your browser with
[Pyodide](https://pyodide.org), so your files never leave your computer.  Only
the eprint IDs are sent to arXiv, if you turn on the arXiv categories.  The app
asks before it does.

To run the web app locally, build it and serve it on http://localhost:8000 with
```bash
python3 web/build.py --serve
```
or with `uv run web/build.py --serve` if you use [uv](https://docs.astral.sh/uv/).
The workflow `.github/workflows/web.yml` publishes the web app with GitHub
Pages for every push to `master`.  In the settings of the repository, select
_GitHub Actions_ as the source under _Pages_ once.

## Usage
Right now, the following functions are available

* [**Modernizing bib files:**](#modernizing-bib-files) `modernize`
* [**Cleaning bib files:**](#cleaning-bib-files) `clean`
* [**Combining bib files:**](#combining-bib-files) `combine`
* [**Filtering cited entries:**](#filtering-cited-entries) `filter-cited`


Use `bibtex-tools --help` to list the possible commands and `bibtex-tools
<command> --help` to list the possible options for the sub-command `<command>`.

### Duplicate Entries
The commands `modernize`, `clean`, and `combine` can remove duplicate entries,
i.e., the same work stored more than once, which are detected by similar
titles, authors, and other fields.  No entries are removed by default.  With
`--remove-duplicates`, the entry with less fields of each pair is removed and a
warning lists the removed entries.  With `--interactive` (`-i`), you choose
which entry of each pair to remove.


### Modernizing Bib Files
The command `bibtex-tools modernize` allows to update the format of several
fields in a bib-file.  This includes replacing the deprecated month strings
with the proper number entry, e.g., `month=jan` --> `month={1}`.  There also is
an option to download information from arXiv, if the `eprint` field is
available.

#### Example
If you want to add all relevant information from arXiv (with existing `eprint`
field) in your bib file `literature.bib`, you could use the following command
```bash
bibtex-tools modernize --arxiv literature.bib
```

#### arXiv Preprints
With `--arxiv-style`, all arXiv preprints are written in the same style,
whether they come from arXiv, Google Scholar, DBLP, or elsewhere.  Published
papers that also have an eprint are not changed.
* `--arxiv-style eprint` writes them as `@misc` with the ID in the `eprint`
  field, like arXiv exports them:
  ```bibtex
  @misc{Key,
    ...
    eprint = {2009.09852},
    archiveprefix = {arXiv},
    primaryclass = {cs.IT},
  }
  ```
* `--arxiv-style journal` writes them as `@article` with the ID in the
  `journal` field, like Google Scholar exports them:
  ```bibtex
  @article{Key,
    ...
    journal = {arXiv preprint arXiv:2009.09852},
  }
  ```


### Cleaning Bib Files
The command `bibtex-tools clean` allows to clean a bib-files. This includes
replacing unicode characters by the LaTeX version.  It is also possible to pass
an additional file containing abbreviations, e.g., the `IEEEabbr.bib` file that
is often used by authors publishing in IEEE journals.

#### Example
If you want to remove the fields `abstract` and `isbn` from your bib file
`literature.bib`, you could use the following command
```bash
bibtex-tools clean -r abstract isbn literature.bib
```


### Combining Bib Files
The command `bibtex-tools combine` allows combining multiple bib-files into a
single one.  By default, it automatically renames duplicate entry IDs that
might occur after merging the files.

#### Example
If you want to combine the files `1.bib`, `2.bib`, and `3.bib` into a single
file called `literature.bib`, you can use the following command
```bash
bibtex-tools combine -o literature.bib 1.bib 2.bib 3.bib
```


### Filtering Cited Entries
The command `bibtex-tools filter-cited` keeps only the entries of a bib-file
that are cited in a document, e.g., to submit a minimal bib-file with a paper.
The cited keys are read from the `.bbl` file that biber (biblatex) or BibTeX
creates when compiling the document.  Entries that a cited entry refers to,
e.g., via `crossref`, `xdata`, or `related`, are kept as well.

Several bib files can be filtered at once.  With `--remove-duplicates` (or
`-i` to choose), duplicates of the cited entries are removed, also when they
are in another file under another key.  Every cited key stays:
* If the removed entry is the cited one, e.g., because the other entry has
  more fields, the kept entry takes over its key.
* If both keys are cited, e.g., because coauthors used their own keys, the
  kept entry gets the other key in its `ids` field for biblatex, which
  resolves both keys.  BibTeX has no such aliases, so with a `.bbl` file from
  BibTeX both entries are kept, and a warning lists the keys to unify in the
  document.
* Of different entries with the same key, the first one is kept, since BibTeX
  and biber use the first one.
* All copies of the same work are compared with each other, also when there
  are more than two, e.g., in three bib files.  Groups of more than 5 copies
  are not searched further, and a warning lists them.

#### Example
If you want to keep only the entries of `literature.bib` that are cited in the
document `paper.tex`, compile the document and use the following command
```bash
bibtex-tools filter-cited --bbl paper.bbl -o paper.bib literature.bib
```
To combine your bib file with the one of a coauthor, without duplicates:
```bash
bibtex-tools filter-cited --bbl paper.bbl --remove-duplicates -o paper.bib mine.bib theirs.bib
```





## Installation
You can install the package from PyPI using
```bash
pip3 install bibtextools
```

You can also install the (possibly unstable) development version from the Git
repository using
```bash
git clone https://github.com/klb2/bibtex-tools
cd bibtex-tools
git checkout dev # if you want to checkout the development version
pip3 install . # you can use the -e option to track changes
```
