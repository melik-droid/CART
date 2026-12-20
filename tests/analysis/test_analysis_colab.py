from pathlib import Path

from cart.analysis.colab_data import records
from cart.interface import Result
from cart.recovery.dataset import load_messages
from cart.sim.experiment import Recovery

DATA = Path(__file__).resolve().parents[2] / "data" / "b2" / "conversations.jsonl"


class Nothing:
    """Recovers nothing, by both routes."""

    def recover(self, tokens, missing, history, digests):
        return {b: Result(None, 1.0, 0.0) for b in missing}

    def solve(self, equations, history):
        return {d: Result(None, 1.0, 0.0) for d in equations.lost_packets}


def test_colab_records_use_given_recovery():
    stub = Recovery("modernbert-large", lambda tokens, seed: Nothing())
    rs = list(records(load_messages(DATA, "tune")[:2], stub))
    assert {r.recovery for r in rs} == {"modernbert-large"}
    assert {r.method for r in rs} >= {"cart", "cart-fec", "rs-full", "cart-fec-equal", "rs-equal", "tcp-full"}
    assert {r.rtt_ms for r in rs} == {300.0, 600.0, 900.0}
    assert {r.burst for r in rs if r.loss_rate == 0.1} >= {0.0, 3.0, 6.0}
