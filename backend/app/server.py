from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json

from backend.app.main import create_app


def build_handler():
    local_app = create_app()

    class TranslateFlowHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            try:
                payload = local_app.handle_request("GET", self.path)
                self._send_json(200, payload)
            except KeyError:
                self._send_json(404, {"error": "not found"})

        def do_POST(self):
            try:
                content_length = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(content_length) if content_length else b"{}"
                request_payload = json.loads(raw_body.decode("utf-8"))
                payload = local_app.handle_request("POST", self.path, request_payload)
                self._send_json(200, payload)
            except KeyError:
                self._send_json(404, {"error": "not found"})
            except (json.JSONDecodeError, ValueError, TypeError) as exc:
                self._send_json(400, {"error": str(exc)})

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
