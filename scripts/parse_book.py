"""Parse epub, txt, mobi, or azw3 into brief JSON.

Pass --body as well. The HTML page always includes the chapter text from that file.
The brief itself keeps short excerpts for the confirmation questions.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from azw3_to_json import parse_azw3
from common import die, output_paths, write_json
from epub_to_json import parse_epub
from mobi_to_json import parse_mobi
from txt_to_json import parse_txt


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse a book into brief JSON. Pass --body to also write the chapter text.")
    parser.add_argument("--input", required=True, help="Book path, or - for pasted stdin text.")
    parser.add_argument("--output", required=True, help="A .json file or a directory.")
    parser.add_argument("--format", default="json", choices=["json"])
    parser.add_argument(
        "--body",
        action="store_true",
        help="Write the chapter text to a sibling .body.json. The renderer requires it.",
    )
    parser.add_argument("--title", default="", help="Title override for txt or pasted text.")
    parser.add_argument("--author", default="")
    parser.add_argument("--year", default="")
    args = parser.parse_args()

    if args.input == "-":
        brief, body, cover = parse_txt(None, text=sys.stdin.read(), title=args.title)
    else:
        path = Path(args.input)
        if not path.is_file():
            die(f"File not found: {path}", f"找不到文件：{path}")
        suffix = path.suffix.lower()
        if suffix == ".epub":
            brief, body, cover = parse_epub(path)
        elif suffix == ".azw3":
            brief, body, cover = parse_azw3(path)
        elif suffix == ".mobi":
            brief, body, cover = parse_mobi(path)
        elif suffix == ".txt":
            brief, body, cover = parse_txt(path, title=args.title)
        else:
            die(
                "Supported inputs: .epub, .txt, and optional .azw3 or .mobi.",
                "支持 .epub、.txt，以及可选的 .azw3 或 .mobi。",
            )
    if args.title:
        brief["metadata"]["title"] = args.title
    if args.author:
        brief["metadata"]["author"] = args.author
    if args.year:
        brief["metadata"]["year"] = args.year

    brief_path, body_path, cover_path = output_paths(Path(args.output))
    write_json(brief_path, brief)
    print(brief_path)
    if args.body:
        write_json(body_path, body)
        print(body_path)
    if cover and cover.get("base64"):
        write_json(cover_path, cover)
        print(cover_path)


if __name__ == "__main__":
    main()
