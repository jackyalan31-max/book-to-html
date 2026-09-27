"""Read an EPUB into a book document. Cover bytes stay out of the brief."""

from __future__ import annotations

import base64
from pathlib import Path

from common import build_document, die


def _meta_first(book, namespace: str, name: str) -> str:
    values = book.get_metadata(namespace, name) or []
    if not values:
        return ""
    value = values[0][0]
    return str(value).strip() if value else ""


def _year(book) -> str:
    raw = _meta_first(book, "DC", "date")
    digits = "".join(ch for ch in raw if ch.isdigit())
    return digits[:4]


def _isbn(book) -> str:
    for value, _attrs in book.get_metadata("DC", "identifier") or []:
        text = str(value)
        lowered = text.lower()
        if "isbn" in lowered:
            digits = "".join(ch for ch in text if ch.isdigit() or ch.upper() == "X")
            if len(digits) >= 10:
                return digits
    return ""


def _cover(book) -> dict | None:
    import ebooklib

    item = None
    covers = list(book.get_items_of_type(ebooklib.ITEM_COVER))
    if covers:
        item = covers[0]
    if item is None:
        for image in book.get_items_of_type(ebooklib.ITEM_IMAGE):
            name = (image.get_name() or "").lower()
            if "cover" in name:
                item = image
                break
    if item is None:
        return None
    raw = item.get_content() or b""
    if not raw:
        return None
    return {
        "media_type": item.media_type or "image/jpeg",
        "base64": base64.standard_b64encode(raw).decode("ascii"),
    }


def _html_text(raw: bytes) -> tuple[str, str]:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(raw, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    heading = soup.find(["h1", "h2"])
    title = heading.get_text(" ", strip=True) if heading else ""
    if heading is not None:
        heading.decompose()
    text = soup.get_text("\n", strip=True)
    return title, text


def parse_epub(path: Path):
    try:
        import ebooklib
        from ebooklib import epub
    except ImportError:
        die(
            "Missing dependency. Run: pip install -r requirements.txt",
            "缺少依赖。请先运行：pip install -r requirements.txt",
        )

    try:
        book = epub.read_epub(str(path), options={"ignore_ncx": True})
    except Exception as exc:  # ebooklib raises several internal types
        die(f"Could not read EPUB: {exc}", f"无法读取 EPUB：{exc}")

    tags = []
    for value, _attrs in book.get_metadata("DC", "subject") or []:
        text = str(value).strip()
        if text:
            tags.append(text)

    metadata = {
        "title": _meta_first(book, "DC", "title") or path.stem,
        "author": _meta_first(book, "DC", "creator"),
        "language": _meta_first(book, "DC", "language"),
        "publisher": _meta_first(book, "DC", "publisher"),
        "year": _year(book),
        "isbn": _isbn(book),
        "description": _meta_first(book, "DC", "description"),
        "tags": tags,
    }

    chapters = []
    number = 1
    for idref, _linear in book.spine:
        item = book.get_item_with_id(idref)
        if item is None or item.get_type() != ebooklib.ITEM_DOCUMENT:
            continue
        name = (item.get_name() or "").lower()
        if name.endswith("nav.xhtml") or "toc.ncx" in name:
            continue
        title, text = _html_text(item.get_content() or b"")
        if not text.strip():
            continue
        chapters.append(
            {
                "id": f"chapter-{number}",
                "title": title or f"Chapter {number}",
                "level": 1,
                "body": text,
            }
        )
        number += 1

    if not chapters:
        die("No chapter text found in this EPUB.", "这本 EPUB 里没有读到章节正文。")
    return build_document(metadata, chapters, _cover(book), excerpt_chars=400)
