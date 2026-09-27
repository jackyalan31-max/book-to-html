"""Shared book document shape, chapter splitting, and genre hints."""

from __future__ import annotations

import json
import re
from pathlib import Path

EXCERPT_CHARS = 400
MAX_CHAPTERS = 80
COVER_BYTE_LIMIT = 1_200_000

# Cues are hints for the skill's first question. They are not a verdict.
GENRES = [
    {
        "id": "fiction",
        "label_zh": "小说",
        "label_en": "Fiction",
        "mode": "novel",
        "theme": "vintage",
        "cues": ["novel", "fiction", "小说", "章回", "once upon", "whispered", "murmured"],
    },
    {
        "id": "handbook",
        "label_zh": "工具书",
        "label_en": "Handbook",
        "mode": "knowledge",
        "theme": "minimal",
        "cues": ["handbook", "指南", "手册", "步骤", "清单"],
    },
    {
        "id": "textbook",
        "label_zh": "教材",
        "label_en": "Textbook",
        "mode": "textbook",
        "theme": "academic",
        "cues": ["textbook", "教材", "习题", "exercise", "lesson", "课程"],
    },
    {
        "id": "technical",
        "label_zh": "技术书",
        "label_en": "Technical",
        "mode": "textbook",
        "theme": "tech",
        "cues": ["programming", "code", "编程", "算法", "api", "python", "javascript"],
    },
    {
        "id": "history",
        "label_zh": "历史",
        "label_en": "History",
        "mode": "knowledge",
        "theme": "vintage",
        "cues": ["history", "历史", "dynasty", "王朝", "纪年"],
    },
    {
        "id": "biography",
        "label_zh": "传记",
        "label_en": "Biography",
        "mode": "novel",
        "theme": "journal",
        "cues": ["biography", "memoir", "传记", "回忆录", "自传"],
    },
    {
        "id": "philosophy",
        "label_zh": "哲学",
        "label_en": "Philosophy",
        "mode": "textbook",
        "theme": "minimal",
        "cues": ["philosophy", "哲学", "ethic", "metaphys", "论证"],
    },
    {
        "id": "poetry",
        "label_zh": "诗集",
        "label_en": "Poetry",
        "mode": "novel",
        "theme": "journal",
        "cues": ["poem", "poetry", "诗", "verse", "stanza"],
    },
    {
        "id": "business",
        "label_zh": "商业",
        "label_en": "Business",
        "mode": "knowledge",
        "theme": "academic",
        "cues": ["business", "management", "商业", "管理", "strategy", "领导"],
    },
    {
        "id": "psychology",
        "label_zh": "心理",
        "label_en": "Psychology",
        "mode": "knowledge",
        "theme": "warm",
        "cues": ["psychology", "心理", "habit", "焦虑", "认知"],
    },
    {
        "id": "children",
        "label_zh": "儿童",
        "label_en": "Children",
        "mode": "novel",
        "theme": "warm",
        "cues": ["children", "fairy", "童话", "绘本"],
    },
]

CHAPTER_RE = re.compile(
    r"^(?:"
    r"第[0-9零〇一二三四五六七八九十百千两]+[章回节部卷]"
    r"|chapter\s+(?:\d+|[ivxlcdm]+|one|two|three|four|five|six|seven|eight|nine|ten)"
    r")\b.*$",
    re.IGNORECASE,
)

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
CODE_RE = re.compile(r"```|\bdef\s+\w+\s*\(|\bclass\s+\w+|^\s*import\s+\w+|#include\s*<", re.M)
FORMULA_RE = re.compile(r"\$\$|\\frac\s*\{|\\sum\b|\\int\b")
EXERCISE_RE = re.compile(r"习题|练习题|思考题|\bexercises?\b|\bproblem set\b", re.I)
TERM_RE = re.compile(r"术语|词汇表|\bglossary\b", re.I)


def die(en: str, zh: str) -> None:
    raise SystemExit(f"{en}\n{zh}")


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def word_count(text: str) -> int:
    cjk = CJK_RE.findall(text)
    words = re.findall(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?", text)
    return len(cjk) + len(words)


def excerpt(text: str, limit: int = EXCERPT_CHARS) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1].rstrip() + "…"


