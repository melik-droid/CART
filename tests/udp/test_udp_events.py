import json
import socket

import pytest

pytest.importorskip("tokenizers")

from cart.core.events import Send, Timing  # noqa: E402
from cart.core.packet import ControlPacket, PacketType, decode, encode_control  # noqa: E402
from cart.recovery.tokenizer import ModernBertTokenizer  # noqa: E402
from cart.udp.agent import make_endpoint  # noqa: E402
from cart.udp.events import Reporter  # noqa: E402
from cart.udp.proxy import SelectedLoss  # noqa: E402

TEXT = " ".join(["the agents keep talking about the weather and the pipeline and the buoy"] * 6)


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def test_reporter_without_listener():
    Reporter("A", ("127.0.0.1", free_port())).emit("sent", msg=0)
    Reporter("A", None).emit("sent", msg=0)


def test_reporter_sends_json():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    s.settimeout(2)
    Reporter("B", s.getsockname()).emit("deliver", msg=3, text="<b>&")
    event = json.loads(s.recv(65536))
    assert event["src"] == "B" and event["type"] == "deliver" and event["msg"] == 3 and "t" in event


def test_selected_drop_only_first_sight():
    tok = ModernBertTokenizer()
    ep = make_endpoint("cart-fec", tok, Timing(), model=False)
    _, actions = ep.send(TEXT, 0.0)
    packets = [a.data for a in actions if isinstance(a, Send)]
    assert len(packets) >= 4
    sel = SelectedLoss({1, 2})
    first = [sel.decide("A→B", p) for p in packets]
    numbers = [decode(p).header.packet_no for p in packets]
    assert [n for n, d in zip(numbers, first) if d] == [1, 2]
    assert not any(sel.decide("A→B", p) for p in packets)  # retransmissions pass
    assert sel.decide("B→A", packets[1])  # the other direction is separate
    ack = encode_control(ControlPacket(0, PacketType.ACK))
    assert not sel.decide("A→B", ack) and not sel.decide("A→B", b"\x00")


def _udp():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    return s


def test_selected_mode_ignores_the_random_loss_model():
    from cart.udp.proxy import Proxy

    class AllLost:
        def lost(self, slot):
            return True

    tok = ModernBertTokenizer()
    _, actions = make_endpoint("cart-fec", tok, Timing(), model=False).send(TEXT, 0.0)
    packets = [a.data for a in actions if isinstance(a, Send)]
    a, b, pa, pb = _udp(), _udp(), _udp(), _udp()
    everything_lost = AllLost()
    proxy = Proxy(pa, pb, a.getsockname(), b.getsockname(), everything_lost, everything_lost, 600.0, 26.0,
                  log=lambda s: None, selected=SelectedLoss({1, 2}), mode="selected")
    first = [proxy.delivery(proxy.ab, "A→B", p) is None for p in packets]
    assert [decode(p).header.packet_no for p, d in zip(packets, first) if d] == [1, 2]
    assert all(proxy.delivery(proxy.ab, "A→B", p) is not None for p in packets)  # resent: all pass
    ack = encode_control(ControlPacket(0, PacketType.ACK))
    assert proxy.delivery(proxy.ba, "B→A", ack) is not None
