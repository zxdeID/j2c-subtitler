import unittest

from backend.app.main import create_app


class AppTests(unittest.TestCase):
    def test_health_endpoint_returns_ok(self):
        app = create_app()
        response = app.handle_request("GET", "/api/health")

        self.assertEqual(response, {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
