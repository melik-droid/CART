import socket
import time
import unicodedata

import pytest

pytest.importorskip("tokenizers")

from cart.core.endpoint import Endpoint  # noqa: E402
from cart.core.events import Deliver, Timing  # noqa: E402
from cart.core.receiver import request_only  # noqa: E402
from cart.fakes import FakeRecoverer  # noqa: E402
from cart.recovery.tokenizer import ModernBertTokenizer  # noqa: E402
from cart.sim.loss import IndependentLoss, NoLoss  # noqa: E402
from cart.udp.host import UdpHost  # noqa: E402
from cart.udp.proxy import Proxy  # noqa: E402

RTT, FRAME = 60.0, 1.0
TOK = ModernBertTokenizer()
TEXT = (
    "the quick brown fox jumps over the lazy dog while the agents keep talking about the weather "
    "and the state of the pipeline, the farm and the buoy in the bay, and nothing here is exact"
)


class Drop:
    def __init__(self, slots):
        self.slots = set(slots)

    def lost(self, slot):
        return slot in self.slots


def udp():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    return s


def setup(loss_ab, loss_ba, policy=request_only, recoverer=None):
    a_sock, b_sock, pa, pb = udp(), udp(), udp(), udp()
    proxy = Proxy(pa, pb, a_sock.getsockname(), b_sock.getsockname(), loss_ab, loss_ba, RTT, FRAME, log=lambda s: None)
    timing = Timing(rtt_ms=RTT, frame_ms=FRAME, recover_ms=0.0 if recoverer is None else 200.0)
    a = UdpHost(Endpoint(TOK, timing=timing, policy=policy), a_sock, pa.getsockname())
    b = UdpHost(Endpoint(TOK, timing=timing, policy=policy), b_sock, pb.getsockname(), recoverer)
    return a, b, proxy


def pump(hosts, proxy, done, timeout_ms=10_000):
    end = time.monotonic() + timeout_ms / 1000
    while not done() and time.monotonic() < end:
        proxy.step(1)
        for h in hosts:
            h.step(1)
    return done()


def delivered(host):
    return [e for _, e in host.events if isinstance(e, Deliver)]


def test_lossless_link_delivers():
    a, b, proxy = setup(NoLoss(), NoLoss())
    a.send(TEXT)
    a.send("short one")
    assert pump([a, b], proxy, lambda: len(delivered(b)) == 2)
    assert {d.text for d in delivered(b)} == {unicodedata.normalize("NFC", TEXT), "short one"}


def test_lossy_link_delivers():
    a, b, proxy = setup(IndependentLoss(0.2, 3), IndependentLoss(0.2, 4))
    for i in range(3):
        a.send(f"{TEXT} {i}")
    assert pump([a, b], proxy, lambda: len(delivered(b)) == 3)
    assert any(d.stats.requests > 0 for d in delivered(b))


def test_recover_blocks_loop_but_keeps_packets():
    ids = [t for t, _ in TOK.tokenize_message(TEXT)]
    fake = FakeRecoverer(1.0, elapsed_ms=0.0)
    fake.register(ids)

    class Slow:
        def recover(self, *args):
            time.sleep(0.05)
            return fake.recover(*args)

    from cart.core.receiver import recover_first

    a, b, proxy = setup(Drop({0}), NoLoss(), policy=recover_first, recoverer=Slow())
    no = a.send(TEXT)
    assert pump([a, b], proxy, lambda: len(delivered(b)) == 1)
    assert b.recovered.get(no) and b.endpoint.malformed == 0
    assert delivered(b)[0].stats.requests == 0


def test_recover_with_equations_calls_solve():
    from cart.core.events import Recover
    from cart.interface import Result

    calls = []

    class Stub:
        def solve(self, equations, history):
            calls.append((equations, list(history)))
            return {0: Result([5, 6], 10.0, 1.0)}

        def recover(self, *args):
            raise AssertionError("recover must not be called when equations are given")

    a, b, proxy = setup(NoLoss(), NoLoss(), recoverer=Stub())
    b._do([Recover(7, [None, None], {0: [0, 1]}, {}, ["h"], equations="eq")])
    assert calls == [("eq", ["h"])] and b.recovered[7] == {0, 1}


def test_cart_fec_without_model_delivers_over_lossy_link():
    from cart.udp.agent import make_endpoint

    a_sock, b_sock, pa, pb = udp(), udp(), udp(), udp()
    proxy = Proxy(pa, pb, a_sock.getsockname(), b_sock.getsockname(), IndependentLoss(0.2, 5),
                  IndependentLoss(0.2, 6), RTT, FRAME, log=lambda s: None)
    timing = Timing(rtt_ms=RTT, frame_ms=FRAME, recover_ms=0.0)
    a = UdpHost(make_endpoint("cart-fec", TOK, timing, model=False), a_sock, pa.getsockname())
    b = UdpHost(make_endpoint("cart-fec", TOK, timing, model=False), b_sock, pb.getsockname())
    for i in range(3):
        a.send(f"{TEXT} {i}")
    assert pump([a, b], proxy, lambda: len(delivered(b)) == 3)
