"""CLI inspection tool to print detected document section outlines and line labels."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.engine.file_text_extractor import extract_structured_text  # noqa: E402
from app.engine.section_detector import SectionMap, detect_sections, label_at  # noqa: E402
from app.engine.section_lines import StructuredText  # noqa: E402

_PREVIEW_LIMIT = 80


def _preview(text: str, limit: int = _PREVIEW_LIMIT) -> str:
    return " ".join(text.split())[:limit]


def _print_sections(structured: StructuredText, smap: SectionMap) -> None:
    print(f"Sections ({len(smap.sections)}):")
    for span in smap.sections:
        snippet = _preview(structured.text[span.start:span.end])
        print(
            f"  {span.type.value:<16} [{span.start}..{span.end}] "
            f"conf={span.confidence:.2f} | {snippet}"
        )


def _print_lines(structured: StructuredText, smap: SectionMap) -> None:
    print(f"\nLines ({len(structured.lines)}):")
    for rec in structured.lines:
        lbl, conf = label_at(smap, rec.start)
        snippet = _preview(rec.text)
        print(f"  {lbl.value:<16} @{rec.start:<6} conf={conf:.2f} | {snippet}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect detected section spans and optional line labels for a document."
    )
    parser.add_argument("file_path", help="Path to PDF, DOCX, or plain text document.")
    parser.add_argument(
        "--lines",
        action="store_true",
        help="Also print each extracted LineRecord with its resolved section label.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.file_path)
    if not path.is_file():
        print(f"Error: file not found: {args.file_path}", file=sys.stderr)
        sys.exit(2)

    structured = extract_structured_text(str(path))
    smap = detect_sections(structured)
    _print_sections(structured, smap)
    if args.lines:
        _print_lines(structured, smap)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
