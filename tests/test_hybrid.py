"""CART + FEC: layout, equations, the solver with a fake model, and whole messages (A7)."""
from __future__ import annotations

import math
import random

import pytest

from cart.baselines import erasure
from cart.baselines.hybrid import HASH_TOKENS, HybridFormat, Slots
from cart.baselines.methods import fixed_parity, hybrid
from cart.baselines.solver import ParityRecoverer
from cart.core.packet import DataPacket, decode, decode_tokens
from cart.fakes import FakeTokenizer
from cart.recovery.lm import Prediction
from cart.sim.experiment import Channel, Message, Recovery, run

VOCABULARY = 50_000


class FakeLM:
    """Knows the message. The truth is among its candidates, first with probability `first`."""

    def __init__(self, truth, first: float = 0.8, listed: float = 1.0, seed: int = 0) -> None:
        self.truth, self.first, self.listed = list(truth), first, listed
        self.rng = random.Random(seed)
        self.calls = 0

    def predict(self, tokens, positions, history) -> Prediction:
        self.calls += 1
        assert list(positions) == [i for i, t in enumerate(tokens) if t is None]
        assert all(t is None or t == self.truth[i] for i, t in enumerate(tokens)), "wrong text filled in"
        out = []
        for p in positions:
            others = self.rng.sample(range(VOCABULARY), 20)
            weights = [0.5 / 2**i for i in range(20)]
            if self.rng.random() < self.listed:
                others.insert(0 if self.rng.random() < self.first else 2, self.truth[p])
                weights.insert(0, 0.5)
            total = sum(weights) * 1.02
            out.append({t: math.log(w / total) for t, w in zip(others, weights)})
        return Prediction(out, 40.0)


def message(n: int, seed: int = 0) -> list[tuple[int, bool]]:
    rng = random.Random(seed)
    return [(rng.randrange(VOCABULARY), rng.random() < 0.2) for _ in range(n)]


def receive(format_: HybridFormat, packets: list[bytes], lost: set[int]):
    parsed = [decode(p) for i, p in enumerate(packets) if i not in lost]
    assert all(isinstance(p, DataPacket) for p in parsed)
    parts = format_.reassembly(parsed[0])
    for p in parsed[1:]:
        parts.add(p)
    return parts


def test_matrix_inverse_undoes_the_code():
    rows = [[erasure.rs_factor(q, d) for d in (0, 2, 5)] for q in (7, 8, 9)]
    inverse = erasure.inverse_matrix(rows)
    tokens = [12345, 0, 65535]
    sums = []
    for row in rows:
        total = 0
        for factor, token in zip(row, tokens):
            total ^= erasure.times(factor, token)
        sums.append(total)
    for row, token in zip(inverse, tokens):
        back = 0
        for factor, value in zip(row, sums):
            back ^= erasure.times(factor, value)
        assert back == token


@pytest.mark.parametrize("n", [1, 2, 34, 35, 36, 100, 131, 400])
def test_every_position_has_one_slot(n):
    slots = Slots(n, 39)
    places = sorted(p for row in slots.of for p in row if p is not None)
    assert places == list(range(n + HASH_TOKENS))
    assert all(len(row) == slots.size <= 39 for row in slots.of)


def test_tokens_of_one_equation_are_far_apart():
    slots = Slots(150, 39)
    for j in range(slots.size):
        places = sorted(p for row in slots.of if (p := row[j]) is not None)
        assert all(b - a > 10 for a, b in zip(places, places[1:]))


@pytest.mark.parametrize("n", [1, 20, 60, 150])
@pytest.mark.parametrize("parity", [1, 2, 3])
def test_parity_alone_replaces_as_many_packets(n, parity):
    tokens, rng = message(n), random.Random(n)
    format_ = HybridFormat(fixed_parity(parity))
    packets = format_.packetize(7, tokens)
    assert all(len(p) <= 85 for p in packets)
    for _ in range(20):
        parts = receive(format_, packets, set(rng.sample(range(len(packets)), parity)))
        assert parts.missing_packets() == []
        assert parts.tokens() == [t for t, _ in tokens]
        assert parts.verified()


def test_equations_hold_for_the_real_message():
    tokens = message(150)
    format_ = HybridFormat(fixed_parity(2))
    packets = format_.packetize(0, tokens)
    sent = [decode_tokens(decode(p).body) for p in packets]
    e = receive(format_, packets, {0, 2, 3}).equations()
    assert e.lost_packets == [0, 2, 3] and len(e.parities) == 2
    for j, (lost, sums) in enumerate(e.columns):
        for q, total in zip(e.parities, sums):
            for d, _ in lost:
                total ^= erasure.times(erasure.rs_factor(q, d), sent[d][j])
            assert total == 0


@pytest.mark.parametrize("parity, lost", [(1, {0, 1}), (1, {1, 3}), (2, {0, 1, 2}), (2, {0, 2, 5}), (1, {0, 1, 2})])
def test_model_finds_what_parity_cannot(parity, lost):
    tokens = message(150)
    ids = [t for t, _ in tokens]
    format_ = HybridFormat(fixed_parity(parity), max_guessed=0.5)
    packets = format_.packetize(0, tokens)
    parts = receive(format_, packets, lost)
    assert parts.missing_packets()
    assert parts.recoverable(parts.missing_packets())
    results = ParityRecoverer(FakeLM(ids, first=0.95)).solve(parts.equations(), [])
    for packet, result in results.items():
        assert result.tokens == decode_tokens(decode(packets[packet]).body)
        assert result.elapsed_ms > 40
        assert parts.fill(packet, result.tokens)
    assert parts.verified() and parts.tokens() == ids


