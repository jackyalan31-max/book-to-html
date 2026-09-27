# book-to-html

Turn a book file you already have into one offline HTML page. The page opens in a browser, carries its own theme, and gives that book a cover you can click. Notes stay in the browser until you export them.

Version 0.2 always puts the full text in the page. Knowledge and textbook books also get a note and three questions per chapter. Copyright, dedication, epigraph, and contents pages are grouped as front matter.

## What you get

- Parse `.txt`, `.epub`, and `.mobi`. `.mobi` uses the pip package `mobi` (GPL-3), which is installed with the other dependencies. It opens unencrypted files and does not remove DRM. `.azw3` uses that same unpacker, and Calibre only if the unpacker cannot read an unencrypted file.
- A brief JSON file with metadata and a table of contents. Chapter text is in the body file and is written into the HTML.
- One HTML file: embedded CSS and JavaScript, no CDN, no account.
- A theme plus optional personality: paper color, pattern, chapter divider, and one line from the book. The cover can be clicked.
- Search, contents, foldable chapters, dark mode, print, notes in `localStorage`, and export of those notes to JSON, Markdown, or HTML.
- Novel and custom modes write people and a timeline from the chapters. Knowledge and textbook modes write a note and three questions per chapter. You can still add people, dates, terms, and questions on the page.

The page includes the full text. See [DISCLAIMER.md](DISCLAIMER.md). Do not publish copyrighted text.

## Install

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

If the download stalls, use a mirror, for example `pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple`.

On macOS or Linux, activate with `source .venv/bin/activate`.

## Use

```bash
python scripts/parse_book.py --input book.epub --output build/book --body
python scripts/render_html.py --brief build/book/book.brief.json --output build/book/book.html --mode knowledge --theme academic
```

Paste text from stdin:

```bash
python scripts/parse_book.py --input - --output build/notes.json --title "My notes" --body
```

Plain text:

```bash
python scripts/parse_book.py --input book.txt --output build/book --body
python scripts/render_html.py --brief build/book/book.brief.json --output build/book/book.html --mode novel --theme vintage --pattern lines --divider rule
```

Modes: `novel`, `knowledge`, `textbook`, `custom`.

Themes: `minimal`, `academic`, `vintage`, `journal`, `tech`, `warm`, `dark`.

You can override the cover and accent with `--cover-color "#1f4d5c"` and `--accent "#c45c26"`.

## Example

Open `examples/demo-output.html`. It is a public-domain excerpt from *Alice's Adventures in Wonderland*. Click the book, switch dark mode, search, and write a note.

Rebuild it:

```bash
python scripts/parse_book.py --input examples/alice-excerpt.txt --output build/alice --body --title "Alice's Adventures in Wonderland" --author "Lewis Carroll" --year 1865
python scripts/render_html.py --brief build/alice/book.brief.json --story examples/alice-story.json --output examples/demo-output.html --mode novel --theme vintage --cover-color "#1f4d5c" --accent "#c45c26" --epigraph "and what is the use of a book without pictures or conversations?" --notice "Public domain excerpt: Alice's Adventures in Wonderland, Lewis Carroll, 1865. / 公版节选：《爱丽丝梦游仙境》，刘易斯·卡罗尔，1865。"
```

## Layout

| Path | Role |
| --- | --- |
| `SKILL.md` | Instructions for an agent that runs this workflow |
| `scripts/parse_book.py` | Parser entry |
| `scripts/render_html.py` | Single-file renderer |
| `templates/shell.html`, `templates/app.js`, `styles/base.css` | Page source, inlined into the output |
| `schemas/book.schema.json` | Brief JSON shape |
| `prompts/` | System and user prompts, English and Chinese |

## Not in this version

Spaced repetition, cover-color sampling, and an Obsidian year shelf. Encrypted Kindle files are not opened.

## License

Code: MIT. Documentation: CC BY 4.0. Details are in `LICENSE` and `DISCLAIMER.md`.

中文说明见 [README.zh-CN.md](README.zh-CN.md)。
