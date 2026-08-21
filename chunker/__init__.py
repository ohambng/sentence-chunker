"""Sentence-aligned chunking for long documents."""

from .core import Chunk, chunk_path, chunk_text, sentence_spans

__all__ = ["Chunk", "chunk_path", "chunk_text", "sentence_spans"]
__version__ = "0.1.0"
