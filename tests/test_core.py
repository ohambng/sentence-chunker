import tempfile
import unittest
from pathlib import Path

from chunker.core import chunk_path, chunk_text, sentence_spans


class SentenceSpansTest(unittest.TestCase):
    def test_splits_on_terminators(self):
        text = "One. Two! Three?"
        spans = sentence_spans(text)
        self.assertEqual([text[a:b] for a, b in spans], ["One.", "Two!", "Three?"])

    def test_ignores_blank_runs(self):
        text = "Alpha.\n\n\nBeta."
        spans = sentence_spans(text)
        self.assertEqual([text[a:b] for a, b in spans], ["Alpha.", "Beta."])

    def test_offsets_point_into_source(self):
        text = "First point. Second point."
        for start, end in sentence_spans(text):
            self.assertEqual(text[start:end], text[start:end].strip())


class ChunkTextTest(unittest.TestCase):
    def test_short_text_is_single_chunk(self):
        text = "Short note. Still short."
        chunks = chunk_text(text, size=200, overlap=20)
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0].text, text)
        self.assertEqual(chunks[0].index, 0)

    def test_chunks_respect_size_limit(self):
        text = " ".join(f"Sentence {i} carries a little context." for i in range(40))
        chunks = chunk_text(text, size=160, overlap=40)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(chunk.length, 160)

    def test_chunks_advance_through_document(self):
        text = " ".join(f"Line {i} is short." for i in range(30))
        chunks = chunk_text(text, size=120, overlap=40)
        self.assertGreater(len(chunks), 1)
        for previous, current in zip(chunks, chunks[1:]):
            self.assertGreater(current.start, previous.start)
            self.assertGreaterEqual(current.end, previous.end)
        self.assertEqual(chunks[-1].end, len(text))

    def test_overlap_rewinds_to_sentence_start(self):
        text = " ".join(f"Line {i} is short." for i in range(30))
        chunks = chunk_text(text, size=120, overlap=40)
        self.assertLess(chunks[1].start, chunks[0].end)
        self.assertGreater(chunks[1].start, chunks[0].start)

    def test_overlap_seam_repeats_context(self):
        text = "Alpha one. Bravo two. Charlie three. Delta four. Echo five."
        chunks = chunk_text(text, size=30, overlap=12)
        self.assertGreater(len(chunks), 1)
        self.assertIn("Bravo two.", chunks[0].text)
        self.assertIn("Bravo two.", chunks[1].text)

    def test_long_sentence_is_hard_split(self):
        text = " ".join(["word"] * 200) + "."
        chunks = chunk_text(text, size=100, overlap=10)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(chunk.length, 100)

    def test_empty_text_produces_no_chunks(self):
        self.assertEqual(chunk_text("   \n\n "), [])

    def test_rejects_invalid_limits(self):
        with self.assertRaises(ValueError):
            chunk_text("text", size=0)
        with self.assertRaises(ValueError):
            chunk_text("text", size=100, overlap=-1)
        with self.assertRaises(ValueError):
            chunk_text("text", size=100, overlap=100)


class ChunkPathTest(unittest.TestCase):
    def test_reads_file_from_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.txt"
            path.write_text("Alpha. Beta. Gamma.", encoding="utf-8")
            chunks = chunk_path(path, size=8, overlap=0)
        self.assertGreaterEqual(len(chunks), 2)
        self.assertTrue(chunks[0].text.startswith("Alpha."))
