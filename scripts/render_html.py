"""Assemble one offline HTML file from a brief JSON and the shell template."""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
from pathlib import Path

from common import COVER_BYTE_LIMIT, attach_section_blurbs, die, load_json

ROOT = Path(__file__).resolve().parents[1]
SHELL = ROOT / "templates" / "shell.html"
CSS = ROOT / "styles" / "base.css"
JS = ROOT / "templates" / "app.js"

MODES = {
    "novel": [
        "toc", "meta", "search", "chapters", "notes", "export",
        "dark", "print", "characters", "timeline",
    ],
    "knowledge": [
        "toc", "meta", "search", "chapters", "notes", "export",
        "dark", "print", "glossary", "quiz",
    ],
    "textbook": [
        "toc", "meta", "search", "chapters", "notes", "export",
        "dark", "print", "glossary", "quiz",
    ],
    "custom": [
        "toc", "meta", "search", "chapters", "notes", "export",
        "dark", "print", "glossary", "quiz", "characters", "timeline",
    ],
}
THEMES = {"ink", "blue", "cyber", "magazine", "minimal", "academic", "vintage", "journal", "tech", "warm", "dark"}
DARK_THEMES = {"tech", "dark", "blue", "cyber"}


def sibling(brief: Path, kind: str) -> Path:
    name = brief.name
    if name.endswith(".brief.json"):
        return brief.with_name(name[: -len(".brief.json")] + f".{kind}.json")
    return brief.with_name(f"{brief.stem}.{kind}.json")


def html_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def reader_css():
    css = CSS.read_text(encoding="utf-8")
    for i in range(6):
        image = base64.b64encode((ROOT / "art" / f"{i}.webp").read_bytes()).decode()
        css += f'\nhtml[data-look="{i}"] {{ --art: url("data:image/webp;base64,{image}"); }}'
    return css


