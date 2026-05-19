from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4


@dataclass
class TaskRecord:
    id: str
    source_path: str
    status: str = "waiting"
    progress: int = 0
    stage: str = "等待中"
    error: str | None = None


class TaskQueue:
    def __init__(self):
        self._tasks: list[TaskRecord] = []

    def add_files(self, paths: list[str]) -> list[TaskRecord]:
        created = [
            TaskRecord(id=str(uuid4()), source_path=str(Path(path)))
            for path in paths
        ]
        self._tasks.extend(created)
        return created

    def list_tasks(self) -> list[TaskRecord]:
        return list(self._tasks)

    def start_queue(self) -> list[TaskRecord]:
        for task in self._tasks:
            if task.status == "waiting":
                task.status = "failed"
                task.stage = "识别模块未接入"
                task.error = "当前版本尚未接入 faster-whisper/ffmpeg 执行模块"
        return self.list_tasks()
