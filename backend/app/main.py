from dataclasses import asdict
from pathlib import Path
from typing import Callable

from backend.app.config.settings import AppSettings, load_settings, save_settings
from backend.app.subtitles.srt import parse_srt
from backend.app.tasks.queue import TaskQueue


class LocalApiApp:
    def __init__(self):
        self._routes: dict[tuple[str, str], Callable[[object | None], object]] = {}

    def route(self, method: str, path: str):
        def register(handler: Callable[[], object]):
            self._routes[(method.upper(), path)] = handler
            return handler

        return register

    def handle_request(self, method: str, path: str, payload: object | None = None) -> object:
        handler = self._routes.get((method.upper(), path))
        if handler is None:
            raise KeyError(f"No route registered for {method.upper()} {path}")
        return handler(payload)


def create_app(
    config_path: Path | None = None,
    queue: TaskQueue | None = None,
) -> LocalApiApp:
    app = LocalApiApp()
    settings_path = config_path or Path("data/config.json")
    task_queue = queue or TaskQueue()

    @app.route("GET", "/api/health")
    def health(_payload=None):
        return {"status": "ok"}

    @app.route("GET", "/api/settings")
    def get_settings(_payload=None):
        return asdict(load_settings(settings_path))

    @app.route("POST", "/api/settings/default")
    def save_default_settings(_payload=None):
        settings = AppSettings()
        save_settings(settings_path, settings)
        return asdict(settings)

    @app.route("POST", "/api/settings")
    def post_settings(payload=None):
        if not isinstance(payload, dict):
            raise ValueError("settings payload must be an object")
        settings = AppSettings(**payload)
        save_settings(settings_path, settings)
        return asdict(settings)

    @app.route("GET", "/api/tasks")
    def list_tasks(_payload=None):
        return [asdict(task) for task in task_queue.list_tasks()]

    @app.route("POST", "/api/tasks")
    def post_tasks(payload=None):
        if not isinstance(payload, dict) or not isinstance(payload.get("paths"), list):
            raise ValueError("task payload must include a paths array")
        tasks = task_queue.add_files([str(path) for path in payload["paths"]])
        return [asdict(task) for task in tasks]

    @app.route("POST", "/api/tasks/start")
    def start_tasks(_payload=None):
        return [asdict(task) for task in task_queue.start_queue_async()]

    @app.route("POST", "/api/tasks/preview")
    def preview_task(payload=None):
        if not isinstance(payload, dict) or not isinstance(payload.get("task_id"), str):
            raise ValueError("preview payload must include task_id")
        task = task_queue.get_task(payload["task_id"])
        if task is None:
            raise ValueError("task not found")
        if not task.ja_srt_path or not task.translated_srt_path:
            raise ValueError("task subtitles are not ready")
        ja_segments = parse_srt(Path(task.ja_srt_path).read_text(encoding="utf-8"))
        translated_segments = parse_srt(Path(task.translated_srt_path).read_text(encoding="utf-8"))
        return [
            {
                "index": ja.index,
                "start": ja.start,
                "end": ja.end,
                "ja_text": ja.text,
                "translated_text": translated.text,
            }
            for ja, translated in zip(ja_segments, translated_segments)
        ]

    return app
