import unittest

from backend.app.tasks.queue import TaskQueue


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
        self.assertEqual(tasks[0].stage, "识别模块未接入")
        self.assertEqual(tasks[0].error, "当前版本尚未接入 faster-whisper/ffmpeg 执行模块")


if __name__ == "__main__":
    unittest.main()
