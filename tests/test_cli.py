import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from chunker.cli import main


def run(argv):
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "notes.txt"
        self.path.write_text(
            "Alpha one. Beta two. Gamma three. Delta four.", encoding="utf-8"
        )

    def test_json_output(self):
        code, out, _ = run([str(self.path), "--size", "30", "--overlap", "10", "--json"])
        self.assertEqual(code, 0)
        records = json.loads(out)
        self.assertGreater(len(records), 1)
        self.assertEqual(records[0]["index"], 0)
        self.assertIn("text", records[0])

    def test_out_file(self):
        target = Path(self.tmp.name) / "chunks.txt"
        code, out, _ = run([str(self.path), "--out", str(target)])
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        self.assertIn("chunk 0", target.read_text(encoding="utf-8"))

    def test_missing_file(self):
        code, _, err = run([str(Path(self.tmp.name) / "absent.txt")])
        self.assertEqual(code, 2)
        self.assertIn("chunker:", err)

    def test_bad_overlap(self):
        code, _, err = run([str(self.path), "--size", "50", "--overlap", "60"])
        self.assertEqual(code, 2)
        self.assertIn("overlap", err)
