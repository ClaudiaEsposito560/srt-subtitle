import unittest

from srt_subtitle import Subtitle, parse, serialize


class ParseTests(unittest.TestCase):
    def test_single_cue(self):
        text = (
            "1\n"
            "00:00:01,000 --> 00:00:02,000\n"
            "Hello, world!\n"
        )
        self.assertEqual(
            parse(text),
            [Subtitle("00:00:01,000", "00:00:02,000", "Hello, world!")],
        )

    def test_multiple_cues(self):
        text = (
            "1\n"
            "00:00:01,000 --> 00:00:02,000\n"
            "First\n"
            "\n"
            "2\n"
            "00:00:03,000 --> 00:00:04,000\n"
            "Second\n"
        )
        self.assertEqual(
            parse(text),
            [
                Subtitle("00:00:01,000", "00:00:02,000", "First"),
                Subtitle("00:00:03,000", "00:00:04,000", "Second"),
            ],
        )

    def test_multiline_text(self):
        text = (
            "1\n"
            "00:00:01,000 --> 00:00:02,000\n"
            "Line one\n"
            "Line two\n"
        )
        self.assertEqual(
            parse(text),
            [Subtitle("00:00:01,000", "00:00:02,000", "Line one\nLine two")],
        )

    def test_missing_index_is_accepted(self):
        text = "00:00:01,000 --> 00:00:02,000\nNo index\n"
        self.assertEqual(
            parse(text),
            [Subtitle("00:00:01,000", "00:00:02,000", "No index")],
        )

    def test_extra_blank_lines_between_cues(self):
        text = (
            "1\n"
            "00:00:01,000 --> 00:00:02,000\n"
            "One\n"
            "\n"
            "\n"
            "2\n"
            "00:00:03,000 --> 00:00:04,000\n"
            "Two\n"
        )
        self.assertEqual(
            parse(text),
            [
                Subtitle("00:00:01,000", "00:00:02,000", "One"),
                Subtitle("00:00:03,000", "00:00:04,000", "Two"),
            ],
        )

    def test_carriage_returns_are_tolerated(self):
        text = (
            "1\r\n"
            "00:00:01,000 --> 00:00:02,000\r\n"
            "Windows line endings\r\n"
        )
        self.assertEqual(
            parse(text),
            [Subtitle("00:00:01,000", "00:00:02,000", "Windows line endings")],
        )

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(parse(""), [])
        self.assertEqual(parse("\n\n"), [])

    def test_malformed_timestamp_raises(self):
        text = (
            "1\n"
            "00:00:01.000 --> 00:00:02,000\n"
            "Dot instead of comma\n"
        )
        with self.assertRaises(ValueError):
            parse(text)

    def test_cue_without_text_raises(self):
        text = "1\n00:00:01,000 --> 00:00:02,000\n"
        with self.assertRaises(ValueError):
            parse(text)

    def test_non_string_raises_type_error(self):
        with self.assertRaises(TypeError):
            parse(b"1\n00:00:01,000 --> 00:00:02,000\nHi\n")


class SerializeTests(unittest.TestCase):
    def test_round_trip(self):
        subtitles = [
            Subtitle("00:00:01,000", "00:00:02,000", "Hello"),
            Subtitle("00:00:03,000", "00:00:04,000", "World\nagain"),
        ]
        text = serialize(subtitles)
        self.assertEqual(parse(text), subtitles)

    def test_indices_are_regenerated(self):
        subtitles = [
            Subtitle("00:00:01,000", "00:00:02,000", "A"),
            Subtitle("00:00:03,000", "00:00:04,000", "B"),
        ]
        text = serialize(subtitles)
        self.assertTrue(text.startswith("1\n"))
        self.assertIn("\n2\n", text)

    def test_empty_list_serializes_to_empty_string(self):
        self.assertEqual(serialize([]), "")

    def test_invalid_timestamp_raises(self):
        with self.assertRaises(ValueError):
            serialize([Subtitle("not-a-time", "00:00:02,000", "x")])

    def test_empty_text_raises(self):
        with self.assertRaises(ValueError):
            serialize([Subtitle("00:00:01,000", "00:00:02,000", "")])

    def test_non_list_raises_type_error(self):
        with self.assertRaises(TypeError):
            serialize("not a list")

    def test_non_subtitle_item_raises_type_error(self):
        with self.assertRaises(TypeError):
            serialize(["not a subtitle"])


if __name__ == "__main__":
    unittest.main()
