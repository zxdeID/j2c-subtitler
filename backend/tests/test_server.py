import json
import os
import unittest
from threading import Thread
from urllib import request, error
from http.server import ThreadingHTTPServer

from backend.app.server import build_handler


class ServerTests(unittest.TestCase):
    def test_build_handler_returns_handler_class(self):
        handler = build_handler()

        self.assertTrue(hasattr(handler, "do_GET"))
        self.assertTrue(hasattr(handler, "do_POST"))
        self.assertTrue(hasattr(handler, "do_OPTIONS"))


class ServerAuthTests(unittest.TestCase):
    """HTTP 层鉴权：Authorization Bearer 头被注入到 payload.auth_token。"""

    @classmethod
    def setUpClass(cls):
        cls.token = "test-token-123"
        os.environ["TRANSLATE_FLOW_API_TOKEN"] = cls.token
        try:
            handler = build_handler()
        finally:
            del os.environ["TRANSLATE_FLOW_API_TOKEN"]
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.port = cls.server.server_address[1]
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def _url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def test_health_is_public(self):
        with request.urlopen(self._url("/api/health")) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(json.loads(resp.read()), {"status": "ok"})

    def test_protected_get_without_token_returns_401(self):
        req = request.Request(self._url("/api/settings"), method="GET")
        with self.assertRaises(error.HTTPError) as ctx:
            request.urlopen(req)
        self.assertEqual(ctx.exception.code, 401)

    def test_protected_get_with_correct_token_succeeds(self):
        req = request.Request(
            self._url("/api/settings"),
            method="GET",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        with request.urlopen(req) as resp:
            self.assertEqual(resp.status, 200)
            body = json.loads(resp.read())
            self.assertEqual(body["translation_provider"], "openai-compatible")

    def test_protected_get_with_wrong_token_returns_401(self):
        req = request.Request(
            self._url("/api/settings"),
            method="GET",
            headers={"Authorization": "Bearer wrong"},
        )
        with self.assertRaises(error.HTTPError) as ctx:
            request.urlopen(req)
        self.assertEqual(ctx.exception.code, 401)

    def test_protected_post_with_correct_token_succeeds(self):
        body = json.dumps({"paths": ["a.mp4"]}).encode("utf-8")
        req = request.Request(
            self._url("/api/tasks"),
            data=body,
            method="POST",
            headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
        )
        with request.urlopen(req) as resp:
            self.assertEqual(resp.status, 200)
            tasks = json.loads(resp.read())
            self.assertEqual([t["source_path"] for t in tasks], ["a.mp4"])

    def test_protected_post_without_token_returns_401(self):
        body = json.dumps({"paths": ["a.mp4"]}).encode("utf-8")
        req = request.Request(
            self._url("/api/tasks"),
            data=body,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with self.assertRaises(error.HTTPError) as ctx:
            request.urlopen(req)
        self.assertEqual(ctx.exception.code, 401)


class ServerErrorSanitizationTests(unittest.TestCase):
    """错误信息脱敏：400 响应不回显内部异常细节（路径、实现），仅返回通用文案。"""

    @classmethod
    def setUpClass(cls):
        handler = build_handler()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.port = cls.server.server_address[1]
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def _url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def test_malformed_json_returns_generic_message_without_raw_detail(self):
        req = request.Request(
            self._url("/api/settings"),
            data=b"not-json",
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with self.assertRaises(error.HTTPError) as ctx:
            request.urlopen(req)
        self.assertEqual(ctx.exception.code, 400)
        body = json.loads(ctx.exception.read())
        # 通用文案，不含原始异常消息/类型名
        self.assertNotIn("Expecting", body["error"])
        self.assertNotIn("JSONDecodeError", body["error"])

    def test_validation_error_returns_generic_message_without_internal_path(self):
        # 未知字段会触发 TypeError，其消息含字段名 'unexpected keyword argument'
        body = json.dumps({"unknown_field": "x"}).encode("utf-8")
        req = request.Request(
            self._url("/api/settings"),
            data=body,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with self.assertRaises(error.HTTPError) as ctx:
            request.urlopen(req)
        self.assertEqual(ctx.exception.code, 400)
        resp_body = json.loads(ctx.exception.read())
        # 不回显内部字段名或异常类型
        self.assertNotIn("unknown_field", resp_body["error"])
        self.assertNotIn("TypeError", resp_body["error"])
        self.assertNotIn("unexpected keyword argument", resp_body["error"])


if __name__ == "__main__":
    unittest.main()