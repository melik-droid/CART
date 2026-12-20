import socket
import time

import pytest

pytest.importorskip("tokenizers")

from cart.core.events import Deliver, Failed, ReceiveStats  # noqa: E402
from cart.udp.agent import linger, peer_messages_done  # noqa: E402


class Events:
    def __init__(self, events):
        self.events = [(0.0, e) for e in events]


def test_failed_receive_counts_as_a_finished_peer_turn():
    host = Events([Deliver(0, [1], ReceiveStats()), Failed(1, False, ReceiveStats())])
    assert peer_messages_done(host) == 2


def test_linger_waits_for_a_quiet_window():
    from cart.core.endpoint import Endpoint
    from cart.recovery.tokenizer import ModernBertTokenizer
    from cart.udp.host import UdpHost

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    other = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    host = UdpHost(Endpoint(ModernBertTokenizer()), s, other.getsockname())
    start = time.monotonic()
    other.sendto(b"x", s.getsockname())  # a late probe, as the peer would send
    linger(host, quiet_ms=200, cap_ms=5000)
    took = (time.monotonic() - start) * 1000
    assert 200 <= took < 1500 and host.endpoint.malformed == 1
