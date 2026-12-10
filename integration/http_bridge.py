from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from typing import Any

from integration.reference_bridge import ReferenceBridge, response_for


def handle_command_bytes(bridge: ReferenceBridge, body: bytes) -> tuple[int, bytes]:
    try:
        command: Any = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        payload = {
            "ok": False,
            "error": {"type": type(exc).__name__, "message": str(exc)},
        }
        return 400, json.dumps(payload, sort_keys=True).encode("utf-8")

    response = response_for(bridge, command)
    status = 200 if response["ok"] else 400
    return status, json.dumps(response, sort_keys=True).encode("utf-8")


def make_handler(bridge: ReferenceBridge):
    class GhostHandler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            if self.path != "/command":
                self.send_error(404)
                return

            length_text = self.headers.get("Content-Length")
            if length_text is None:
                self.send_error(411)
                return

            try:
                length = int(length_text)
            except ValueError:
                self.send_error(400)
                return

            status, payload = handle_command_bytes(bridge, self.rfile.read(length))
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: Any) -> None:
            return

    return GhostHandler


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    bridge = ReferenceBridge()
    server = ThreadingHTTPServer((host, port), make_handler(bridge))
    print(f"GHOST_HTTP_BRIDGE=http://{host}:{port}/command", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    serve()
