"""Sender and receiver over the simulator: every way a packet can go wrong."""
import random

import pytest

from cart.core.endpoint import Endpoint
from cart.core.events import Acked, Deliver, Failed, Recover, Send, Timing
from cart.core.packet import ControlPacket, DataPacket, PacketType, decode, encode_control
from cart.core.packetizer import PacketConfig
from cart.core.receiver import Gap, Step, recover_first, request_only
from cart.fakes import FakeRecoverer, FakeTokenizer
from cart.interface import Result, packet_digest
from cart.sim.clock import Simulator
from cart.sim.link import LinkConfig
from cart.sim.loss import GilbertElliott, NoLoss
from cart.sim.session import SimHost, connect

LINK = LinkConfig(frame_bytes=85, rtt_ms=600, rate_bps=26_000)
TIMING = Timing()
FRAME = TIMING.frame_ms
LM_MS = 30.0

LONG = " ".join(f"word{chr(97 + i % 26)}{chr(97 + i // 26)}" for i in range(96))  # 12 blocks, 4 packets
WITH_EXACT = LONG + " order 12345"  # packet 0 is exact; text packets 1..5 (13 blocks)
SHORT = "hello there my friend"  # a single packet


class Wire:
    """Wraps a link's delivery: drop, delay or duplicate chosen packets, and log all of them."""

    def __init__(self, sim, deliver, rule):
        self.sim, self.deliver, self.rule = sim, deliver, rule
        self.log = []

    def __call__(self, data):
        packet = decode(data)
        self.log.append((self.sim.now, packet))
        for delay in self.rule(len(self.log) - 1, packet):
            self.sim.after(delay, self.deliver, data)


def passes(index, packet):
    return [0]


def drop(*indices):
    """Drop the packets with these places in the sending order of one direction."""
    return lambda i, p: [] if i in indices else [0]


class Net:
    def __init__(self, rate=1.0, policy=recover_first, forward=passes, back=passes, timing=TIMING,
                 recoverer=None):
        self.sim = Simulator()
        tokenizer = FakeTokenizer()
        self.recoverer = recoverer or FakeRecoverer(rate, LM_MS)
        self.a, self.b = (
            SimHost(self.sim, Endpoint(tokenizer, timing=timing, policy=policy), self.recoverer)
            for _ in range(2)
        )
        connect(self.sim, self.a, self.b, LINK, NoLoss(), NoLoss())
        self.forward = self.a.link.deliver = Wire(self.sim, self.b.receive, forward)
        self.back = self.b.link.deliver = Wire(self.sim, self.a.receive, back)

    def say(self, message):
        tokens = self.a.endpoint.tokenizer.tokenize_message(message)
        if isinstance(self.recoverer, FakeRecoverer):
            self.recoverer.register([t for t, _ in tokens])
        self.a.send(message)
        self.sim.run(until=self.sim.now + 1e6)
        assert self.a.endpoint.next_timeout() is None and self.b.endpoint.next_timeout() is None
        return self

    def delivered(self):
        return [(t, e) for t, e in self.b.events if isinstance(e, Deliver)]

    def only(self, message):
        """The message came exactly once, unchanged, and the sender knows. Returns (time, stats)."""
        [(time, event)] = self.delivered()
        assert event.text == message
        [(_, acked)] = self.a.events
        assert isinstance(acked, Acked)
        return time, event.stats, acked.stats

    def nacks(self):
        return [p.packet_nos for _, p in self.back.log if p.type == PacketType.NACK]


def arrival(nth):
    """When the nth frame (from 0) of the first transmission arrives."""
    return (nth + 1) * FRAME + 300


# --- nothing goes wrong ---

@pytest.mark.parametrize("message", [SHORT, LONG, WITH_EXACT, "12345"])
def test_no_loss_needs_no_request_and_one_ack(message):
    net = Net().say(message)
    _, got, sent = net.only(message)
    assert (got.requests, got.recover_calls, sent.resent_packets, sent.probes) == (0, 0, 0, 0)
    assert [p.type for _, p in net.back.log] == [PacketType.ACK]


def test_delivered_when_the_last_needed_packet_arrives():
    time, _, _ = Net().say(LONG).only(LONG)
    assert time == pytest.approx(arrival(3))


# --- lost data packets ---

