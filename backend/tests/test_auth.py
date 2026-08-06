import unittest

from backend.app.main import create_app


class AuthTests(unittest.TestCase):
    """后端 API 一次性 token 鉴权：除健康检查外，所有端点需校验 Authorization 头。"""

    def test_health_endpoint_is_public_without_token(self):
        app = create_app(auth_token="secret-token")

        # /api/health 用于前端探活，放行无需 token
        self.assertEqual(app.handle_request("GET", "/api/health"), {"status": "ok"})

    def test_protected_get_rejects_missing_token(self):
        app = create_app(auth_token="secret-token")

        with self.assertRaises(PermissionError):
            app.handle_request("GET", "/api/settings")

    def test_protected_get_rejects_wrong_token(self):
        app = create_app(auth_token="secret-token")

        with self.assertRaises(PermissionError):
            app.handle_request("GET", "/api/settings", {"auth_token": "wrong"})

    def test_protected_get_accepts_correct_token(self):
        app = create_app(auth_token="secret-token")

        response = app.handle_request("GET", "/api/settings", {"auth_token": "secret-token"})
        self.assertEqual(response["translation_provider"], "openai-compatible")

    def test_protected_post_rejects_missing_token(self):
        app = create_app(auth_token="secret-token")

        with self.assertRaises(PermissionError):
            app.handle_request("POST", "/api/tasks", {"paths": ["a.mp4"]})

    def test_protected_post_accepts_correct_token(self):
        app = create_app(auth_token="secret-token")

        response = app.handle_request(
            "POST",
            "/api/tasks",
            {"auth_token": "secret-token", "paths": ["a.mp4"]},
        )
        self.assertEqual([task["source_path"] for task in response], ["a.mp4"])

    def test_no_auth_token_means_auth_disabled_for_backward_compat(self):
        # 未配置 token（如旧版本/测试）时鉴权关闭，保持现有行为
        app = create_app()
        self.assertEqual(app.handle_request("GET", "/api/settings")["translation_provider"], "openai-compatible")


if __name__ == "__main__":
    unittest.main()