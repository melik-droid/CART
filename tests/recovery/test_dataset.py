import json

import pytest

from cart.recovery.dataset import Conversation, load_conversations, load_messages, to_messages


def row(i, split="final", src="camel", n=12):
    return {"id": f"{src}-{i:03d}", "src": src, "split": split, "messages": [f"m{k}" for k in range(n)]}


def write(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return path


def test_messages_carry_history():
    ms = to_messages([Conversation("camel-000", "camel", "final", tuple(f"m{k}" for k in range(12)))])
    assert len(ms) == 12 and ms[0].history == () and ms[0].id == "camel-000-00"
    assert ms[5].text == "m5" and ms[5].history == ("m0", "m1", "m2", "m3", "m4") and ms[5].source == "camel"


def test_load_messages_filters_split_and_src(tmp_path):
    p = write(tmp_path / "c.jsonl", [row(0), row(1), row(2, "tune", "iot")])
    assert len(load_messages(p, "final")) == 24
    assert len(load_messages(p, "tune", "iot")) == 12
    assert load_messages(p, "tune", "camel") == []


@pytest.mark.parametrize("bad", [row(0, n=10), row(0, split="test"), row(0, src="x")])
def test_rejects_bad_rows(tmp_path, bad):
    with pytest.raises(ValueError):
        load_conversations(write(tmp_path / "c.jsonl", [bad]))


def test_split_is_per_conversation(tmp_path):
    with pytest.raises(ValueError):
        load_conversations(write(tmp_path / "c.jsonl", [row(0), row(0, "tune")]))


def test_describe_counts():
    from cart.fakes import FakeTokenizer
    from cart.recovery.dataset import describe

    convs = [Conversation("camel-000", "camel", "final", tuple(["word " * 100] * 12))]
    (r,) = describe(convs, FakeTokenizer())
    assert r["src"] == "camel" and r["split"] == "final" and r["messages"] == 12
    assert r["one_packet_share"] == 0.0 and r["exact_share"] == 0.0


@pytest.mark.parametrize("split,src", [("Final", None), ("final", "IoT")])
def test_load_messages_rejects_unknown_split_or_src(tmp_path, split, src):
    p = write(tmp_path / "c.jsonl", [row(0)])
    with pytest.raises(ValueError):
        load_messages(p, split, src)
