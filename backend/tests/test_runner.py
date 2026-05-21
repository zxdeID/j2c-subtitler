import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.app.config.settings import AppSettings
from backend.app.tasks.runner import DependencyCheck, MediaTranscriptionRunner
from backend.app.translation.providers import StaticTranslationProvider


class RunnerTests(unittest.TestCase):
    def test_runner_reports_missing_asr_package_when_both_whisper_backends_are_missing(self):
        runner = MediaTranscriptionRunner(
            dependency_check=DependencyCheck(
                ffmpeg_path="ffmpeg",
                has_faster_whisper=False,
                has_whisper=False,
            )
        )

        with self.assertRaisesRegex(RuntimeError, "faster-whisper 或 openai-whisper"):
            runner.run("a.mp4")

    def test_runner_reports_missing_ffmpeg(self):
        runner = MediaTranscriptionRunner(
            dependency_check=DependencyCheck(
                ffmpeg_path=None,
                has_faster_whisper=True,
                has_whisper=False,
            )
        )

        with self.assertRaisesRegex(RuntimeError, "ffmpeg"):
            runner.run("a.mp4")

    def test_runner_writes_japanese_srt_from_transcriber_segments(self):
        def fake_transcriber(source_path):
            return [
                {"start": 1.2, "end": 4.0, "text": "こんにちは"},
                {"start": 5.0, "end": 6.5, "text": "世界"},
            ]

        with TemporaryDirectory() as directory:
            source = Path(directory) / "sample.mp4"
            source.write_text("fake media", encoding="utf-8")
            runner = MediaTranscriptionRunner(
                dependency_check=DependencyCheck(
                    ffmpeg_path="ffmpeg",
                    has_faster_whisper=False,
                    has_whisper=True,
                ),
                output_dir=Path(directory),
                transcriber=fake_transcriber,
                translation_provider=StaticTranslationProvider({"こんにちは": "你好", "世界": "世界"}),
            )

            result = runner.run(str(source))

            self.assertEqual(result.stage, "中文字幕已生成")
            self.assertEqual(result.progress, 100)
            self.assertEqual(Path(result.ja_srt_path).read_text(encoding="utf-8").splitlines()[2], "こんにちは")

    def test_runner_writes_translated_srt_with_original_timestamps(self):
        def fake_transcriber(source_path):
            return [
                {"start": 1.2, "end": 4.0, "text": "こんにちは"},
                {"start": 5.0, "end": 6.5, "text": "世界"},
            ]

        with TemporaryDirectory() as directory:
            source = Path(directory) / "sample.mp4"
            source.write_text("fake media", encoding="utf-8")
            runner = MediaTranscriptionRunner(
                dependency_check=DependencyCheck(
                    ffmpeg_path="ffmpeg",
                    has_faster_whisper=False,
                    has_whisper=True,
                ),
                output_dir=Path(directory),
                transcriber=fake_transcriber,
                translation_provider=StaticTranslationProvider({"こんにちは": "你好", "世界": "世界"}),
            )

            result = runner.run(str(source))
            translated = Path(result.translated_srt_path).read_text(encoding="utf-8")

            self.assertEqual(result.stage, "中文字幕已生成")
            self.assertEqual(result.progress, 100)
            self.assertIn("00:00:01,200 --> 00:00:04,000", translated)
            self.assertIn("你好", translated)

    def test_runner_writes_subtitles_next_to_source_by_default(self):
        def fake_transcriber(source_path):
            return [{"start": 1.2, "end": 4.0, "text": "こんにちは"}]

        with TemporaryDirectory() as directory:
            source_dir = Path(directory) / "media"
            source_dir.mkdir()
            source = source_dir / "sample.mp4"
            source.write_text("fake media", encoding="utf-8")
            runner = MediaTranscriptionRunner(
                dependency_check=DependencyCheck(
                    ffmpeg_path="ffmpeg",
                    has_faster_whisper=False,
                    has_whisper=True,
                ),
                transcriber=fake_transcriber,
                translation_provider=StaticTranslationProvider({"こんにちは": "你好"}),
            )

            result = runner.run(str(source))

            self.assertEqual(Path(result.ja_srt_path).parent, source_dir)
            self.assertEqual(Path(result.translated_srt_path).parent, source_dir)
            self.assertTrue((source_dir / "sample.ja.srt").exists())
            self.assertTrue((source_dir / "sample.zh-Hans.srt").exists())

    def test_runner_prefers_faster_whisper_when_both_backends_are_available(self):
        runner = MediaTranscriptionRunner(
            dependency_check=DependencyCheck(
                ffmpeg_path="ffmpeg",
                has_faster_whisper=True,
                has_whisper=True,
            )
        )

        self.assertEqual(runner.select_backend(), "faster-whisper")

    def test_runner_uses_openai_whisper_when_faster_whisper_is_missing(self):
        runner = MediaTranscriptionRunner(
            dependency_check=DependencyCheck(
                ffmpeg_path="ffmpeg",
                has_faster_whisper=False,
                has_whisper=True,
            )
        )

        self.assertEqual(runner.select_backend(), "openai-whisper")

    def test_runner_respects_manual_backend_selection(self):
        runner = MediaTranscriptionRunner(
            dependency_check=DependencyCheck(
                ffmpeg_path="ffmpeg",
                has_faster_whisper=True,
                has_whisper=True,
            )
        )

        self.assertEqual(runner.select_backend(AppSettings(asr_backend="openai-whisper")), "openai-whisper")

    def test_faster_whisper_uses_quality_settings(self):
        captured = {}

        class FakeModel:
            def transcribe(self, source_path, **kwargs):
                captured["source_path"] = source_path
                captured["kwargs"] = kwargs
                return [type("Segment", (), {"start": 1.0, "end": 2.0, "text": "こんにちは"})()], {}

        def fake_factory(model_size, device, compute_type):
            captured["model_size"] = model_size
            captured["device"] = device
            captured["compute_type"] = compute_type
            return FakeModel()

        runner = MediaTranscriptionRunner(faster_whisper_model_factory=fake_factory)
        settings = AppSettings(
            asr_model_size="medium",
            asr_beam_size=7,
            asr_vad_filter=True,
            asr_initial_prompt="これは日本語の会話です。",
        )

        segments = runner._transcribe_with_faster_whisper("sample.mp4", settings)

        self.assertEqual(captured["model_size"], "medium")
        self.assertEqual(captured["kwargs"]["language"], "ja")
        self.assertEqual(captured["kwargs"]["beam_size"], 7)
        self.assertTrue(captured["kwargs"]["vad_filter"])
        self.assertEqual(captured["kwargs"]["initial_prompt"], "これは日本語の会話です。")
        self.assertEqual(segments[0]["text"], "こんにちは")

    def test_openai_whisper_uses_quality_settings(self):
        captured = {}

        class FakeModel:
            def transcribe(self, source_path, **kwargs):
                captured["source_path"] = source_path
                captured["kwargs"] = kwargs
                return {"segments": [{"start": 1.0, "end": 2.0, "text": "こんにちは"}]}

        def fake_loader(model_size):
            captured["model_size"] = model_size
            return FakeModel()

        runner = MediaTranscriptionRunner(openai_whisper_model_loader=fake_loader)
        settings = AppSettings(
            asr_model_size="small",
            asr_beam_size=5,
            asr_initial_prompt="これは日本語の会話です。",
        )

        segments = runner._transcribe_with_openai_whisper("sample.mp4", settings)

        self.assertEqual(captured["model_size"], "small")
        self.assertEqual(captured["kwargs"]["language"], "ja")
        self.assertEqual(captured["kwargs"]["beam_size"], 5)
        self.assertEqual(captured["kwargs"]["initial_prompt"], "これは日本語の会話です。")
        self.assertEqual(segments[0]["text"], "こんにちは")
