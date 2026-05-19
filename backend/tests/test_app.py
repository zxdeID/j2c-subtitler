import unittest

from backend.app.main import create_app


class AppTests(unittest.TestCase):
    def test_health_endpoint_returns_ok(self):
        app = create_app()
        response = app.handle_request("GET", "/api/health")

        self.assertEqual(response, {"status": "ok"})

    def test_post_settings_saves_provider_configuration(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            app = create_app(config_path=config_path)

            response = app.handle_request(
                "POST",
                "/api/settings",
                {
                    "translation_provider": "deepseek",
                    "api_base_url": "https://api.deepseek.com/v1",
                    "api_key": "sk-test",
                    "translation_model": "deepseek-chat",
                    "target_language": "简体中文",
                    "temperature": 0.2,
                    "batch_size": 20,
                    "request_timeout": 120,
                    "system_prompt": "忠实翻译",
                },
            )

            self.assertEqual(response["api_base_url"], "https://api.deepseek.com/v1")
            self.assertEqual(app.handle_request("GET", "/api/settings")["translation_model"], "deepseek-chat")

    def test_post_tasks_adds_multiple_files_to_queue(self):
        app = create_app()

        response = app.handle_request("POST", "/api/tasks", {"paths": ["a.mp4", "b.wav"]})

        self.assertEqual([task["source_path"] for task in response], ["a.mp4", "b.wav"])
        self.assertEqual([task["status"] for task in app.handle_request("GET", "/api/tasks")], ["waiting", "waiting"])

    def test_post_tasks_start_returns_updated_queue(self):
        app = create_app()
        app.handle_request("POST", "/api/tasks", {"paths": ["a.mp4"]})

        response = app.handle_request("POST", "/api/tasks/start", {})

        self.assertEqual(response[0]["status"], "failed")
        self.assertEqual(response[0]["stage"], "识别模块未接入")


if __name__ == "__main__":
    unittest.main()
