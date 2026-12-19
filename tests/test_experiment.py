import csv
import math
from dataclasses import fields, replace

import pytest

from cart.core.endpoint import Endpoint
from cart.core.receiver import request_only
from cart.fakes import FakeRecoverer, FakeTokenizer
from cart.interface import DIGEST_BYTES, MESSAGE_HASH_BYTES
from cart.sim.experiment import (
    CART, SATELLITE, Channel, Message, Method, Record, Recovery,
    fake_recovery, read_csv, run, run_one, summary, write_csv,
)

NO_LM = Method("no-lm", lambda tok, timing: Endpoint(tok, timing=timing, policy=request_only))
TEXT = " ".join("abcdefgh"[i % 8] * (1 + i // 8) for i in range(48))  # 6 blocks, 2 packets, no exact
MESSAGES = [Message(f"m{i}", TEXT + " x" * i, source="test") for i in range(30)]
FAKE = fake_recovery(1.0, 40.0)
FRAME = SATELLITE.frame_ms


def one(channel, method=CART, recovery=FAKE, message=MESSAGES[0], **kw):
    return run_one(method, message, channel, FakeTokenizer(), recovery, **kw)



def test_no_loss_matches_hand_calculation():
    r = one(Channel("none"))
    assert r.delivered and not r.waited
    assert r.time_ms == pytest.approx(2 * FRAME + 300)
    assert (r.data_frames, r.control_frames, r.control_bytes) == (2, 1, 3)
    assert r.data_bytes == 2 * (9 + MESSAGE_HASH_BYTES + 3 * DIGEST_BYTES) + 48 * 2
    assert (r.tokens, r.exact_tokens, r.source, r.history) == (48, 0, "test", 0)


def test_everything_lost_is_recorded_as_undelivered():
    r = one(Channel("dead", trace=(1,)))
    assert not r.delivered and r.waited and math.isnan(r.time_ms)
    assert r.loss_rate == 1 and r.probes == 6 and r.control_frames == 0
    assert r.data_frames == 2 + 6


class _Lose:
    """Channel that loses the given slots: there for data, back for ACK and NACK."""

    name, loss_rate, burst = "chosen", 0.0, 0.0

    def __init__(self, there=(), back=()):
        self.slots = [back, there]

    def loss(self, rng):
        slots = self.slots.pop()
        return type("Chosen", (), {"lost": staticmethod(lambda slot: slot in slots)})()


def test_waited():
    short = Message("s", "only one packet")
    assert not one(_Lose(there=[1])).waited  # recovered
    assert one(_Lose(there=[0, 1])).waited  # whole message lost
    assert one(_Lose(there=[0]), message=short).waited  # only a probe, no NACK
    assert one(_Lose(there=[1]), method=NO_LM).waited
    r = one(_Lose(back=range(40)))  # ACK lost: the sender probes, but the message is there
    assert r.probes == 1 and not r.waited


def test_counts_agree_with_the_link():
    for r in run([CART, NO_LM], MESSAGES, [Channel("iid", 0.2)], FakeTokenizer(), FAKE, seeds=range(3)):
        first = math.ceil(math.ceil(r.tokens / 8) / 3)
        assert r.data_frames == first + r.resent_packets + r.probes
        assert r.blocks_recovered <= r.blocks_tried
        assert (r.recover_calls > 0) == (r.recover_ms > 0)
        if r.method == "no-lm":
            assert r.recover_calls == 0


def test_same_seed_same_rows_and_other_seed_other_rows():
    def rows(seed):
        return list(run([CART], MESSAGES, [Channel("iid", 0.2)], FakeTokenizer(), FAKE, seeds=[seed]))

    assert rows(1) == rows(1)
    assert [r.time_ms for r in rows(1)] != [r.time_ms for r in rows(2)]


def test_methods_face_the_same_channel():
    """A message that loses nothing with one method loses nothing with the other, in the same time."""
    records = list(run([CART, NO_LM], MESSAGES, [Channel("burst", 0.1, 3)], FakeTokenizer(), FAKE, seeds=range(5)))
    half = len(records) // 2
    by_method = {m: {(r.seed, r.message): r for r in records if r.method == m} for m in ("cart", "no-lm")}
    assert len(by_method["cart"]) == half == 150
    clean = 0
    for key, r in by_method["cart"].items():
        other = by_method["no-lm"][key]
        if not r.recover_calls and not r.waited:
            assert (other.time_ms, other.waited) == (r.time_ms, False)
            clean += 1
        elif not r.waited:
            assert other.waited and other.time_ms > r.time_ms  # recovery of 40 ms beats a 600 ms round trip
    assert 0 < clean < half


def test_result_does_not_depend_on_what_else_is_run():
    alone = list(run([CART], MESSAGES[5:6], [Channel("iid", 0.3)], FakeTokenizer(), FAKE))
    together = list(run([NO_LM, CART], MESSAGES, [Channel("iid", 0.3)], FakeTokenizer(), FAKE))
    assert alone[0] in together


def test_recoverer_gets_the_history():
    seen = []

    class Spy(FakeRecoverer):
        def recover(self, tokens, missing, history, digests):
            seen.append(list(history))
            return super().recover(tokens, missing, history, digests)

    def make(tokens, seed):
        spy = Spy(1.0, 1.0, seed)
        spy.register(tokens)
        return spy

    message = replace(MESSAGES[0], history=("old", "new"))
    for seed in range(20):
        one(Channel("iid", 0.3), recovery=Recovery("spy", make), message=message, seed=seed)
    assert seen and all(h == ["old", "new"] for h in seen)


def test_trace_channel_uses_its_own_loss_rate():
    r = one(Channel("sionna", trace=(0, 0, 0, 1)))
    assert r.loss_rate == 0.25 and r.channel == "sionna"


def test_csv_round_trip(tmp_path):
    records = list(run([CART], MESSAGES, [Channel("none"), Channel("iid", 0.2)], FakeTokenizer(), FAKE))
    dead = one(Channel("dead", trace=(1,)))
    path = tmp_path / "r.csv"
    assert write_csv(path, [*records, dead]) == 61
    back = read_csv(path)
    assert back[:-1] == records
    assert math.isnan(back[-1].time_ms) and not back[-1].delivered
    with open(path, newline="") as file:
        assert next(csv.reader(file)) == [f.name for f in fields(Record)]


def test_summary():
    base = one(Channel("none"))
    records = [replace(base, time_ms=float(t), seed=t) for t in range(1, 20)]
    records.append(replace(base, time_ms=math.nan, delivered=False, waited=True))
    [row] = summary(records)
    assert (row["messages"], row["undelivered"], row["mean_ms"]) == (20, 1, 10)
    assert (row["p50_ms"], row["p95_ms"], row["waited"]) == (10, 19, 0.05)
