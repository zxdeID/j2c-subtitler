import unittest

from backend.app.config.settings import AppSettings, load_settings, save_settings


class SettingsTests(unittest.TestCase):
    def test_settings_round_trip(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            settings = AppSettings(translation_model="deepseek-chat", target_language="简体中文")

            save_settings(path, settings)

            self.assertEqual(load_settings(path).translation_model, "deepseek-chat")

    def test_default_transcription_settings_use_balanced_quality(self):
        settings = AppSettings()

        self.assertEqual(settings.asr_backend, "auto")
        self.assertEqual(settings.asr_model_size, "small")
        self.assertEqual(settings.asr_quality_preset, "balanced")
        self.assertEqual(settings.asr_beam_size, 5)
        self.assertTrue(settings.asr_vad_filter)


if __name__ == "__main__":
    unittest.main()
