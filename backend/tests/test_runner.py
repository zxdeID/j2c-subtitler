import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.app.tasks.runner import DependencyCheck, MediaTranscriptionRunner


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
            )

            result = runner.run(str(source))

            self.assertEqual(result.stage, "日语字幕已生成")
            self.assertEqual(result.progress, 60)
            self.assertEqual(Path(result.ja_srt_path).read_text(encoding="utf-8").splitlines()[2], "こんにちは")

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
