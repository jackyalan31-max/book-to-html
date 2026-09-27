"""Optional AZW3 path. Unencrypted files use the pip package `mobi`; Calibre is only a fallback."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from common import die
from epub_to_json import parse_epub


def parse_with_calibre(path: Path, label: str):
    converter = shutil.which("ebook-convert")
    if not converter:
        die(
            f"{label} needs Calibre. Install it, put ebook-convert on PATH, or convert this file to EPUB first.",
            f"{label} 需要本机已安装 Calibre，并把 ebook-convert 放进 PATH。也可以先把文件转成 EPUB。",
        )
    with tempfile.TemporaryDirectory(prefix="b2h-") as folder:
        epub_path = Path(folder) / "converted.epub"
        try:
            subprocess.run(
                [converter, str(path), str(epub_path)],
                check=True,
                capture_output=True,
                text=True,
            )
        except subprocess.CalledProcessError as exc:
            detail = (exc.stderr or exc.stdout or "").strip()
            die(
                f"ebook-convert failed. {detail}",
                f"ebook-convert 转换失败。{detail}",
            )
        if not epub_path.exists():
            die("ebook-convert did not write an EPUB.", "ebook-convert 没有生成 EPUB。")
        return parse_epub(epub_path)


def parse_azw3(path: Path):
    """Prefer the pip unpacker. Calibre remains a fallback for odd unencrypted files."""
    try:
        from mobi_to_json import unpack_kindle

        return unpack_kindle(path)
    except SystemExit:
        raise
    except Exception:
        return parse_with_calibre(path, "AZW3")
