import unittest

from backend.app.tasks.runner import TaskExecutionResult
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


class TaskQueueTests(unittest.TestCase):
    def test_queue_adds_multiple_files_as_waiting_tasks(self):
        queue = TaskQueue()

        tasks = queue.add_files(["a.mp4", "b.wav"])

        self.assertEqual([task.status for task in tasks], ["waiting", "waiting"])
        self.assertEqual([task.source_path for task in tasks], ["a.mp4", "b.wav"])

    def test_start_queue_marks_waiting_tasks_blocked_until_asr_is_connected(self):
        queue = TaskQueue()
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


if __name__ == "__main__":
    unittest.main()
