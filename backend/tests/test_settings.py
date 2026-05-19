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


if __name__ == "__main__":
    unittest.main()
