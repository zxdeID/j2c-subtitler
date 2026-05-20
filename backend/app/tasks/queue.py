from dataclasses import dataclass
from pathlib import Path
from threading import Lock, Thread
from uuid import uuid4

from backend.app.tasks.runner import MediaTranscriptionRunner, TaskRunner


@dataclass
class TaskRecord:
    id: str
    source_path: str
    status: str = "waiting"
    progress: int = 0
    stage: str = "等待中"
    ja_srt_path: str | None = None
    translated_srt_path: str | None = None
    error: str | None = None


class TaskQueue:
    def __init__(self, runner: TaskRunner | None = None):
        self._tasks: list[TaskRecord] = []
        self._runner = runner or MediaTranscriptionRunner()
        self._lock = Lock()
        self._worker: Thread | None = None

    def add_files(self, paths: list[str]) -> list[TaskRecord]:
        created = [
            TaskRecord(id=str(uuid4()), source_path=str(Path(path)))
            for path in paths
        ]
        with self._lock:
            self._tasks.extend(created)
        return created

    def list_tasks(self) -> list[TaskRecord]:
        with self._lock:
            return list(self._tasks)

    def get_task(self, task_id: str) -> TaskRecord | None:
        with self._lock:
            return next((task for task in self._tasks if task.id == task_id), None)

    def start_queue(self) -> list[TaskRecord]:
        self._run_waiting_tasks()
        return self.list_tasks()

    def start_queue_async(self) -> list[TaskRecord]:
        with self._lock:
            if self._worker and self._worker.is_alive():
                return list(self._tasks)
            waiting_tasks = [task for task in self._tasks if task.status == "waiting"]
            for task in waiting_tasks:
                task.status = "running"
                task.stage = "等待后台处理"
                task.progress = 5
                task.error = None
            if not waiting_tasks:
                return list(self._tasks)
            self._worker = Thread(target=self._run_running_tasks, daemon=True)
            self._worker.start()
            return list(self._tasks)

    def wait_until_idle(self, timeout: float | None = None) -> None:
        worker = self._worker
        if worker:
            worker.join(timeout=timeout)

    def _run_waiting_tasks(self) -> None:
        while True:
            with self._lock:
                task = next((item for item in self._tasks if item.status == "waiting"), None)
                if task is None:
                    return
                task.status = "running"
                task.stage = "正在执行"
                task.progress = 5
                task.error = None
            self._run_task(task)

    def _run_running_tasks(self) -> None:
        while True:
            with self._lock:
                task = next((item for item in self._tasks if item.status == "running"), None)
                if task is None:
                    return
                task.stage = "正在转录，首次运行可能需要下载 Whisper 模型"
            self._run_task(task)

    def _run_task(self, task: TaskRecord) -> None:
        try:
            result = self._runner.run(task.source_path)
            with self._lock:
                task.status = "completed"
                task.stage = result.stage
                task.progress = result.progress
                task.ja_srt_path = result.ja_srt_path
                task.translated_srt_path = result.translated_srt_path
        except RuntimeError as exc:
            with self._lock:
                task.status = "failed"
                task.stage = "执行失败"
                task.error = str(exc)
