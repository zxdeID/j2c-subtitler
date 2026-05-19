from dataclasses import asdict
from pathlib import Path
from typing import Callable

from backend.app.config.settings import AppSettings, load_settings, save_settings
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
        return [asdict(task) for task in task_queue.start_queue()]

    return app
