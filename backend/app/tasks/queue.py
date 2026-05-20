from dataclasses import dataclass
from pathlib import Path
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

    def add_files(self, paths: list[str]) -> list[TaskRecord]:
        created = [
            TaskRecord(id=str(uuid4()), source_path=str(Path(path)))
            for path in paths
        ]
        self._tasks.extend(created)
        return created

    def list_tasks(self) -> list[TaskRecord]:
        return list(self._tasks)

    def get_task(self, task_id: str) -> TaskRecord | None:
        return next((task for task in self._tasks if task.id == task_id), None)

    def start_queue(self) -> list[TaskRecord]:
        for task in self._tasks:
            if task.status == "waiting":
                task.status = "running"
                task.stage = "处理中"
                task.progress = 5
                task.error = None
                try:
                    result = self._runner.run(task.source_path)
                    task.status = "completed"
                    task.stage = result.stage
                    task.progress = result.progress
                    task.ja_srt_path = result.ja_srt_path
                    task.translated_srt_path = result.translated_srt_path
                except RuntimeError as exc:
                    task.status = "failed"
                    task.stage = "执行失败"
                    task.error = str(exc)
        return self.list_tasks()
