import unittest
from threading import Event

from backend.app.main import create_app
from backend.app.tasks.queue import TaskQueue
from backend.app.tasks.runner import TaskExecutionResult


class InMemorySecretStore:
    """可注入的密钥存储替身，避免测试污染系统凭据库。"""

    def __init__(self):
        self._store: dict[str, str] = {}

    def get(self, key: str) -> str:
        return self._store.get(key, "")

    def set(self, key: str, value: str) -> None:
        if value:
            self._store[key] = value
        elif key in self._store:
            del self._store[key]


class PreviewRunner:
    def __init__(self, directory):
        self.directory = directory

    def run(self, source_path: str) -> TaskExecutionResult:
        ja_path = self.directory / "sample.ja.srt"
        zh_path = self.directory / "sample.zh-Hans.srt"
        ja_path.write_text("1\n00:00:01,200 --> 00:00:04,000\nこんにちは\n\n", encoding="utf-8")
        zh_path.write_text("1\n00:00:01,200 --> 00:00:04,000\n你好\n\n", encoding="utf-8")
        return TaskExecutionResult(
            stage="中文字幕已生成",
            progress=100,
            ja_srt_path=str(ja_path),
            translated_srt_path=str(zh_path),
        )


class WaitingRunner:
    def __init__(self):
        self.started = Event()
        self.release = Event()

    def run(self, source_path: str) -> TaskExecutionResult:
        self.started.set()
        self.release.wait(timeout=2)
        return TaskExecutionResult(stage="已完成", progress=100)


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
            secrets = InMemorySecretStore()
            app = create_app(config_path=config_path, secret_store=secrets)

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
            self.assertEqual(
                app.handle_request("GET", "/api/settings")["translation_model"], "deepseek-chat"
            )
            # api_key 经由 secret_store 读取，且未落盘到 config.json
            self.assertEqual(
                app.handle_request("GET", "/api/settings")["api_key"], "sk-test"
            )
            self.assertNotIn("sk-test", config_path.read_text(encoding="utf-8"))

    def test_post_tasks_adds_multiple_files_to_queue(self):
        app = create_app()

        response = app.handle_request("POST", "/api/tasks", {"paths": ["a.mp4", "b.wav"]})

        self.assertEqual([task["source_path"] for task in response], ["a.mp4", "b.wav"])
        self.assertEqual([task["status"] for task in app.handle_request("GET", "/api/tasks")], ["waiting", "waiting"])

    def test_post_tasks_start_returns_updated_queue(self):
        app = create_app()
        app.handle_request("POST", "/api/tasks", {"paths": ["a.mp4"]})

        response = app.handle_request("POST", "/api/tasks/start", {})

        self.assertEqual(response[0]["status"], "running")

    def test_post_tasks_start_returns_running_state_without_waiting_for_finish(self):
        runner = WaitingRunner()
        queue = TaskQueue(runner=runner)
        app = create_app(queue=queue)
        app.handle_request("POST", "/api/tasks", {"paths": ["a.mp4"]})

        response = app.handle_request("POST", "/api/tasks/start", {})

        self.assertTrue(runner.started.wait(timeout=1))
        self.assertEqual(response[0]["status"], "running")
        runner.release.set()
        queue.wait_until_idle(timeout=2)

    def test_post_task_preview_returns_aligned_subtitles(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            queue = TaskQueue(runner=PreviewRunner(Path(directory)))
            app = create_app(queue=queue)
            created = app.handle_request("POST", "/api/tasks", {"paths": ["a.mp4"]})
            app.handle_request("POST", "/api/tasks/start", {})
            queue.wait_until_idle(timeout=2)

            response = app.handle_request("POST", "/api/tasks/preview", {"task_id": created[0]["id"]})

            self.assertEqual(response[0]["start"], "00:00:01,200")
            self.assertEqual(response[0]["ja_text"], "こんにちは")
            self.assertEqual(response[0]["translated_text"], "你好")


if __name__ == "__main__":
    unittest.main()
