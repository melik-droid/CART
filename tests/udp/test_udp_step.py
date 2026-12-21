import json
import socket
import threading
import time

import pytest

pytest.importorskip("tokenizers")

from cart.core.events import Timing  # noqa: E402
from cart.recovery.tokenizer import ModernBertTokenizer  # noqa: E402
from cart.sim.loss import NoLoss  # noqa: E402
from cart.udp.agent import make_endpoint, play  # noqa: E402
from cart.udp.host import UdpHost  # noqa: E402
from cart.udp.proxy import Proxy  # noqa: E402

RTT = 40.0


def udp():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    return s


def play_with_presenter(timeout_ms, pause_s, count=4):
    """Both agents in step mode, one 'next' per message; returns the messages and what was sent."""
    tok = ModernBertTokenizer()
    a_sock, b_sock, pa, pb, ca, cb = udp(), udp(), udp(), udp(), udp(), udp()
    proxy = Proxy(pa, pb, a_sock.getsockname(), b_sock.getsockname(), NoLoss(), NoLoss(), RTT, 1.0, log=lambda s: None)
    timing = Timing(rtt_ms=RTT, frame_ms=1.0, recover_ms=0.0)
    a = UdpHost(make_endpoint("cart-fec", tok, timing, model=False), a_sock, pa.getsockname())
    b = UdpHost(make_endpoint("cart-fec", tok, timing, model=False), b_sock, pb.getsockname())
    messages = [f"message number {i} about the weather station" for i in range(count)]
    sent = []
    stop = threading.Event()

    def run_proxy():
        while not stop.is_set():
            proxy.step(5)

    def agent(host, name, control):
        play(host, name, messages, lambda text: (sent.append(text), host.send(text)), timeout_ms, 200.0,
             control=control, step=True)

    threads = [threading.Thread(target=run_proxy, daemon=True),
               threading.Thread(target=agent, args=(a, "A", ca), daemon=True),
               threading.Thread(target=agent, args=(b, "B", cb), daemon=True)]
    for t in threads:
        t.start()
    out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    time.sleep(pause_s)
    assert sent == []  # nothing goes before the presenter asks
    for i in range(count):
        # as the browser view does: "next" goes only to the side whose turn it is
        out.sendto(json.dumps({"cmd": "next"}).encode(), (ca if i % 2 == 0 else cb).getsockname())
        deadline = time.time() + 3
        while len(sent) < i + 1 and time.time() < deadline:
            time.sleep(0.02)
        time.sleep(pause_s)
        assert len(sent) == i + 1, sent
    for t in threads[1:]:
        t.join(timeout=10)
    stop.set()
    assert not any(t.is_alive() for t in threads[1:])
    return messages, sent


def test_step_mode_sends_one_message_per_next():
    messages, sent = play_with_presenter(timeout_ms=20_000, pause_s=0.4)
    assert sent == messages


def test_step_mode_survives_a_presenter_who_talks_longer_than_the_timeout():
    # Neither the side that sends next nor the side that waits for it may give up.
    messages, sent = play_with_presenter(timeout_ms=300, pause_s=1.0, count=3)
    assert sent == messages


def test_step_mode_waits_for_the_presenter_beyond_the_timeout():
    tok = ModernBertTokenizer()
    a_sock, pa, pb, b_sock, ca = udp(), udp(), udp(), udp(), udp()
    timing = Timing(rtt_ms=RTT, frame_ms=1.0, recover_ms=0.0)
    a = UdpHost(make_endpoint("cart-fec", tok, timing, model=False), a_sock, pa.getsockname())
    done = []

    def run():
        try:
            play(a, "A", ["only message here for the test"], lambda t: a.send(t), 300.0, 50.0, control=ca, step=True)
        except SystemExit as e:
            done.append(e)

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(timeout=1.0)  # three times the timeout, nobody pressed "next"
    assert t.is_alive() and not done