def split_chapters(text: str) -> list[dict]:
    """Split on chapter headings. One chapter when the pattern is missing or too noisy."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    breaks: list[tuple[int, str]] = []
    for index, line in enumerate(lines):
        title = line.strip()
        if title and CHAPTER_RE.match(title) and len(title) < 80:
            breaks.append((index, title))

    if not breaks or len(breaks) > MAX_CHAPTERS:
        body = text.strip()
        return [_chapter(1, "全文", body)]

    chapters: list[dict] = []
    # Preface before the first heading stays as its own chapter when it has text.
    first_line = breaks[0][0]
    preface = "\n".join(lines[:first_line]).strip()
    if preface:
        chapters.append(_chapter(len(chapters) + 1, "开篇", preface))

    for pos, (line_no, title) in enumerate(breaks):
        end = breaks[pos + 1][0] if pos + 1 < len(breaks) else len(lines)
        start = line_no + 1
        subtitle = _subtitle(lines, line_no)
        if subtitle is not None:
            title = f"{title} {subtitle[1]}"
            start = subtitle[0] + 1
        body = "\n".join(lines[start:end]).strip()
        chapters.append(_chapter(len(chapters) + 1, title, body))
    return chapters


def _subtitle(lines: list[str], line_no: int) -> tuple[int, str] | None:
    """A short line under the chapter heading, such as 'Down the Rabbit-Hole'."""
    for index in range(line_no + 1, min(line_no + 4, len(lines))):
        nxt = lines[index].strip()
        if not nxt:
            continue
        if len(nxt) <= 48 and nxt[-1] not in ".?!”\"”" and not CHAPTER_RE.match(nxt):
            return index, nxt
        return None
    return None


def _chapter(number: int, title: str, body: str) -> dict:
    return {
        "id": f"chapter-{number}",
        "title": title.strip() or f"Chapter {number}",
        "level": 1,
        "body": body,
    }


def _cue_hit(cue: str, text: str) -> bool:
    if CJK_RE.search(cue):
        return cue.lower() in text
    return re.search(rf"\b{re.escape(cue.lower())}\b", text) is not None


def detect_features(metadata: dict, chapters: list[dict]) -> dict:
    sample = "\n".join(chapter["body"] for chapter in chapters)[:8000]
    blob_title = " ".join(
        [
            metadata.get("title", ""),
            metadata.get("description", ""),
            " ".join(metadata.get("tags") or []),
        ]
    ).lower()
    sample_l = sample.lower()
    quote_marks = len(re.findall(r"[“”\"「」]", sample))
    scored = []
    for genre in GENRES:
        score = 0.05
        for cue in genre["cues"]:
            if _cue_hit(cue, blob_title):
                score += 0.34
            if _cue_hit(cue, sample_l):
                score += 0.16
        if genre["id"] == "fiction" and quote_marks >= 8:
            score += 0.5
        scored.append((min(score, 0.95), genre))
    scored.sort(key=lambda item: item[0], reverse=True)
    top = scored[:3]
    if top[0][0] < 0.2:
        top = [
            (
                0.4,
                {
                    "id": "other",
                    "label_zh": "其他",
                    "label_en": "Other",
                    "mode": "custom",
                    "theme": "minimal",
                },
            )
        ] + top[:2]

    possible = [
        {
            "id": genre["id"],
            "label_zh": genre["label_zh"],
            "label_en": genre["label_en"],
            "score": round(score, 2),
            "suggested_mode": genre["mode"],
            "suggested_theme": genre["theme"],
        }
        for score, genre in top
    ]
    best = possible[0]
    return {
        "dialogue_ratio": round(min(1.0, quote_marks / max(len(sample) / 80, 1)), 3),
        "has_code": bool(CODE_RE.search(sample)),
        "has_formula": bool(FORMULA_RE.search(sample)),
        "has_exercises": bool(EXERCISE_RE.search(sample)),
        "has_terms": bool(TERM_RE.search(sample)),
        "possible_genre": possible,
        "suggested_mode": best["suggested_mode"],
        "suggested_theme": best["suggested_theme"],
    }


_FRONT_RE = re.compile(r"版权|ISBN|出版信息|献辞|献给|感谢并献|题词|题记|目录|目次|Copyright|Dedication|Colophon")


def _looks_front(chapter: dict) -> bool:
    """Copyright, dedication, epigraph, or contents pages before the body."""
    body = (chapter.get("body") or "").strip()
    if not body:
        return False
    title = chapter.get("title") or ""
    blob = title + "\n" + body[:500]
    if len(body) > 700:
        if len(body) < 4000 and re.search(r"目录|目次|版权|图书在版编目|CIP|ISBN", blob):
            return True
        return False
    blob = title + "\n" + body[:300]
    if _FRONT_RE.search(blob):
        return True
    if re.search(r"第[0-9一二三四五六七八九十]+部分", body) and len(body) < 250:
        return True
    return False


def _chapter_text(chapter: dict) -> str:
    if "text" in chapter:
        return chapter.get("text") or ""
    if "body" in chapter:
        return chapter.get("body") or ""
    return chapter.get("content") or ""


def _set_chapter_text(chapter: dict, text: str) -> dict:
    updated = dict(chapter)
    if "text" in chapter:
        updated["text"] = text
    elif "body" in chapter:
        updated["body"] = text
    else:
        updated["content"] = text
    if "word_count" in updated:
        updated["word_count"] = word_count(text)
    return updated


def _prose_without_glossary(body: str) -> str:
    """Drop a trailing encyclopedia dump so a title page can still count as front matter."""
    lines = body.splitlines()
    for index, line in enumerate(lines):
        if re.fullmatch(r"\[[^\d\]][^\]]*\]", line.strip() or ""):
            window = "\n".join(lines[index:index + 9])
            if "更多" in window:
                return "\n".join(lines[:index]).strip()
    return body.strip()


def _front_label(chapter: dict) -> str:
    title = (chapter.get("title") or "").strip()
    body = (chapter.get("body") or chapter.get("text") or chapter.get("content") or "").strip()
    plain = _prose_without_glossary(body)
    blob = title + "\n" + plain[:180]
    if re.search(r"版权|Copyright|图书在版编目|CIP|ISBN", blob):
        return "版权信息"
    if re.search(r"献辞|献给|感谢并献|Dedication", blob):
        return "献辞"
    if re.search(r"目录|目次", blob) or (re.search(r"第[0-9一二三四五六七八九十]+部分", plain) and len(plain) < 250):
        return "目录"
    if re.search(r"出品", plain) and len(plain) < 40:
        return "出版"
    if re.fullmatch(r"Chapter \d+", title):
        if len(plain) < 80 and "\n" not in plain.strip():
            return "题词"
        return "题名页"
    if re.search(r"题词|题记", title) or len(plain) < 160:
        return "题词"
    return title or "书前"


def _is_section_blurb(chapter: dict) -> bool:
    """A one-line 第X部分 opener, not a real chapter."""
    if chapter.get("id") == "front" or (chapter.get("title") or "") == "书前":
        return False
    text = _chapter_text(chapter).strip()
    title = chapter.get("title") or ""
    if not re.search(r"第[0-9一二三四五六七八九十百]+部分", f"{title}\n{text}"):
        return False
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    return cjk < 120 and len(text) < 500


def attach_section_blurbs(chapters: list[dict]) -> list[dict]:
    """Put a one-line 第X部分 opener on the following chapter."""
    if not chapters:
        return chapters
    out: list[dict] = []
    pending: list[dict] = []
    for chapter in chapters:
        if _is_section_blurb(chapter):
            pending.append(chapter)
            continue
        if pending:
            chunks = []
            for blurb in pending:
                title = (blurb.get("title") or "").strip() or "部分"
                text = _chapter_text(blurb).strip()
                chunks.append(f"§ {title}\n\n{text}" if text and text != title else f"§ {title}")
            body = _chapter_text(chapter).strip()
            combined = "\n\n".join(chunks + ([body] if body else []))
            chapter = _set_chapter_text(chapter, combined)
            pending = []
        out.append(chapter)
    return out + pending


def fold_front_matter(chapters: list[dict]) -> list[dict]:
    """Join leading non-body pages into one 书前 chapter. Later chapters stay separate."""
    if not chapters:
        return chapters
    front: list[dict] = []
    index = 0
    while index < len(chapters):
        chapter = chapters[index]
        body = (chapter.get("body") or "").strip()
        if _looks_front(chapter):
            front.append(chapter)
            index += 1
            continue
        nxt = chapters[index + 1] if index + 1 < len(chapters) else None
        nxt_body = (nxt.get("body") or "").strip() if nxt else ""
        plain = _prose_without_glossary(body)
        untitled = bool(re.fullmatch(r"Chapter \d+", (chapter.get("title") or "").strip()))
        # A title page between copyright and dedication is often "Chapter N" plus a glossary dump.
        if (
            front
            and nxt
            and (_looks_front(nxt) or len(nxt_body) > 600)
            and (len(plain) < 160 or (untitled and len(plain) < 1500))
        ):
            front.append(chapter)
            index += 1
            continue
        break
    if len(front) < 2:
        return chapters
    pieces = []
    for chapter in front:
        pieces.append(f"§ {_front_label(chapter)}\n\n{(chapter.get('body') or '').strip()}")
    merged = {"id": "front", "title": "书前", "level": 1, "body": "\n\n".join(pieces)}
    rest = []
    for number, chapter in enumerate(chapters[index:], start=1):
        rest.append({**chapter, "id": f"chapter-{number}"})
    return [merged, *rest]


def apply_contents_titles(chapters: list[dict]) -> list[dict]:
    """If 书前 has a contents list and later titles are only 'Chapter N', use those names."""
    if not chapters or chapters[0].get("id") != "front":
        return chapters
    body = chapters[0].get("body") or ""
    match = re.search(r"§ 目录\s*(.*?)(?:\n§ |\Z)", body, re.S)
    if not match:
        return chapters
    names = [line.strip() for line in match.group(1).splitlines() if line.strip()]
    rest = chapters[1:]
    if len(names) != len(rest):
        return chapters
    if not all(re.fullmatch(r"Chapter \d+", chapter.get("title") or "") for chapter in rest):
        return chapters
    renamed = [{**chapter, "title": name} for chapter, name in zip(rest, names)]
    return [chapters[0], *renamed]


def build_document(metadata: dict, chapters: list[dict], cover: dict | None, excerpt_chars: int) -> tuple[dict, dict, dict | None]:
    """Return brief JSON, body JSON, and optional cover JSON."""
    chapters = attach_section_blurbs(apply_contents_titles(fold_front_matter(chapters)))
    features = detect_features(metadata, chapters)
    brief_chapters = []
    body_chapters = []
    full_parts = []
    for chapter in chapters:
        body = chapter["body"].strip()
        full_parts.append(body)
        brief_chapters.append(
            {
                "id": chapter["id"],
                "title": chapter["title"],
                "level": chapter["level"],
                "excerpt": excerpt(body, excerpt_chars),
                "content": "",
                "word_count": word_count(body),
            }
        )
        body_chapters.append({"id": chapter["id"], "content": body})

    cover_info = {"exists": False, "media_type": "", "base64": ""}
    cover_file = None
    if cover and cover.get("base64"):
        raw_len = len(cover["base64"]) * 3 // 4
        cover_info["exists"] = True
        cover_info["media_type"] = cover.get("media_type") or "image/jpeg"
        if raw_len <= COVER_BYTE_LIMIT:
            cover_file = {
                "media_type": cover_info["media_type"],
                "base64": cover["base64"],
            }
        else:
            cover_info["base64"] = ""
            cover_file = {"media_type": cover_info["media_type"], "base64": "", "skipped": "too-large"}

    brief = {
        "metadata": {
            "title": metadata.get("title") or "Untitled",
            "author": metadata.get("author") or "",
            "language": metadata.get("language") or "",
            "publisher": metadata.get("publisher") or "",
            "year": metadata.get("year") or "",
            "isbn": metadata.get("isbn") or "",
            "description": metadata.get("description") or "",
            "tags": metadata.get("tags") or [],
        },
        "cover": cover_info,
        "toc": [
            {"id": chapter["id"], "title": chapter["title"], "level": chapter["level"]}
            for chapter in brief_chapters
        ],
        "chapters": brief_chapters,
        "full_text": "",
        "content_policy": "full",
        "detected_features": features,
    }
    body = {"full_text": "\n\n".join(part for part in full_parts if part), "chapters": body_chapters}
    return brief, body, cover_file


def output_paths(output: Path) -> tuple[Path, Path, Path]:
    if output.suffix.lower() == ".json":
        brief = output
        stem = output.stem
        folder = output.parent
    else:
        folder = output
        stem = "book"
        brief = folder / "book.brief.json"
    folder.mkdir(parents=True, exist_ok=True)
    return brief, folder / f"{stem}.body.json", folder / f"{stem}.cover.json"


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
