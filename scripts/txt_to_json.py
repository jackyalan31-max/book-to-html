"""Turn a plain-text file or stdin into a book document."""

from __future__ import annotations

import sys
from pathlib import Path

from common import build_document, read_text, split_chapters


def parse_txt(path: Path | None, text: str | None = None, title: str = "") -> tuple[dict, dict, dict | None]:
    if text is None:
        if path is None:
            text = sys.stdin.read()
        else:
            text = read_text(path)
    if not text.strip():
        from common import die

        die("The text file is empty.", "文本是空的。")
    name = title or (path.stem if path else "Pasted text")
    metadata = {
        "title": name,
        "author": "",
        "language": "",
        "publisher": "",
        "year": "",
        "isbn": "",
        "description": "",
        "tags": [],
    }
    return build_document(metadata, split_chapters(text), None, excerpt_chars=400)
