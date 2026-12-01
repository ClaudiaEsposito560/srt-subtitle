# srt-subtitle

Parses and serializes SubRip subtitle files into structured records with `start`, `end`, and `text` fields.

```python
from srt_subtitle import Subtitle, parse, serialize

text = """1
00:00:01,000 --> 00:00:02,000
Hello, world!

2
00:00:03,000 --> 00:00:04,000
Second line
"""

subtitles = parse(text)
assert subtitles[0] == Subtitle("00:00:01,000", "00:00:02,000", "Hello, world!")

rendered = serialize(subtitles)
assert parse(rendered) == subtitles
```

## Why this exists

Most SRT libraries either pull in a parser combinator or a full media stack. For a task that is fundamentally a regular-expression split, that is a lot of surface area to audit. This library is one module with two functions and one record type, using only the standard library.

The trade-off is scope: it handles the SubRip format as it is actually written, not every extension that has ever been bolted onto it. Styling tags, positioning coordinates, and non-standard separators are preserved verbatim inside `text` but are not interpreted. If you need to render those, you are better served by a library that models them.

## The awkward edge

Timestamps are validated strictly: `HH:MM:SS,mmm` with a comma. A file that uses a dot (`00:00:01.000`) raises `ValueError` rather than silently producing a cue that no player will time correctly. The parser is lenient about the things that do not affect timing — missing index lines, extra blank lines between cues, and CRLF line endings are all accepted — because those appear constantly in hand-edited files. The split is deliberate: formatting noise is forgiven, timing errors are not.

`parse` returns a `list` of `Subtitle` named tuples in file order. `serialize` takes such a list and regenerates indices from 1; the original index numbers are not preserved.

## Performance

The window keeps a bounded buffer, so `push` is constant time and memory does not
grow with the length of the stream. `peak` and `trough` are linear in the window
size, which is the trade that keeps `push` cheap.

