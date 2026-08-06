import unittest

from backend.app.config.settings import AppSettings, load_settings, save_settings


class InMemorySecretStore:
    """可注入的密钥存储替身，替代真实 keyring 供测试使用。"""

    def __init__(self):
        self._store: dict[str, str] = {}

    def get(self, key: str) -> str:
        return self._store.get(key, "")

    def set(self, key: str, value: str) -> None:
        if value:
            self._store[key] = value
        elif key in self._store:
            del self._store[key]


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


class ApiKeyStorageTests(unittest.TestCase):
    """API Key 不再明文落盘，改由 secret store（生产环境为系统凭据库）托管。"""

    def test_save_settings_does_not_persist_api_key_to_json(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import json

        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            secrets = InMemorySecretStore()
            settings = AppSettings(api_key="sk-secret", translation_model="m")

            save_settings(path, settings, secret_store=secrets)

            on_disk = json.loads(path.read_text(encoding="utf-8"))
            self.assertNotIn("api_key", on_disk)
            self.assertNotIn("sk-secret", path.read_text(encoding="utf-8"))

    def test_save_settings_writes_api_key_to_secret_store(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            secrets = InMemorySecretStore()
            settings = AppSettings(api_key="sk-secret")

            save_settings(path, settings, secret_store=secrets)

            self.assertEqual(secrets.get("translate_flow_api_key"), "sk-secret")

    def test_load_settings_retrieves_api_key_from_secret_store(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            secrets = InMemorySecretStore()
            save_settings(path, AppSettings(translation_model="m"), secret_store=secrets)
            # 配置落盘后，密钥独立存于 keyring（模拟凭据库中已存在密钥的场景）
            secrets.set("translate_flow_api_key", "sk-from-keyring")

            loaded = load_settings(path, secret_store=secrets)

            self.assertEqual(loaded.api_key, "sk-from-keyring")

    def test_load_settings_without_secret_store_returns_empty_api_key(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            save_settings(path, AppSettings(translation_model="m"))

            loaded = load_settings(path)

            self.assertEqual(loaded.api_key, "")

    def test_save_settings_clears_secret_store_when_api_key_emptied(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            secrets = InMemorySecretStore()
            save_settings(path, AppSettings(api_key="sk-old"), secret_store=secrets)
            self.assertEqual(secrets.get("translate_flow_api_key"), "sk-old")

            # 清空后应从 secret store 移除
            save_settings(path, AppSettings(api_key=""), secret_store=secrets)
            self.assertEqual(secrets.get("translate_flow_api_key"), "")


if __name__ == "__main__":
    unittest.main()