@pytest.mark.parametrize("lost", range(4))
def test_one_lost_packet_is_recovered_without_waiting_a_round_trip(lost):
    net = Net(forward=drop(lost)).say(LONG)
    time, got, _ = net.only(LONG)
    assert net.nacks() == []
    assert (got.recover_calls, got.blocks_recovered) == (1, 3)
    # a lost last packet leaves no gap: only its expected time tells
    assert time == pytest.approx(arrival(3) + LM_MS + (TIMING.reorder_ms if lost >= 2 else 0), abs=FRAME)


@pytest.mark.parametrize("lost", range(4))
def test_failed_recovery_falls_back_to_a_request(lost):
    net = Net(rate=0.0, forward=drop(lost)).say(LONG)
    time, got, sent = net.only(LONG)
    assert net.nacks() == [(lost,)]
    assert (got.recover_calls, got.blocks_recovered, sent.resent_packets) == (1, 0, 1)
    assert arrival(3) + LM_MS + 600 < time < arrival(3) + LM_MS + 600 + 5 * FRAME + 10


def test_request_only_asks_as_soon_as_the_gap_shows():
    net = Net(policy=request_only, forward=drop(0)).say(LONG)
    time, got, _ = net.only(LONG)
    assert got.recover_calls == 0
    assert net.nacks() == [(0,)]
    assert time < arrival(1) + TIMING.reorder_ms + 600 + 4 * FRAME


def test_partly_recovered_packet_is_still_requested():
    class TwoOfThree(FakeRecoverer):
        def recover(self, *args):
            out = super().recover(*args)
            out[max(out)] = Result(None, 5.0, 0.0)
            return out

    net = Net(forward=drop(1), recoverer=TwoOfThree(1.0, LM_MS)).say(LONG)
    _, got, _ = net.only(LONG)
    assert got.blocks_recovered == 2 and net.nacks() == [(1,)]


def test_lost_digest_means_request_without_trying():
    # packets 0 and 2 carry each other's digests; all that is lost is requested at once
    net = Net(forward=drop(0, 2)).say(LONG)
    _, got, _ = net.only(LONG)
    assert got.recover_calls == 0 and net.nacks() == [(0, 2)]


def test_exact_packet_is_never_predicted():
    net = Net(forward=drop(0)).say(WITH_EXACT)
    _, got, _ = net.only(WITH_EXACT)  # the copy at the end is enough
    assert (got.requests, got.recover_calls) == (0, 0)

    last = len(Net().say(WITH_EXACT).forward.log) - 1
    net = Net(forward=drop(0, last)).say(WITH_EXACT)
    _, got, _ = net.only(WITH_EXACT)
    assert got.recover_calls == 0 and net.nacks() == [(0,)]


def test_lost_retransmission_is_requested_again():
    net = Net(rate=0.0, forward=drop(1, 4)).say(LONG)  # 4 is the retransmission
    _, got, sent = net.only(LONG)
    assert net.nacks() == [(1,), (1,)]
    assert (got.requests, sent.resent_packets) == (2, 2)
    assert got.recover_calls == 1  # nothing new arrived, so trying again would be pointless


def test_recovery_is_tried_again_when_something_new_arrived():
    # 0 and 2 lost (no digests); then the retransmission of 2 is lost, but 0 brought its digests
    net = Net(forward=drop(0, 2, 5)).say(LONG)
    _, got, _ = net.only(LONG)
    assert net.nacks() == [(0, 2)]
    assert (got.recover_calls, got.blocks_recovered) == (1, 3)


# --- whole message, NACK or ACK lost ---

@pytest.mark.parametrize("message", [SHORT, LONG, WITH_EXACT, "12345"])
def test_whole_message_lost(message):
    count = len(Net().say(message).forward.log)
    net = Net(forward=drop(*range(count))).say(message)
    _, _, sent = net.only(message)
    assert sent.probes == 1


def test_lost_nack_is_noticed_from_the_probe():
    net = Net(rate=0.0, forward=drop(1), back=drop(0)).say(LONG)
    time, got, sent = net.only(LONG)
    assert net.nacks() == [(1,), (1,)] and sent.probes == 1
    own_timer = arrival(3) + LM_MS + 2 * (600 + 4 * FRAME)
    assert time < own_timer


def test_lost_ack_is_repeated_but_the_message_is_not_delivered_twice():
    net = Net(back=drop(0)).say(LONG)
    _, _, sent = net.only(LONG)
    assert sent.probes == 1
    assert [p.type for _, p in net.back.log] == [PacketType.ACK] * 2


