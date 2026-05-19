import unittest

from backend.app.subtitles.srt import SubtitleSegment, parse_srt, serialize_srt


class SrtTests(unittest.TestCase):
    def test_parse_srt_reads_index_timestamps_and_multiline_text(self):
        content = "1\n00:00:01,200 --> 00:00:04,000\nこんにちは\n世界\n\n"

        self.assertEqual(
            parse_srt(content),
            [
                SubtitleSegment(
                    index=1,
                    start="00:00:01,200",
                    end="00:00:04,000",
                    text="こんにちは\n世界",
                )
            ],
        )

    def test_serialize_srt_writes_standard_blocks(self):
        content = serialize_srt([
            SubtitleSegment(index=1, start="00:00:01,200", end="00:00:04,000", text="你好")
        ])

        self.assertEqual(content, "1\n00:00:01,200 --> 00:00:04,000\n你好\n\n")


if __name__ == "__main__":
    unittest.main()
