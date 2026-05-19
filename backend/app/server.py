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

        def _send_json(self, status_code: int, payload: object):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            return

    return TranslateFlowHandler


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 8765), build_handler())
    print("Translate Flow backend listening on http://127.0.0.1:8765")
    server.serve_forever()


if __name__ == "__main__":
    main()
