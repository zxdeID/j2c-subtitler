import unittest

from backend.app.subtitles.srt import SubtitleSegment
from backend.app.translation.providers import OpenAICompatibleTranslationProvider, StaticTranslationProvider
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

    def test_openai_compatible_provider_sends_chat_completion_request(self):
        captured = {}

        def fake_transport(url, headers, payload, timeout):
            captured["url"] = url
            captured["headers"] = headers
            captured["payload"] = payload
            captured["timeout"] = timeout
            return {"choices": [{"message": {"content": "[\"你好\", \"谢谢\"]"}}]}

        provider = OpenAICompatibleTranslationProvider(
            base_url="https://api.example.com/v1",
            api_key="sk-test",
            model="translator-model",
            temperature=0.2,
            timeout=30,
            transport=fake_transport,
        )

        result = provider.translate_batch(["こんにちは", "ありがとう"], "简体中文", "忠实翻译")

        self.assertEqual(result, ["你好", "谢谢"])
        self.assertEqual(captured["url"], "https://api.example.com/v1/chat/completions")
        self.assertEqual(captured["headers"]["Authorization"], "Bearer sk-test")
        self.assertEqual(captured["payload"]["model"], "translator-model")
        self.assertEqual(captured["payload"]["temperature"], 0.2)
        self.assertEqual(captured["timeout"], 30)

    def test_openai_provider_accepts_json_wrapped_in_markdown(self):
        def fake_transport(url, headers, payload, timeout):
            return {"choices": [{"message": {"content": "```json\n[\"你好\"]\n```"}}]}

        provider = OpenAICompatibleTranslationProvider(
            base_url="https://api.example.com/v1",
            api_key="",
            model="translator-model",
            transport=fake_transport,
        )

        self.assertEqual(provider.translate_batch(["こんにちは"], "简体中文", "忠实翻译"), ["你好"])

    def test_openai_provider_reports_non_json_model_output(self):
        def fake_transport(url, headers, payload, timeout):
            return {"choices": [{"message": {"content": "你好"}}]}

        provider = OpenAICompatibleTranslationProvider(
            base_url="https://api.example.com/v1",
            api_key="",
            model="translator-model",
            transport=fake_transport,
        )

        with self.assertRaisesRegex(ValueError, "JSON"):
            provider.translate_batch(["こんにちは"], "简体中文", "忠实翻译")


if __name__ == "__main__":
    unittest.main()
