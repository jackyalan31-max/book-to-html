"""Unpack an unencrypted MOBI with the pip package `mobi` (GPL-3)."""

from __future__ import annotations

import base64
import re
import shutil
from pathlib import Path

from common import COVER_BYTE_LIMIT, build_document, die
from epub_to_json import parse_epub


def unpack_kindle(path: Path):
    try:
        import mobi
        from mobi.kindleunpack import unpackException
    except ImportError:
        die(
            "Missing the mobi package. Run: pip install -r requirements.txt",
            "缺少 mobi 库。请运行：pip install -r requirements.txt",
        )

    tempdir = ""
    try:
        try:
            tempdir, filepath = mobi.extract(str(path))
        except unpackException as exc:
            message = str(exc)
            if "encrypt" in message.lower():
                die(
                    "This file is encrypted. The mobi package only opens unencrypted books and does not remove DRM.",
                    "这个文件是加密的。mobi 库只能打开未加密的书，不会解除 DRM。",
                )
            die(
                f"Could not unpack this Kindle file. {message}",
                f"无法拆开这个 Kindle 文件。{message}",
            )
        extracted = Path(filepath)
        suffix = extracted.suffix.lower()
        if suffix == ".epub":
            return parse_epub(extracted)
        if suffix in {".html", ".htm", ".xhtml"}:
            return _parse_html(extracted, path.stem)
        if suffix == ".pdf":
            die(
                "This file unpacked to PDF (Print Replica). Save it as EPUB and parse that instead.",
                "这个文件拆出来是 PDF（印刷副本）。请另存为 EPUB 再解析。",
            )
        die(
            f"Unpack produced an unexpected file: {extracted.name}",
            f"拆包得到了无法解析的文件：{extracted.name}",
        )
    finally:
        if tempdir:
            shutil.rmtree(tempdir, ignore_errors=True)


def parse_mobi(path: Path):
    return unpack_kindle(path)


def _parse_html(path: Path, fallback_title: str):
    from bs4 import BeautifulSoup

    from common import CHAPTER_RE

    soup = BeautifulSoup(path.read_bytes(), "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    metadata = _metadata_from_html(soup, fallback_title)
    headings = _chapter_headings(soup, CHAPTER_RE)
    seen_numbers = {_chapter_number(title) for _el, title, _sub in headings}
    chapters = []
    for index, (heading, title, subtitle) in enumerate(headings):
        end = headings[index + 1][0] if index + 1 < len(headings) else None
        body = _text_between(heading, end, subtitle, seen_numbers)
        body = _cut_gutenberg_tail(body)
        if not body:
            continue
        chapters.append(
            {
                "id": f"chapter-{len(chapters) + 1}",
                "title": title,
                "level": 1,
                "body": body,
            }
        )
    if not chapters:
        text = _cut_gutenberg_tail(soup.get_text("\n", strip=True))
        if not text:
            die("The unpacked HTML has no text.", "拆出来的 HTML 里没有正文。")
        chapters.append(
            {
                "id": "chapter-1",
                "title": metadata["title"],
                "level": 1,
                "body": text,
            }
        )
    return build_document(metadata, chapters, _find_cover(path), excerpt_chars=400)


def _metadata_from_html(soup, fallback_title: str) -> dict:
    found = {}
    for paragraph in soup.find_all("p"):
        label = paragraph.find("b")
        if label is None:
            continue
        raw = paragraph.get_text(" ", strip=True)
        if ":" not in raw:
            continue
        key = label.get_text(" ", strip=True).lower().rstrip(":")
        value = raw.split(":", 1)[1].strip()
        if key in {"title", "author", "language"} and value:
            found[key] = value
        elif key == "release date":
            years = re.findall(r"\b(?:1[6-9]\d{2}|20\d{2})\b", value)
            if years:
                found["year"] = years[0]
    title = found.get("title") or (soup.title.get_text(" ", strip=True) if soup.title else "") or fallback_title
    return {
        "title": title or "Untitled",
        "author": found.get("author", ""),
        "language": found.get("language", ""),
        "publisher": "",
        "year": found.get("year", ""),
        "isbn": "",
        "description": "",
        "tags": [],
    }


def _chapter_number(text: str) -> str:
    match = re.match(r"^第([0-9零〇一二三四五六七八九十百千两]+)[章回节部卷]", text)
    return match.group(1) if match else ""


def _chapter_headings(soup, chapter_re):
    """Return (element, title, subtitle_element) for each first occurrence of a chapter."""
    headings = []
    seen: set[str] = set()
    for paragraph in soup.find_all("p"):
        if paragraph.find_parent("table") is not None:
            continue
        text = paragraph.get_text(" ", strip=True)
        if not text or len(text) > 80 or not chapter_re.match(text):
            continue
        number = _chapter_number(text)
        if number and number in seen:
            continue
        title = text
        subtitle = None
        if re.fullmatch(r"第[0-9零〇一二三四五六七八九十百千两]+[章回节部卷]", text):
            nxt = paragraph.find_next_sibling("p")
            nxt_text = nxt.get_text(" ", strip=True) if nxt else ""
            if nxt_text and len(nxt_text) <= 40 and not chapter_re.match(nxt_text):
                title = f"{text} {nxt_text}"
                subtitle = nxt
        if number:
            seen.add(number)
        headings.append((paragraph, title, subtitle))
    return headings


def _text_between(start, end, skip_node, seen_numbers: set[str]) -> str:
    parts: list[str] = []
    for sibling in start.next_siblings:
        if sibling is end or sibling is skip_node:
            if sibling is end:
                break
            continue
        if getattr(sibling, "name", None) == "p":
            label = sibling.get_text(" ", strip=True)
            number = _chapter_number(label)
            # A later contents list repeats chapter numbers with their titles.
            if number and number in seen_numbers and re.match(r"^第[0-9]+章\s+\S", label):
                break
        text = sibling.get_text("\n", strip=True) if hasattr(sibling, "get_text") else str(sibling).strip()
        if text:
            parts.append(text)
    return "\n".join(parts).strip()


def _cut_gutenberg_tail(text: str) -> str:
    markers = (
        "*** END OF THE PROJECT GUTENBERG",
        "*** END OF THIS PROJECT GUTENBERG",
        "End of Project Gutenberg",
        "END OF THE PROJECT GUTENBERG",
    )
    cut = len(text)
    for marker in markers:
        index = text.find(marker)
        if index != -1:
            cut = min(cut, index)
    return text[:cut].strip()


def _find_cover(path: Path) -> dict | None:
    roots = [path.parent, path.parent.parent]
    preferred = ("cover.jpg", "cover.jpeg", "cover.png")
    for root in roots:
        for name in preferred:
            found = _image_payload(root / name)
            if found:
                return found
        images = root / "images"
        if not images.is_dir():
            continue
        for image in sorted(images.iterdir()):
            found = _image_payload(image)
            if found:
                return found
    return None


def _image_payload(path: Path) -> dict | None:
    if not path.is_file() or path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        return None
    raw = path.read_bytes()
    if not raw or len(raw) > COVER_BYTE_LIMIT:
        return None
    media = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return {"media_type": media, "base64": base64.standard_b64encode(raw).decode("ascii")}