def test_dead_link_gives_up_on_both_sides():
    net = Net(forward=lambda i, p: []).say(LONG)
    [(_, failed)] = net.a.events
    assert isinstance(failed, Failed) and failed.sending
    assert failed.stats.probes == TIMING.max_probes

    net = Net(rate=0.0, forward=drop(1), back=lambda i, p: []).say(LONG)
    assert isinstance(net.a.events[0][1], Failed)


def test_receiver_gives_up_when_a_packet_never_comes():
    net = Net(rate=0.0, forward=lambda i, p: [] if p.header.packet_no == 1 else [0]).say(LONG)
    assert [type(e) for _, e in net.b.events] == [Failed]
    assert net.b.events[0][1].stats.requests == TIMING.max_requests
    assert [type(e) for _, e in net.a.events] == [Failed]


# --- duplicates, order, damage ---

def test_duplicates_change_nothing():
    net = Net(forward=lambda i, p: [0, 5, 700]).say(WITH_EXACT)
    _, got, sent = net.only(WITH_EXACT)
    assert (got.requests, got.recover_calls, sent.resent_packets) == (0, 0, 0)


def test_out_of_order_within_the_waiting_time_causes_no_action():
    timing = Timing(reorder_ms=2 * FRAME)
    for late in range(4):
        net = Net(forward=lambda i, p: [1.5 * FRAME] if i == late else [0], timing=timing).say(LONG)
        _, got, _ = net.only(LONG)
        assert (got.requests, got.recover_calls) == (0, 0)


def test_packet_later_than_the_waiting_time_is_harmless():
    for late in range(4):
        net = Net(rate=0.0, forward=lambda i, p: [400] if i == late else [0]).say(LONG)
        net.only(LONG)


def test_late_packet_during_recovery_wins():
    net = Net(forward=lambda i, p: [LM_MS + 2 * FRAME] if i == 2 else [0],
              recoverer=FakeRecoverer(1.0, 500.0)).say(LONG)
    time, got, _ = net.only(LONG)
    assert got.recover_calls == 1 and got.blocks_recovered == 0
    assert time < arrival(3) + 500


def test_damaged_packets_are_dropped():
    net = Net()
    net.b.receive(b"\x00")
    net.b.receive(b"\xff" * 40)
    assert net.b.endpoint.malformed == 2
    net.say(LONG).only(LONG)


def test_nack_for_packets_still_on_the_way_is_ignored():
    net = Net()
    net.a.endpoint.send(LONG, 0.0)
    nack = encode_control(ControlPacket(0, PacketType.NACK, (0, 1, 200)))
    assert net.a.endpoint.on_packet(nack, 100.0) == []
    resent = net.a.endpoint.on_packet(nack, 1000.0)
    assert [decode(s.data).header.packet_no for s in resent] == [0, 1]


# --- wrong recovery ---

def test_wrong_recovery_is_caught_by_the_message_hash():
    """Wrong tokens that match the digest: force the collision by making the digest match."""
    net = Net(forward=drop(1))
    original = net.b.endpoint.receiver

    class Liar(FakeRecoverer):
        def recover(self, tokens, missing, history, digests):
            parts = original._in[0].parts
            out = {}
            for block, at in missing.items():
                wrong = [7] * len(at)
                parts.digests[block] = packet_digest(block, wrong)
                out[block] = Result(wrong, LM_MS, 1.0)
            return out

    net.b.recoverer = Liar(1.0)
    net.say(LONG)
    _, got, _ = net.only(LONG)
    assert got.hash_failures == 1 and got.recover_calls == 1
    assert net.nacks() == [(1,)]


def test_tokens_that_do_not_match_the_digest_are_refused():
    class Wrong(FakeRecoverer):
        def recover(self, tokens, missing, history, digests):
            return {b: Result([7] * len(at), LM_MS, 1.0) for b, at in missing.items()}

    net = Net(forward=drop(1), recoverer=Wrong(1.0)).say(LONG)
    _, got, _ = net.only(LONG)
    assert (got.blocks_recovered, got.hash_failures) == (0, 0)


def test_message_whose_hash_never_fits_is_not_delivered():
    net = Net()

    def spoil(data):
        raw = bytearray(data)
        packet = decode(data)
        if packet.message_hash:
            raw[9] ^= 1
        net.b.receive(bytes(raw))

    net.a.link.deliver = spoil
    net.say(LONG)
    assert [type(e) for _, e in net.b.events] == [Failed]


