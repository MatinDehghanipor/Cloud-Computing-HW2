"""HTTP API for the lab queue.

Bodies are JSON for /join and plain text for responses:
  GET  /health                  200  ok
  POST /join   {"name": "..."}  200  ticket number, or 400 if the name is rejected
  POST /next                    200  name, or 404 empty

Listen on PORT (default 8000). The queue file is DATA_DIR/queue.txt
(DATA_DIR defaults to /data). main() must bind 0.0.0.0 so the published
port is reachable. serve() must use the host it is given.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from app.queue import join, take


def serve(host: str, port: int, data_dir: str) -> None:
    """Listen until the process is stopped. Use join and take from app.queue."""

    # Define the queue file location.
    data_path = Path(data_dir)
    data_path.mkdir(parents=True, exist_ok=True)
    queue_file = data_path / "queue.txt"

    class QueueHandler(BaseHTTPRequestHandler):

        def send_response_text(self, status_code: int, message: str) -> None:
            """Send a plain-text HTTP response."""
            body = message.encode("utf-8")

            self.send_response(status_code)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            """Handle GET requests."""

            if self.path == "/health":
                self.send_response_text(200, "ok")
            else:
                self.send_response_text(404, "Not Found")

        def do_POST(self) -> None:
            """Handle POST requests."""

            if self.path == "/join":
                try:
                    content_length = int(self.headers.get("Content-Length", 0))
                    body = self.rfile.read(content_length)

                    # Decode and parse JSON.
                    data = json.loads(body.decode("utf-8"))

                    # Validate JSON structure.
                    if (
                        not isinstance(data, dict)
                        or not isinstance(data.get("name"), str)
                    ):
                        raise ValueError("Invalid request body")

                    name = data["name"]

                    # Add the person to the queue.
                    ticket = join(queue_file, name)

                    self.send_response_text(200, str(ticket))

                except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
                    self.send_response_text(400, "Invalid name")

            elif self.path == "/next":
                try:
                    name = take(queue_file)
                    self.send_response_text(200, name)

                except LookupError:
                    self.send_response_text(404, "empty")

            else:
                self.send_response_text(404, "Not Found")

    # Start the HTTP server.
    server = HTTPServer((host, port), QueueHandler)

    print(f"Queue API listening on http://{host}:{port}")
    print(f"Queue file: {queue_file}")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        server.server_close()


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    data_dir = os.environ.get("DATA_DIR", "/data")

    serve("0.0.0.0", port, data_dir)


if __name__ == "__main__":
    main()