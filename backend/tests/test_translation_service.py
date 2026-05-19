import unittest

from backend.app.subtitles.srt import SubtitleSegment
from backend.app.translation.providers import StaticTranslationProvider
from backend.app.translation.service import translate_segments


class TranslationServiceTests(unittest.TestCase):
    def test_translate_segments_preserves_index_and_timestamps(self):
        source = [
            SubtitleSegment(
                index=7,
                start="00:00:01,000",
                end="00:00:02,000",
                text="こんにちは",
            )
        ]
        provider = StaticTranslationProvider({"こんにちは": "你好"})

        result = translate_segments(
            source,
            provider,
            target_language="简体中文",
            system_prompt="忠实翻译",
        )

        self.assertEqual(
            result,
            [
                SubtitleSegment(
                    index=7,
                    start="00:00:01,000",
                    end="00:00:02,000",
                    text="你好",
                )
            ],
        )


if __name__ == "__main__":
    unittest.main()
