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


def test_recover_view_shows_gaps_and_model_guess():
    from cart.core.events import Recover
    from cart.interface import Result
    from cart.recovery.lm import Prediction
    from cart.udp.agent import recover_view

    tok = ModernBertTokenizer()
    ids = [t for t, _ in tok.tokenize_message("analyzing market reports today")]
    wrong = tok.tokenize_message(" newspaper")[0][0]

    class LM:
        def predict(self, tokens, positions, history):
            return Prediction([{wrong: -0.1, ids[p]: -0.5} for p in positions], 5.0)

    class Rec:
        lm = LM()

    tokens = [None if i == 1 else t for i, t in enumerate(ids)]
    action = Recover(0, tokens, {0: [1]}, {}, [], equations="eq")
    view = recover_view(tok, Rec(), action, {0: Result([ids[1]], 12.0, 1.0)}, ids)
    assert view["segments"][1] is None and "".join(view["final"]) == tok.decode(ids)
    assert view["guess"] == {"1": " newspaper"} and view["ms"] == 12.0


def test_recover_view_uses_delivered_text_and_shows_at_most_three_word_fixes():
    from cart.core.events import Recover
    from cart.interface import Result
    from cart.recovery.lm import Prediction
    from cart.udp.agent import recover_view

    tok = ModernBertTokenizer()
    ids = [t for t, _ in tok.tokenize_message("we will gather data on the current real estate market, quickly")]
    missing = [1, 2, 3, 5, 6, 7]
    wrong = tok.tokenize_message(" banana")[0][0]

    class LM:
        def predict(self, tokens, positions, history):
            return Prediction([{wrong: -0.1, ids[p]: -0.5} for p in positions], 5.0)

    class Rec:
        lm = LM()

    tokens = [None if i in missing else t for i, t in enumerate(ids)]
    # solve returns the packet as sent: more tokens than missing positions, in its own order
    junk = Result([7, 7, 7, 7, 7, 7, 7, 7, 7], 12.0, 1.0)
    view = recover_view(tok, Rec(), Recover(0, tokens, {0: missing}, {}, [], equations="eq"), {0: junk}, ids)
    assert "".join(view["final"]) == tok.decode(ids)
    assert len(view["guess"]) == 3 and set(view["guess"].values()) == {" banana"}
    assert view["more_fixes"] == len(missing) - 3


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


def test_broken_view_does_not_stop_the_agent():
    from cart.core.events import Recover
    from cart.interface import Result
    from cart.udp.agent import safe_recover_view

    class Broken:
        class lm:
            @staticmethod
            def predict(*args):
                raise RuntimeError("boom")

    view = safe_recover_view(ModernBertTokenizer(), Broken(), Recover(0, [None], {0: [0]}, {}, [], equations="eq"),
                             {0: Result([5], 1.0, 1.0)}, [5])
    assert view is None
