"""Browser view of the UDP demo.

    python -m cart.udp.web [--http 8080 --events 9100 --a 9101 --b 9103 --proxy 9102]

Agents and the proxy send JSON events to --events (UDP). The page at http://127.0.0.1:8080/
receives them as server-sent events, from the first one, so a page opened late shows the
whole conversation. Its buttons post commands, which go on as UDP datagrams: "next" to the
agent whose turn it is, "loss" to the proxy. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
FILES = {  # path -> file, type. The first page is for everybody, /details explains every number
    "/": (HERE / "web_page.html", "text/html"),
    "/details": (HERE / "web_details.html", "text/html"),
    "/demo.js": (HERE / "web_demo.js", "text/javascript"),
}
ADDR = "127.0.0.1"


class Hub:
    """All events so far, and a way to wait for new ones. Thread-safe."""

    def __init__(self) -> None:
        self._events: list[dict] = []
        self._cond = threading.Condition()

    def add(self, event: dict) -> None:
        with self._cond:
            self._events.append(event)
            self._cond.notify_all()

    def since(self, index: int) -> list[dict]:
        with self._cond:
            return self._events[index:]

    def wait(self, index: int, timeout: float) -> list[dict]:
        with self._cond:
            if len(self._events) <= index:
                self._cond.wait(timeout)
            return self._events[index:]


class WebServer:
    def __init__(self, http_port: int, event_port: int, controls: dict[str, tuple[str, int]]) -> None:
        self.hub = Hub()
        self.controls = controls
        # Whose turn it is: A starts; whoever last received a message answers it. "next" goes
        # only there, so a busy agent can never read a "next" meant for the other side late.
        self.turn = "A"
        self._stop = threading.Event()
        self._udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._udp.bind((ADDR, event_port))
        self._udp.settimeout(0.2)
        self._out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._http = ThreadingHTTPServer((ADDR, http_port), self._handler())
        self._http.daemon_threads = True
        self._threads: list[threading.Thread] = []

    def start(self) -> None:
        for target in (self._receive, self._http.serve_forever):
            t = threading.Thread(target=target, daemon=True)
            t.start()
            self._threads.append(t)

    def stop(self) -> None:
        self._stop.set()
        self._http.shutdown()
        self._http.server_close()
        self._udp.close()

    def command(self, cmd: dict) -> None:
        targets = [self.turn] if cmd.get("cmd") == "next" else ["proxy"] if cmd.get("cmd") == "loss" else []
        for name in targets:
            if name in self.controls:
                self._out.sendto(json.dumps(cmd).encode(), self.controls[name])

    def _receive(self) -> None:
        while not self._stop.is_set():
            try:
                data, _ = self._udp.recvfrom(65536)
            except (socket.timeout, OSError):
                continue
            try:
                event = json.loads(data)
            except ValueError:
                continue
            if isinstance(event, dict) and event.get("src") in ("A", "B"):
                other = "B" if event["src"] == "A" else "A"
                if event.get("type") == "deliver":
                    self.turn = event["src"]  # it has the message and answers
                elif event.get("type") == "failed":
                    # Gave up receiving: it answers anyway. Gave up sending: the other side goes on.
                    self.turn = other if event.get("sending") else event["src"]
            self.hub.add(event)

    def _handler(self):
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args) -> None:  # keep the terminal quiet
                pass

            def do_GET(self) -> None:
                if self.path in FILES:
                    file, kind = FILES[self.path]
                    body = file.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", f"{kind}; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                elif self.path == "/events":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Cache-Control", "no-cache")
                    self.end_headers()
                    index = 0
                    try:
                        while not server._stop.is_set():
                            new = server.hub.wait(index, 1.0)
                            for event in new:
                                self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
                            if not new:
                                self.wfile.write(b": keep-alive\n\n")
                            self.wfile.flush()
                            index += len(new)
                    except (BrokenPipeError, ConnectionResetError):
                        return
                else:
                    self.send_error(404)

            def do_POST(self) -> None:
                if self.path != "/control":
                    self.send_error(404)
                    return
                length = int(self.headers.get("Content-Length", 0))
                try:
                    server.command(json.loads(self.rfile.read(length)))
                except ValueError:
                    self.send_error(400)
                    return
                self.send_response(204)
                self.end_headers()

        return Handler


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="python -m cart.udp.web")
    p.add_argument("--http", type=int, default=8080)
    p.add_argument("--events", type=int, default=9100)
    p.add_argument("--a", type=int, default=9101, help="agent A's control port")
    p.add_argument("--b", type=int, default=9103, help="agent B's control port")
    p.add_argument("--proxy", type=int, default=9102, help="the proxy's control port")
    a = p.parse_args(argv)
    ws = WebServer(a.http, a.events, {"A": (ADDR, a.a), "B": (ADDR, a.b), "proxy": (ADDR, a.proxy)})
    ws.start()
    print(f"demo page: http://{ADDR}:{a.http}/", flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        ws.stop()


if __name__ == "__main__":
    main()
