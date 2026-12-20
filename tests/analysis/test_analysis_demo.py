from pathlib import Path

from cart.analysis.demo_data import demo_records
from cart.recovery.dataset import load_messages

DATA = Path(__file__).resolve().parents[2] / "data" / "b2" / "conversations.jsonl"


def test_demo_records_cover_axes():
    msgs = load_messages(DATA, "tune")[:3]
    rs = list(demo_records(msgs))
    assert {r.method for r in rs} >= {"cart", "rs-equal", "tcp-full"}
    assert {r.rtt_ms for r in rs} == {300.0, 600.0, 900.0}
    assert {r.burst for r in rs if r.loss_rate == 0.1} >= {0.0, 3.0, 6.0}
    assert all(r.recovery.startswith("fake") for r in rs)
