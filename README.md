# sentence-chunker

Split long documents into overlapping chunks that end on sentence
boundaries, so retrieval pipelines keep whole thoughts together.

    pip install -e .
    chunker notes.txt --size 1200 --overlap 150

Chunks never exceed `--size` characters. A single sentence longer than
the limit is hard-split at the nearest word boundary. Overlap is
sentence aligned, so the shared context is the tail sentences of the
previous chunk rather than an exact character count.

`--json` prints one record per chunk with `index`, `start`, `end` and
`text`; `--out FILE` writes the result to disk instead. Empty input
produces no chunks.

Tests run on the standard library alone:

    python -m unittest discover -s tests