def main() -> None:
    parser = argparse.ArgumentParser(description="Render one offline HTML file from a parsed book.")
    parser.add_argument("--brief", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--body", default="")
    parser.add_argument("--mode", default="", choices=["", *MODES])
    parser.add_argument("--theme", default="", choices=["", *sorted(THEMES)])
    parser.add_argument("--cover-color", default="")
    parser.add_argument("--accent", default="")
    parser.add_argument("--paper", default="", help="Paper color for the theme's default brightness only.")
    parser.add_argument("--paper-light", default="", help="Paper color used in light mode. Must stay dark-ink readable.")
    parser.add_argument("--paper-dark", default="", help="Paper color used in dark mode. Must stay light-ink readable.")
    parser.add_argument("--pattern", default="none", choices=["none", "flame", "lines", "dots"])
    parser.add_argument("--divider", default="rule", choices=["rule", "flame", "dots", "none"])
    parser.add_argument("--epigraph", default="", help="One short line already in the book, shown on the cover.")
    parser.add_argument("--image", default="", help="User-supplied image embedded in the page. Does not replace the book cover.")
    parser.add_argument("--modules", default="", help="Comma-separated module ids. Empty uses the mode default.")
    parser.add_argument("--ui", default="zh", choices=["zh", "en"])
    parser.add_argument("--notice", default="")
    parser.add_argument("--study", default="", help="JSON with chapter notes and quiz items.")
    parser.add_argument("--story", default="", help="JSON with people and timeline written from the chapters.")
    args = parser.parse_args()

    brief_path = Path(args.brief)
    if not brief_path.is_file():
        die(f"Brief JSON not found: {brief_path}", f"找不到 brief JSON：{brief_path}")
    brief = load_json(brief_path)
    features = brief.get("detected_features") or {}
    mode = args.mode or features.get("suggested_mode") or "custom"
    theme = args.theme or features.get("suggested_theme") or "minimal"
    if mode not in MODES or theme not in THEMES:
        die("Unknown mode or theme.", "模式或主题无法识别。")

    if args.modules.strip():
        modules = [item.strip() for item in args.modules.split(",") if item.strip()]
        unknown = [item for item in modules if item not in MODES["custom"]]
        if unknown:
            die(
                "Unknown modules: " + ", ".join(unknown),
                "无法识别的模块：" + "、".join(unknown),
            )
    else:
        modules = list(MODES[mode])

    chapters_out = []
    body_path = Path(args.body) if args.body else sibling(brief_path, "body")
    if not body_path.is_file():
        die(
            "Body JSON is missing. Parse with --body. The page always includes the full text.",
            "没有 body JSON。请用 --body 解析。页面一律收入全文。",
        )
    body_chapters = {}
    for chapter in load_json(body_path).get("chapters") or []:
        body_chapters[chapter.get("id")] = chapter.get("content") or ""
    print(
        "Full text will be embedded in this HTML. Keep it for personal study. Do not publish copyrighted text.",
        file=__import__("sys").stderr,
    )
    print("全文会写进这个 HTML。仅限个人学习，不要公开受版权保护的正文。", file=__import__("sys").stderr)

    study_notes = {}
    study_quiz = []
    if args.study:
        study_path = Path(args.study)
        if not study_path.is_file():
            die(f"Study JSON not found: {study_path}", f"找不到笔记 JSON：{study_path}")
        study = load_json(study_path)
        for key, value in (study.get("chapters") or {}).items():
            if isinstance(value, str):
                study_notes[key] = value.strip()
            elif isinstance(value, dict):
                study_notes[key] = str(value.get("note") or "").strip()
        study_quiz = study.get("quiz") or []

    story_people = []
    story_timeline = []
    if args.story:
        story_path = Path(args.story)
        if not story_path.is_file():
            die(f"Story JSON not found: {story_path}", f"找不到人物时间线 JSON：{story_path}")
        story = load_json(story_path)
        story_people = story.get("people") or []
        story_timeline = story.get("timeline") or []

    for chapter in brief.get("chapters") or []:
        text = body_chapters.get(chapter["id"], "")
        chapters_out.append(
            {
                "id": chapter["id"],
                "title": chapter.get("title") or chapter["id"],
                "level": chapter.get("level") or 1,
                "word_count": chapter.get("word_count") or 0,
                "text": text,
                "is_excerpt": False,
                "study_note": study_notes.get(chapter["id"], ""),
            }
        )
    chapters_out = attach_section_blurbs(chapters_out)

    cover = {"exists": False, "media_type": "", "base64": ""}
    cover_path = sibling(brief_path, "cover")
    if cover_path.is_file():
        cover_file = load_json(cover_path)
        if cover_file.get("base64"):
            cover = {
                "exists": True,
                "media_type": cover_file.get("media_type") or "image/jpeg",
                "base64": cover_file["base64"],
            }

    motif = {"exists": False, "media_type": "", "base64": ""}
    if args.image:
        image_path = Path(args.image)
        if not image_path.is_file():
            die(f"Image not found: {image_path}", f"找不到图片：{image_path}")
        raw = image_path.read_bytes()
        if len(raw) > COVER_BYTE_LIMIT:
            die("Image is too large to embed.", "图片太大，无法嵌进页面。")
        motif = {
            "exists": True,
            "media_type": mimetypes.guess_type(image_path.name)[0] or "image/jpeg",
            "base64": base64.standard_b64encode(raw).decode("ascii"),
        }

    notice = args.notice.strip()
    if not notice:
        notice = "本页包含全文，仅供个人学习，请勿传播。 / Full text is included for personal study. Do not redistribute."

    payload = {
        "metadata": brief.get("metadata") or {},
        "cover": cover,
        "motif": motif,
        "chapters": chapters_out,
        "include_full_text": True,
        "presentation": {
            "mode": mode,
            "theme": theme,
            "cover_color": args.cover_color,
            "accent": args.accent,
            "paper": args.paper,
            "paper_light": args.paper_light,
            "paper_dark": args.paper_dark,
            "pattern": args.pattern,
            "divider": args.divider,
            "epigraph": args.epigraph,
            "modules": modules,
            "ui": args.ui,
        },
        "notice": notice,
        "quiz": study_quiz,
        "people": story_people,
        "timeline": story_timeline,
    }
    blob = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    title = html_escape((payload["metadata"].get("title") or "Book"))
    dark = "1" if theme in DARK_THEMES else "0"
    html = (
        SHELL.read_text(encoding="utf-8")
        
        .replace("__THEME__", theme)
        .replace("__MODE__", mode)
        .replace("__DARK__", dark)
        .replace("__UI__", args.ui)
        .replace("__CSS__", reader_css())
        .replace("__JS__", JS.read_text(encoding="utf-8"))
        .replace("__TITLE__", title.replace("_", "&#95;"))
        .replace("__BOOK_JSON__", blob)
    )
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
