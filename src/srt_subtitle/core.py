import re
from typing import List, NamedTuple


class Subtitle(NamedTuple):
    """A single subtitle cue.

    Using NamedTuple keeps the record immutable and hashable, which makes it
    safe to use as a dictionary key and avoids accidental mutation while
    iterating over parsed data.  The fields are deliberately the three things
    every SRT consumer needs; anything else (styling, positioning) is left to
    the caller because SubRip extensions are non-standard and rare.
    """

    start: str
    end: str
    text: str


# An SRT timestamp is HH:MM:SS,mmm.  We deliberately do not accept a missing
# milliseconds field or a dot separator: the SubRip spec requires a comma, and
# silently accepting a dot would hide malformed input from the caller.
_TIMESTAMP = r"\d{2}:\d{2}:\d{2},\d{3}"
_TIMESTAMP_RE = re.compile(_TIMESTAMP)


# Matches a cue: an optional index line, then a start timestamp, '-->', an end
# timestamp, then the text block.  The index is captured but not returned
# because it is redundant: the order of the returned list is the index.
_CUE_RE = re.compile(
    rf"(?:\d+\s*\n)?"
    rf"({_TIMESTAMP})\s*-->\s*({_TIMESTAMP})\s*\n"
    rf"(.*?)(?=\n\s*\n|\Z)",
    re.DOTALL,
)


def parse(text: str) -> List[Subtitle]:
    """Parse SRT-formatted *text* into a list of :class:`Subtitle` records.

    The parser is intentionally lenient about blank lines and the optional
    numeric index line: real-world SRT files are frequently hand-edited and
    contain stray blank lines or missing indices.  It is strict about the
    timestamp format, because a malformed timestamp means the cue cannot be
    timed correctly and silently skipping it would lose data.

    Raises :class:`ValueError` if a timestamp-shaped region exists but does
    not match the required ``HH:MM:SS,mmm`` form, or if a cue is missing its
    text block.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a str")

    subtitles: List[Subtitle] = []
    pos = 0
    length = len(text)

    while pos < length:
        # Skip any leading whitespace-only lines between cues.
        while pos < length and text[pos] in "\r\n":
            pos += 1
        if pos >= length:
            break

        match = _CUE_RE.match(text, pos)
        if match is None:
            # Distinguish "this is not a cue at all" from "this looks like a
            # cue but the timestamp is malformed".  The latter is almost
            # always a real bug in the file, so we raise rather than skip.
            remainder = text[pos:]
            if "-->" in remainder:
                raise ValueError(
                    f"malformed cue at offset {pos}: expected "
                    f"HH:MM:SS,mmm --> HH:MM:SS,mmm"
                )
            break

        start, end, body = match.group(1), match.group(2), match.group(3)
        if body == "":
            raise ValueError(f"cue at offset {pos} has no text")

        # Strip a single trailing newline that belongs to the cue separator,
        # not to the subtitle text itself.  Internal blank lines are kept
        # because multi-line subtitles are legal and meaningful.
        body = body.rstrip("\r\n")
        subtitles.append(Subtitle(start=start, end=end, text=body))
        pos = match.end()

    return subtitles


def serialize(subtitles: List[Subtitle]) -> str:
    """Serialize *subtitles* back into SRT-formatted text.

    The output uses ``\n`` line endings and a trailing blank line after the
    final cue, which is what most players and editors expect.  Indices are
    regenerated starting at 1; the input indices are not preserved because
    they are positional metadata, not content.
    """
    if not isinstance(subtitles, list):
        raise TypeError("subtitles must be a list")

    parts: List[str] = []
    for index, subtitle in enumerate(subtitles, start=1):
        if not isinstance(subtitle, Subtitle):
            raise TypeError(
                f"item {index} is {type(subtitle).__name__}, not Subtitle"
            )
        if not _TIMESTAMP_RE.fullmatch(subtitle.start):
            raise ValueError(f"invalid start timestamp: {subtitle.start!r}")
        if not _TIMESTAMP_RE.fullmatch(subtitle.end):
            raise ValueError(f"invalid end timestamp: {subtitle.end!r}")
        if subtitle.text == "":
            raise ValueError(f"subtitle {index} has empty text")

        parts.append(f"{index}\n")
        parts.append(f"{subtitle.start} --> {subtitle.end}\n")
        parts.append(subtitle.text)
        parts.append("\n\n")

    return "".join(parts)
