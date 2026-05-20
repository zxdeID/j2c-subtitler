import unittest
from threading import Event

from backend.app.tasks.runner import DependencyCheck, MediaTranscriptionRunner, TaskExecutionResult
from backend.app.tasks.queue import TaskQueue


class SuccessfulRunner:
    def run(self, source_path: str) -> TaskExecutionResult:
        return TaskExecutionResult(stage="已完成", progress=100)


class SrtRunner:
    def run(self, source_path: str) -> TaskExecutionResult:
        return TaskExecutionResult(
            stage="中文字幕已生成",
            progress=100,
            ja_srt_path="out.ja.srt",
            translated_srt_path="out.zh-Hans.srt",
        )


class WaitingRunner:
    def __init__(self):
        self.started = Event()
        self.release = Event()

    def run(self, source_path: str) -> TaskExecutionResult:
        self.started.set()
        self.release.wait(timeout=2)
        return TaskExecutionResult(stage="已完成", progress=100)


class BadTranslationRunner:
    def run(self, source_path: str) -> TaskExecutionResult:
        raise ValueError("模型没有返回 JSON")


class TaskQueueTests(unittest.TestCase):
    def test_queue_adds_multiple_files_as_waiting_tasks(self):
        queue = TaskQueue()

        tasks = queue.add_files(["a.mp4", "b.wav"])

        self.assertEqual([task.status for task in tasks], ["waiting", "waiting"])
        self.assertEqual([task.source_path for task in tasks], ["a.mp4", "b.wav"])

    def test_start_queue_marks_waiting_tasks_blocked_until_asr_is_connected(self):
        runner = MediaTranscriptionRunner(
            dependency_check=DependencyCheck(
                ffmpeg_path=None,
                has_faster_whisper=False,
                has_whisper=False,
            )
        )
        queue = TaskQueue(runner=runner)
        queue.add_files(["a.mp4"])

        tasks = queue.start_queue()

        self.assertEqual(tasks[0].status, "failed")
        self.assertEqual(tasks[0].stage, "执行失败")
        self.assertTrue("faster-whisper" in tasks[0].error or "ffmpeg" in tasks[0].error)

    def test_start_queue_uses_runner_to_complete_waiting_tasks(self):
        queue = TaskQueue(runner=SuccessfulRunner())
        queue.add_files(["a.mp4"])

        tasks = queue.start_queue()

        self.assertEqual(tasks[0].status, "completed")
        self.assertEqual(tasks[0].stage, "已完成")
        self.assertEqual(tasks[0].progress, 100)
        self.assertIsNone(tasks[0].ja_srt_path)
        self.assertIsNone(tasks[0].error)

    def test_start_queue_stores_runner_output_paths(self):
        queue = TaskQueue(runner=SrtRunner())
        queue.add_files(["a.mp4"])

        tasks = queue.start_queue()

        self.assertEqual(tasks[0].ja_srt_path, "out.ja.srt")
        self.assertEqual(tasks[0].translated_srt_path, "out.zh-Hans.srt")

    def test_start_queue_async_returns_running_task_before_work_finishes(self):
        runner = WaitingRunner()
        queue = TaskQueue(runner=runner)
        queue.add_files(["a.mp4"])

        tasks = queue.start_queue_async()

        self.assertTrue(runner.started.wait(timeout=1))
        self.assertEqual(tasks[0].status, "running")
        self.assertEqual(tasks[0].progress, 5)
        runner.release.set()
        queue.wait_until_idle(timeout=2)
        self.assertEqual(queue.list_tasks()[0].status, "completed")

    def test_background_queue_reports_unexpected_runner_errors(self):
        queue = TaskQueue(runner=BadTranslationRunner())
        queue.add_files(["a.mp4"])

        queue.start_queue_async()
        queue.wait_until_idle(timeout=2)

        task = queue.list_tasks()[0]
        self.assertEqual(task.status, "failed")
        self.assertIn("模型没有返回 JSON", task.error)


if __name__ == "__main__":
    unittest.main()
