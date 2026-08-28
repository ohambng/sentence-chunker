"""Command line entry point for the chunker."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import DEFAULT_OVERLAP, DEFAULT_SIZE, Chunk, chunk_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="chunker",
        description="Split a text file into overlapping sentence-aligned chunks.",
    )
    parser.add_argument("path", type=Path, help="file to split")
    parser.add_argument(
        "--size",
        type=int,
        default=DEFAULT_SIZE,
        help="maximum characters per chunk (default: %(default)s)",
    )
    parser.add_argument(
        "--overlap",
        type=int,
        default=DEFAULT_OVERLAP,
        help="target characters shared with the previous chunk (default: %(default)s)",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON records")
    parser.add_argument("--out", type=Path, help="write to this file instead of stdout")
    return parser


def render_text(chunks: list[Chunk]) -> str:
    lines: list[str] = []
    for chunk in chunks:
        lines.append(f"--- chunk {chunk.index} [{chunk.start}:{chunk.end}] ---")
        lines.append(chunk.text)
    return "\n".join(lines)


def render_json(chunks: list[Chunk]) -> str:
    return json.dumps([chunk.as_dict() for chunk in chunks], ensure_ascii=False, indent=2)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"chunker: {exc}", file=sys.stderr)
        return 2
    try:
        chunks = chunk_text(text, size=args.size, overlap=args.overlap)
    except ValueError as exc:
        print(f"chunker: {exc}", file=sys.stderr)
        return 2

    payload = render_json(chunks) if args.json else render_text(chunks)
    if args.out is None:
        print(payload)
        return 0
    try:
        args.out.write_text(payload + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"chunker: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
