import math

from cart.interface import Result, packet_digest
from cart.recovery.lm import Prediction
from cart.recovery.recoverer import LMRecoverer, lm_recovery


class FakeLM:
    """Truth ranked first; positions in hidden_first are wrong on the first call only."""

    def __init__(self, truth, hidden_first):
        self.truth = truth
        self.hidden_first = set(hidden_first)
        self.calls = 0

    def predict(self, tokens, positions, history):
        self.calls += 1
        out = []
        for p in positions:
            if self.calls == 1 and p in self.hidden_first:
                out.append({999: -0.1, 998: -0.2})
            else:
                out.append({self.truth[p]: -0.1, 999: -0.5})
        return Prediction(out, 10.0)


truth = [11, 12, 13, 14]
missing = {0: [0, 2], 1: [1, 3]}
dig = {b: packet_digest(b, [truth[p] for p in ps]) for b, ps in missing.items()}


def test_recovers_all_in_one_pass():
    lm = FakeLM(truth, set())
    r = LMRecoverer(lm, try_ms=1.0).recover([None] * 4, missing, [], dig)
    assert r[0].tokens == [11, 13] and r[1].tokens == [12, 14] and lm.calls == 1


def test_second_pass_after_fill():
    lm = FakeLM(truth, {1, 3})
    r = LMRecoverer(lm, try_ms=1.0).recover([None] * 4, missing, [], dig)
    assert r[1].tokens == [12, 14] and lm.calls == 2


def test_elapsed_is_cumulative():
    lm = FakeLM(truth, set())
    r = LMRecoverer(lm, try_ms=1.0).recover([None] * 4, missing, [], dig)
    assert r[0].elapsed_ms == 10.0 + 1.0 and r[1].elapsed_ms == 10.0 + 2.0


def test_no_digest_no_model():
    lm = FakeLM(truth, set())
    r = LMRecoverer(lm).recover([None] * 4, missing, [], {})
    assert r == {0: Result(None, 0.0, 0.0), 1: Result(None, 0.0, 0.0)} and lm.calls == 0


def test_unrecoverable_gets_total_time_and_zero_confidence():
    lm = FakeLM(truth, {0, 1, 2, 3})  # hidden only on call 1; nothing found, so stop
    r = LMRecoverer(lm, try_ms=1.0).recover([None] * 4, missing, [], dig)
    assert r[0].tokens is None and r[0].confidence == 0.0 and lm.calls == 1
    assert r[0].elapsed_ms == r[1].elapsed_ms == 10.0 + 8 * 1.0  # 4 tries per block


def test_confidence_is_probability_of_accepted():
    r = LMRecoverer(FakeLM(truth, set())).recover([None] * 4, missing, [], dig)
    assert math.isclose(r[0].confidence, math.exp(-0.2))


def test_lm_recovery_makes_recoverer():
    rec = lm_recovery(FakeLM(truth, set()))
    assert isinstance(rec.make([1, 2], 0), LMRecoverer) and rec.name == "modernbert-large"