# --- history, conversation, policies ---

def test_recovery_sees_both_sides_of_the_conversation():
    seen = []

    class Spy(FakeRecoverer):
        def recover(self, tokens, missing, history, digests):
            seen.append(list(history))
            return super().recover(tokens, missing, history, digests)

    net = Net(recoverer=Spy(1.0, LM_MS))
    net.say("first from a")
    net.b.send("answer from b")
    net.sim.run(until=net.sim.now + 1e6)
    net.forward.rule = lambda i, p: [] if i == 2 else [0]
    net.say(LONG)
    assert seen == [["first from a", "answer from b"]]


def test_policies():
    gap = dict(lost=[1], pending=[], requested=False, recoverable=True, tried=False)
    assert recover_first(Gap(**gap)) == Step.RECOVER
    assert recover_first(Gap(**gap | {"pending": [2]})) == Step.WAIT
    assert recover_first(Gap(**gap | {"lost": [], "pending": [2]})) == Step.WAIT
    for reason in ({"tried": True}, {"recoverable": False}, {"requested": True, "pending": [2]}):
        assert recover_first(Gap(**gap | reason)) == Step.REQUEST
    assert request_only(Gap(**gap | {"pending": [2]})) == Step.REQUEST
    assert request_only(Gap(**gap | {"lost": []})) == Step.WAIT


def test_long_nack_is_split_into_frames():
    words = " ".join(chr(97 + i % 26) * (1 + i // 26) for i in range(2030))  # 85 text packets
    net = Net(forward=drop(*range(85))).say(words)  # only the probe, packet 0, arrives at first
    net.only(words)
    assert net.nacks() == [tuple(range(1, 83)), (83, 84)]


def test_resent_packets_queue_behind_the_first_transmission():
    words = " ".join(chr(97 + i % 26) * (1 + i // 26) for i in range(2030))
    net = Net(policy=request_only, forward=drop(*range(1, 80))).say(words)
    net.only(words)
    assert sorted(n for nack in net.nacks() for n in nack) == list(range(1, 80))  # each once


def test_message_numbers_wrap_around():
    endpoint = Endpoint(FakeTokenizer(), first_message_no=0xFFFF)
    assert [endpoint.send("hi", 0.0)[0] for _ in range(3)] == [0xFFFF, 0, 1]


# --- everything at once ---

@pytest.mark.parametrize("policy", [recover_first, request_only])
@pytest.mark.parametrize("rate, burst", [(0.1, 3), (0.3, 2)])
@pytest.mark.parametrize("seed", range(4))
def test_random_loss_delay_and_duplicates_both_ways(policy, rate, burst, seed):
    """Whatever the link does, each message arrives once and unchanged, or fails openly."""
    rng = random.Random(seed)
    losses = [GilbertElliott(rate, burst, seed=seed * 10 + i) for i in range(2)]

    def chaos(loss):
        def rule(i, packet):
            if loss.lost(i):
                return []
            late = rng.uniform(0, 300) if rng.random() < 0.1 else 0
            return [late] * (2 if rng.random() < 0.1 else 1)
        return rule

    net = Net(rate=0.6, policy=policy, forward=chaos(losses[0]), back=chaos(losses[1]))
    words = [chr(97 + i) * 3 for i in range(26)] + ["77", "A-12", "2026"]
    sent = {}
    for k in range(60):
        text = " ".join(rng.choice(words) for _ in range(rng.randint(1, 150)))
        net.recoverer.register([t for t, _ in net.a.endpoint.tokenizer.tokenize_message(text)])
        sent[net.a.send(text)] = text
        net.sim.run(until=net.sim.now + rng.choice([0, 200, 3000]))
    net.sim.run(until=net.sim.now + 1e7)
    got = [(e.message_no, e.text) for _, e in net.delivered()]
    failed = {e.message_no for _, e in net.a.events + net.b.events if isinstance(e, Failed)}
    assert len(got) == len(dict(got))
    assert all(sent[no] == text for no, text in got)
    assert dict(got).keys() | failed == sent.keys()
    assert len(sent.keys() - dict(got).keys()) <= 1  # the sender may also miss every ACK
    assert net.a.endpoint.next_timeout() is None and net.b.endpoint.next_timeout() is None
