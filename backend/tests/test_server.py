import unittest

from backend.app.server import build_handler


class ServerTests(unittest.TestCase):
    def test_build_handler_returns_handler_class(self):
        handler = build_handler()

        self.assertTrue(hasattr(handler, "do_GET"))
        self.assertTrue(hasattr(handler, "do_POST"))
        self.assertTrue(hasattr(handler, "do_OPTIONS"))


if __name__ == "__main__":
    unittest.main()
