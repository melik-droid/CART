"""Rivals: the codes themselves, and times that can be worked out by hand."""
import itertools
import math
import random

import pytest

from cart.baselines import erasure
from cart.baselines.methods import (
    FULL, ONE_PACKET, RIVALS, RS_EQUAL, RS_FULL, RS_SMALL, SMALL, TCP_FULL, TCP_SMALL, XOR_FULL,
    XOR_SMALL, rival,
)
from cart.baselines.plain import PlainFormat, digest_budget
from cart.core.packet import decode
from cart.core.packetizer import PacketConfig
from cart.fakes import FakeTokenizer
from cart.sim.experiment import CART, SATELLITE, Channel, Message, fake_recovery, run, run_one

FRAME = SATELLITE.frame_ms
FAKE = fake_recovery(1.0, 40.0)
REORDER = 10.0


def text(tokens):
    return Message(f"t{tokens}", " ".join("abcdefgh"[i % 8] * (1 + i // 8) for i in range(tokens)))


class Lose:
    """Loses the given time slots: `there` for data, `back` for ACK and NACK."""

    name, loss_rate, burst = "chosen", 0.0, 0.0

    def __init__(self, there=(), back=()):
        self.slots = [back, there]

    def loss(self, rng):
        slots = self.slots.pop()
        return type("Chosen", (), {"lost": staticmethod(lambda slot: slot in slots)})()


def one(method, message, there=(), back=()):
    return run_one(method, message, Lose(there, back), FakeTokenizer(), FAKE)


def arrival(slot):
    return (slot + 1) * FRAME + 300


def resent(asked_at, nth=0):
    """Arrival of the nth packet resent after a NACK sent at this time: both ends wait for a slot."""
    nack_slot = math.ceil(asked_at / FRAME)
    data_slot = math.ceil(arrival(nack_slot) / FRAME) + nth
    return arrival(data_slot)


# --- codes

@pytest.mark.parametrize("data, parity", [(1, 1), (2, 1), (5, 2), (6, 3), (4, 4)])
def test_reed_solomon_survives_every_loss_up_to_its_parity(data, parity):
    r = random.Random(data)
    packets = [r.randbytes(20 if i < data - 1 else 7) for i in range(data)]
    everything = dict(enumerate(packets + erasure.encode("rs", packets, parity)))
    for count in range(parity + 1):
        for lost in itertools.combinations(everything, count):
            left = {i: p for i, p in everything.items() if i not in lost}
            out = erasure.decode("rs", left, data, parity)
            assert {i: p[: len(packets[i])] for i, p in out.items()} == {
                i: packets[i] for i in lost if i < data
            }
    with pytest.raises(ValueError):
        erasure.decode("rs", {i: p for i, p in everything.items() if i > parity}, data, parity)


def test_xor_parity_is_the_xor_of_its_group():
    assert erasure.encode("xor", [b"\x01\x02", b"\xf0\x00", b"\x10"], 1) == [b"\xe1\x02"]
    assert erasure.groups("xor", 5, 2) == [([0, 2, 4], [5]), ([1, 3], [6])]


def test_xor_survives_one_loss_per_group_only():
    packets = [bytes([i] * 4) for i in range(5)]
    everything = dict(enumerate(packets + erasure.encode("xor", packets, 2)))
    left = {i: p for i, p in everything.items() if i not in (2, 3)}
    assert erasure.decode("xor", left, 5, 2) == {2: packets[2], 3: packets[3]}
    with pytest.raises(ValueError):
        erasure.decode("xor", {i: p for i, p in everything.items() if i not in (0, 2)}, 5, 2)


# --- format

def test_full_packets_fill_the_frame():
    assert (SMALL, FULL) == (24, 39)
    tokens = FakeTokenizer().tokenize_message(text(100).text)
    packets = PlainFormat(FULL).packetize(1, tokens)
    assert [len(p) for p in packets] == [85, 85, 7 + 22 * 2]
    [whole] = PlainFormat(None).packetize(1, tokens)
    assert len(whole) == 7 + 200


def test_parity_budget():
    # 20 blocks of digests = 80 bytes: 1 full packet (85 B) or 1.45 small ones (55 B)
    tokens = [(i, False) for i in range(160)]
    assert digest_budget(tokens, 5, 85) == 1
    assert digest_budget(tokens, 7, 55) == 1
    assert digest_budget(tokens * 2, 14, 55) == 3
    exact = [(i, i < 10) for i in range(170)]
    for method_tokens in (tokens, exact):
        sent = len(RS_EQUAL.endpoint(FakeTokenizer(), _timing()).sender.config.packetize(0, method_tokens))
        assert sent == len(PacketConfig().packetize(0, method_tokens))


def _timing():
    from cart.core.events import Timing
    return Timing()


def test_plain_packets_do_not_mix_with_cart():
    tokens = [(i, False) for i in range(50)]
    plain, cart = PlainFormat(FULL), PacketConfig()
    with pytest.raises(ValueError):
        plain.reassembly(decode(cart.packetize(0, tokens)[0]))
    with pytest.raises(ValueError):
        cart.reassembly(decode(plain.packetize(0, tokens)[0]))


# --- times by hand: 100 tokens = 3 full or 5 small packets

@pytest.mark.parametrize("method, frames, needed", [
    (TCP_FULL, 3, 3), (TCP_SMALL, 5, 5), (ONE_PACKET, 3, 3),
    (RS_FULL, 4, 3), (XOR_FULL, 4, 3), (RS_SMALL, 6, 5), (XOR_SMALL, 6, 5),
])
def test_no_loss(method, frames, needed):
    r = one(method, text(100))
    assert (r.data_frames, r.control_frames, r.waited) == (frames, 1, False)
    assert r.time_ms == pytest.approx(arrival(needed - 1))


def test_tcp_waits_one_round_trip_for_a_lost_frame():
    # packet 0 lost: the gap shows when packet 1 arrives, and is certain 10 ms later
    r = one(TCP_FULL, text(100), there=[0])
    assert r.time_ms == pytest.approx(resent(arrival(1) + REORDER))
    # last packet lost: certain 10 ms after it should have come
    r = one(TCP_FULL, text(100), there=[2])
    assert r.time_ms == pytest.approx(resent(arrival(2) + REORDER))
    assert (r.resent_packets, r.requests, r.recover_calls) == (1, 1, 0)


def test_fec_hides_one_loss_but_not_two():
    for lost in range(3):
        r = one(RS_FULL, text(100), there=[lost])
        assert r.time_ms == pytest.approx(arrival(3)) and not r.waited  # when the parity is there
    assert one(RS_FULL, text(100), there=[3]).time_ms == pytest.approx(arrival(2))
    r = one(RS_FULL, text(100), there=[0, 1])
    assert r.requests == r.resent_packets == 1  # one more is enough
    assert r.time_ms == pytest.approx(resent(arrival(2) + REORDER))


def test_two_parity_packets():
    rs, xor = (rival(c, PlainFormat(FULL, lambda *_: 2, c)) for c in ("rs", "xor"))
    for lost in itertools.combinations(range(5), 2):
        assert not one(rs, text(100), there=lost).waited
        # xor groups: packets 0, 2 and parity 3; packet 1 and parity 4
        same_group = set(lost) <= {0, 2, 3} or set(lost) <= {1, 4}
        assert one(xor, text(100), there=lost).waited == same_group


def test_one_big_packet_is_sent_again_as_a_whole():
    r = one(ONE_PACKET, text(100), there=[1])
    assert (r.data_frames, r.probes, r.requests) == (6, 1, 0)
    # nothing arrived, so only the sender notices: round trip, four frames and 10 ms after sending
    timeout = 3 * FRAME + 600 + 4 * FRAME + REORDER
    assert r.time_ms == pytest.approx(arrival(math.ceil(timeout / FRAME) + 2))


@pytest.mark.parametrize("method, at_most_lost, frames", [(TCP_FULL, 0, 3), (RS_FULL, 1, 4), (ONE_PACKET, 0, 3)])
def test_share_without_waiting_matches_the_binomial_formula(method, at_most_lost, frames):
    p, n = 0.1, 4000
    expected = sum(math.comb(frames, k) * p**k * (1 - p) ** (frames - k) for k in range(at_most_lost + 1))
    rows = run([method], [text(100)], [Channel("iid", p)], FakeTokenizer(), FAKE, seeds=range(n))
    share = sum(not r.waited for r in rows) / n
    assert abs(share - expected) < 4 * math.sqrt(expected * (1 - expected) / n)


# --- everything

@pytest.mark.parametrize("method", RIVALS, ids=lambda m: m.name)
def test_every_message_arrives_unchanged(method):
    """run_one itself raises if a message comes twice or changed."""
    messages = [text(n) for n in (1, 23, 24, 25, 39, 40, 200, 700)]
    channels = [Channel("iid", 0.1), Channel("burst", 0.2, 4)]
    rows = list(run([method], messages, channels, FakeTokenizer(), FAKE, seeds=range(15)))
    assert sum(not r.delivered for r in rows) <= (10 if method is ONE_PACKET else 1)
    assert not any(r.recover_calls for r in rows)


def test_equal_rival_uses_as_many_frames_as_cart():
    for n in (100, 300, 700):
        assert one(RS_EQUAL, text(n)).data_frames == one(CART, text(n)).data_frames
