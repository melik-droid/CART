import json
import random

from cart.recovery.long_messages import eligible, load_long, norm, pick


def test_norm_and_eligible():
    assert norm("a  {{Order Number}}\n b") == "a {{Order_Number}} b"
    assert eligible(" ".join(["w"] * 120))
    assert not eligible(" ".join(["w"] * 99)) and not eligible("é " * 120)
    assert not eligible(" ".join(["w"] * 110) + " ```code```")


def test_selection_excludes_seen_texts():
    pool = [{"text": f"t{i}", "history": [f"h{i}"]} for i in range(10)]
    out = pick(pool, 5, {"t1", "h2"}, random.Random(0))
    assert len(out) == 5 and not {x["text"] for x in out} & {"t1", "t2"}


def test_load_long(tmp_path):
    p = tmp_path / "l.jsonl"
    p.write_text(json.dumps({"id": "long-agent-000", "src": "agent", "text": "hello", "history": ["a", "b"]}) + "\n")
    (m,) = load_long(p)
    assert m.id == "long-agent-000" and m.text == "hello" and m.history == ("a", "b") and m.source == "agent"


def test_committed_long_messages_are_held_out():
    from pathlib import Path

    from cart.recovery.long_messages import seen_texts

    root = Path(__file__).resolve().parents[2]
    seen = seen_texts()
    for m in load_long(root / "data" / "b2" / "uzun_final.jsonl"):
        assert m.text not in seen and not set(m.history) & seen, m.id
