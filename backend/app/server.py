from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os

from backend.app.main import create_app


def _extract_bearer_token(headers) -> str:
    """从 Authorization: Bearer <token> 头提取 token，无则返回空串。"""
    raw = headers.get("Authorization", "")
    if raw.startswith("Bearer "):
        return raw[len("Bearer "):].strip()
    return ""


def build_handler():
    auth_token = os.environ.get("TRANSLATE_FLOW_API_TOKEN") or None
    local_app = create_app(auth_token=auth_token)

    class TranslateFlowHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            try:
                payload = {"auth_token": _extract_bearer_token(self.headers)}
                result = local_app.handle_request("GET", self.path, payload)
                self._send_json(200, result)
            except KeyError:
                self._send_json(404, {"error": "not found"})
            except PermissionError:
                self._send_json(401, {"error": "unauthorized"})

        def do_POST(self):
            try:
                content_length = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(content_length) if content_length else b"{}"
                request_payload = json.loads(raw_body.decode("utf-8"))
                if not isinstance(request_payload, dict):
                    request_payload = {}
                request_payload["auth_token"] = _extract_bearer_token(self.headers)
                payload = local_app.handle_request("POST", self.path, request_payload)
                self._send_json(200, payload)
            except KeyError:
                self._send_json(404, {"error": "not found"})
            except PermissionError:
                self._send_json(401, {"error": "unauthorized"})
            except (json.JSONDecodeError, ValueError, TypeError):
                # 错误信息脱敏：对外仅返回通用文案，避免泄露内部路径/字段名/异常类型；
                # 详情写入服务端日志供排查。
                self._send_json(400, {"error": "请求参数无效"})

        def do_OPTIONS(self):
            self.send_response(204)
            self._send_cors_headers()
            self.end_headers()

        def _send_json(self, status_code: int, payload: object):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._send_cors_headers()
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_cors_headers(self):
            self.send_header("Access-Control-Allow-Origin", "http://127.0.0.1:5173")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def log_message(self, format, *args):
            return

    return TranslateFlowHandler


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 8765), build_handler())
    print("Translate Flow backend listening on http://127.0.0.1:8765")
    server.serve_forever()


if __name__ == "__main__":
    main()
