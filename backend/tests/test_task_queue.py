import unittest

from backend.app.tasks.queue import TaskQueue


class TaskQueueTests(unittest.TestCase):
    def test_queue_adds_multiple_files_as_waiting_tasks(self):
        queue = TaskQueue()

        tasks = queue.add_files(["a.mp4", "b.wav"])

        self.assertEqual([task.status for task in tasks], ["waiting", "waiting"])
        self.assertEqual([task.source_path for task in tasks], ["a.mp4", "b.wav"])


if __name__ == "__main__":
    unittest.main()
