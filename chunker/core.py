"""Sentence-aware chunking for long documents.

Sentences are packed greedily until the next one would push a chunk past
``size`` characters. Consecutive chunks then rewind to a sentence boundary
so they share roughly ``overlap`` characters of trailing context.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

SENTENCE_BREAK = re.compile(r"(?<=[.!?])[ \t\n]+")
DEFAULT_SIZE = 1200
DEFAULT_OVERLAP = 150


@dataclass(frozen=True)
class Chunk:
    """One slice of the source document."""

    index: int
    text: str
    start: int
    end: int

    @property
    def length(self) -> int:
        """Number of characters covered by this chunk."""
        return self.end - self.start

    def as_dict(self) -> dict:
        """Return a JSON-friendly representation."""
        return {
            "index": self.index,
            "start": self.start,
            "end": self.end,
            "text": self.text,
        }


def sentence_spans(text: str) -> list[tuple[int, int]]:
    """Return stripped ``(start, end)`` offsets for every sentence in *text*."""
    raw: list[tuple[int, int]] = []
    cursor = 0
    for match in SENTENCE_BREAK.finditer(text):
        raw.append((cursor, match.start()))
        cursor = match.end()
    raw.append((cursor, len(text)))

    spans: list[tuple[int, int]] = []
    for start, end in raw:
        segment = text[start:end]
        if not segment.strip():
            continue
        lead = len(segment) - len(segment.lstrip())
        trail = len(segment) - len(segment.rstrip())
        spans.append((start + lead, end - trail))
    return spans


def _hard_split(text: str, start: int, end: int, size: int) -> list[tuple[int, int]]:
    """Break one oversized sentence into word-aligned pieces."""
    pieces: list[tuple[int, int]] = []
    while end - start > size:
        cut = text.rfind(" ", start, start + size)
        if cut <= start:
            cut = start + size
        pieces.append((start, cut))
        start = cut
        while start < end and text[start].isspace():
            start += 1
    if start < end:
        pieces.append((start, end))
    return pieces


def _validate(size: int, overlap: int) -> None:
    if size <= 0:
        raise ValueError("size must be greater than zero")
    if overlap < 0:
        raise ValueError("overlap must not be negative")
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")


def chunk_text(text: str, size: int = DEFAULT_SIZE, overlap: int = DEFAULT_OVERLAP) -> list[Chunk]:
    """Split *text* into overlapping, sentence-aligned chunks."""
    _validate(size, overlap)

    spans: list[tuple[int, int]] = []
    for start, end in sentence_spans(text):
        if end - start > size:
            spans.extend(_hard_split(text, start, end, size))
        else:
            spans.append((start, end))

    chunks: list[Chunk] = []
    cursor = 0
    total = len(spans)
    while cursor < total:
        start = spans[cursor][0]
        end = start
        probe = cursor
        while probe < total and spans[probe][1] - start <= size:
            end = spans[probe][1]
            probe += 1
        chunks.append(Chunk(len(chunks), text[start:end], start, end))
        if probe >= total:
            break
        resume = probe
        floor = end - overlap
        while resume > cursor + 1 and spans[resume - 1][0] >= floor:
            resume -= 1
        cursor = resume
    return chunks


def chunk_path(path, size: int = DEFAULT_SIZE, overlap: int = DEFAULT_OVERLAP,
               encoding: str = "utf-8") -> list[Chunk]:
    """Read *path* as text and return its chunks."""
    return chunk_text(Path(path).read_text(encoding=encoding), size=size, overlap=overlap)