def test_nothing_is_returned_when_the_truth_is_unlikely():
    tokens = message(150)
    format_ = HybridFormat(fixed_parity(1))
    parts = receive(format_, format_.packetize(0, tokens), {0, 1})
    lm = FakeLM([t for t, _ in tokens], listed=0.0)
    results = ParityRecoverer(lm, max_tries=50, max_passes=1).solve(parts.equations(), [])
    assert set(results) == {0, 1} and all(r.tokens is None for r in results.values())


def test_tokens_outside_the_vocabulary_are_never_options():
    """Found with the real model: such a token was filled in and crashed it."""
    tokens = message(150)
    format_ = HybridFormat(fixed_parity(1))
    e = receive(format_, format_.packetize(0, tokens), {0, 1}).equations()
    lm = FakeLM([t for t, _ in tokens], listed=0.0)  # only wrong guesses, so any token can come out
    missing = [i for i, t in enumerate(e.tokens) if t is None]
    candidates = dict(zip(missing, lm.predict(e.tokens, missing, []).candidates))

    def largest(solver: ParityRecoverer) -> int:
        return max(
            t for lost, sums in e.columns for _, option in solver._options(lost, sums, e.parities, candidates)[0]
            for t in option.values()
        )

    assert largest(ParityRecoverer(lm, vocabulary=0x10000)) >= 50_368  # the case does occur
    assert largest(ParityRecoverer(lm)) < 50_368


def test_not_recoverable_without_parity_or_hash():
    tokens = message(150)  # 4 data packets and 1 parity packet
    format_ = HybridFormat(fixed_parity(1))
    packets = format_.packetize(0, tokens)
    assert len(packets) == 5
    parts = receive(format_, packets, {1, 4})
    assert not parts.recoverable([1, 4])
    parts = receive(format_, packets, {1, 2})
    assert parts.recoverable([1, 2])


def test_model_is_not_asked_to_guess_too_much():
    tokens = message(150)  # 4 data packets
    format_ = HybridFormat(fixed_parity(1))
    packets = format_.packetize(0, tokens)
    assert receive(format_, packets, {0, 1}).recoverable([0, 1])  # one packet, a quarter
    assert not receive(format_, packets, {0, 1, 2}).recoverable([0, 1, 2])  # two packets, half
    bold = HybridFormat(fixed_parity(1), max_guessed=0.5)
    assert receive(bold, packets, {0, 1, 2}).recoverable([0, 1, 2])


def test_solver_stops_when_its_time_is_up():
    tokens = message(150)
    format_ = HybridFormat(fixed_parity(1))
    e = receive(format_, format_.packetize(0, tokens), {0, 1}).equations()
    ids = [t for t, _ in tokens]
    slow, fast = FakeLM(ids, first=0.3), FakeLM(ids, first=0.3)
    ParityRecoverer(slow, max_tries=1).solve(e, [])
    ParityRecoverer(fast, max_tries=1, max_ms=1).solve(e, [])
    assert fast.calls == 1 < slow.calls


def test_wrong_recovery_is_noticed_and_taken_back():
    tokens = message(150)
    format_ = HybridFormat(fixed_parity(1))
    packets = format_.packetize(0, tokens)
    parts = receive(format_, packets, {0, 1})
    for d in (0, 1):
        assert parts.fill(d, [1] * parts._slots.size)
    assert not parts.verified()
    assert parts.drop_recovered() == 2
    assert parts.missing_packets() == [0, 1]
    parts.add(decode(packets[0]))
    assert parts.verified()


def fake_lm(first: float) -> Recovery:
    return Recovery("fake-lm", lambda ids, seed: ParityRecoverer(FakeLM(ids, first, seed=seed)))


def words(n: int, seed: int) -> str:
    rng = random.Random(seed)
    return " ".join("".join(rng.choices("abcdefghij", k=5)) for _ in range(n))


def test_whole_messages_arrive_intact_and_wait_less_often():
    """run() raises if a delivered message differs from the one sent."""
    messages = [Message(str(i), words(60 + i, i)) for i in range(60)]
    methods = [hybrid("with-lm", HybridFormat(fixed_parity(1))),
               hybrid("without-lm", HybridFormat(fixed_parity(1)), use_model=False)]
    records = list(run(methods, messages, [Channel("iid", 0.15)], FakeTokenizer(), fake_lm(0.9), seeds=range(10)))
    waited = {m.name: sum(r.waited for r in records if r.method == m.name) for m in methods}
    assert all(r.delivered for r in records)
    assert waited["without-lm"] > 40  # enough cases to compare
    assert waited["with-lm"] < 0.75 * waited["without-lm"]
    assert not any(r.hash_failures for r in records)


def test_no_loss_costs_nothing_extra():
    records = list(run([hybrid("h", HybridFormat(fixed_parity(1)))], [Message("0", words(100, 1))],
                       [Channel("none")], FakeTokenizer(), fake_lm(0.9)))
    # 104 tokens with the hash: 3 data packets, then one parity packet that nobody waits for
    data_bytes = 7 + 35 * 2
    assert records[0].data_frames == 4
    assert records[0].data_bytes == 4 * data_bytes
    assert records[0].time_ms == pytest.approx(300 + 3 * 85 * 8 / 26)
