import json
import socket
import threading
import time
import urllib.request

from cart.udp.web import Hub, WebServer


def free_port(kind=socket.SOCK_DGRAM):
    s = socket.socket(socket.AF_INET, kind)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def test_hub_since_and_wait():
    hub = Hub()
    hub.add({"a": 1})
    hub.add({"a": 2})
    assert len(hub.since(0)) == 2 and hub.wait(2, 0.05) == []
    threading.Timer(0.05, hub.add, args=({"a": 3},)).start()
    assert hub.wait(2, 2.0) == [{"a": 3}]


def server(controls=None):
    http, events = free_port(socket.SOCK_STREAM), free_port()
    ws = WebServer(http, events, controls or {})
    ws.start()
    return ws, http, events


def test_late_subscriber_gets_history():
    ws, http, events = server()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        for i in range(3):
            s.sendto(json.dumps({"type": "sent", "msg": i}).encode(), ("127.0.0.1", events))
        deadline = time.time() + 2
        while len(ws.hub.since(0)) < 3 and time.time() < deadline:
            time.sleep(0.02)
        resp = urllib.request.urlopen(f"http://127.0.0.1:{http}/events", timeout=3)
        got = []
        while len(got) < 3:
            line = resp.readline().decode()
            if line.startswith("data:"):
                got.append(json.loads(line[5:]))
        assert [e["msg"] for e in got] == [0, 1, 2]
        resp.close()
    finally:
        ws.stop()


def test_control_is_forwarded():
    socks = {}
    for name in ("A", "B", "proxy"):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))
        s.settimeout(2)
        socks[name] = s
    ws, http, _ = server({k: v.getsockname() for k, v in socks.items()})
    try:
        def post(body):
            req = urllib.request.Request(f"http://127.0.0.1:{http}/control", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            urllib.request.urlopen(req, timeout=3).read()

        post({"cmd": "next"})  # nothing delivered yet: A starts
        assert json.loads(socks["A"].recv(1024))["cmd"] == "next"
        post({"cmd": "loss", "mode": "random"})
        assert json.loads(socks["proxy"].recv(1024)) == {"cmd": "loss", "mode": "random"}
        socks["A"].settimeout(0.2)
        try:
            socks["A"].recv(1024)
            raise AssertionError("loss command reached an agent")
        except socket.timeout:
            pass
    finally:
        ws.stop()


def test_pages_served_in_turkish():
    ws, http, _ = server()
    try:
        for path, needed in (("", "demo.js"), ("details", "demo.js"), ("demo.js", "EventSource")):
            page = urllib.request.urlopen(f"http://127.0.0.1:{http}/{path}", timeout=3).read().decode()
            assert needed in page and "innerHTML" not in page
            assert "yedek" in page
            if path != "demo.js":
                assert '<html lang="tr">' in page
    finally:
        ws.stop()


def test_next_goes_only_to_the_side_whose_turn_it_is():
    socks = {}
    for name in ("A", "B", "proxy"):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))
        s.settimeout(0.3)
        socks[name] = s
    ws, http, events = server({k: v.getsockname() for k, v in socks.items()})
    try:
        def post(body):
            req = urllib.request.Request(f"http://127.0.0.1:{http}/control", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            urllib.request.urlopen(req, timeout=3).read()

        def got(name):
            try:
                socks[name].recv(1024)
                return True
            except socket.timeout:
                return False

        post({"cmd": "next"})
        assert got("A") and not got("B")
        out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        out.sendto(json.dumps({"src": "B", "type": "deliver", "msg": 0}).encode(), ("127.0.0.1", events))
        deadline = time.time() + 2
        while not ws.hub.since(0) and time.time() < deadline:
            time.sleep(0.02)
        post({"cmd": "next"})  # B has A's message: B answers
        assert got("B") and not got("A")
    finally:
        ws.stop()


def test_failed_message_passes_the_turn():
    ws, http, events = server({})
    try:
        out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        out.sendto(json.dumps({"src": "B", "type": "failed", "msg": 0, "sending": False}).encode(), ("127.0.0.1", events))
        deadline = time.time() + 2
        while ws.turn != "B" and time.time() < deadline:
            time.sleep(0.02)
        assert ws.turn == "B"  # B gave up on A's message and answers next
        out.sendto(json.dumps({"src": "B", "type": "failed", "msg": 1, "sending": True}).encode(), ("127.0.0.1", events))
        deadline = time.time() + 2
        while ws.turn != "A" and time.time() < deadline:
            time.sleep(0.02)
        assert ws.turn == "A"  # B gave up sending: A's turn
    finally:
        ws.stop()
