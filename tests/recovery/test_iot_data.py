import json
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "data" / "b2" / "iot.jsonl"
ROWS = [json.loads(line) for line in PATH.open() if line.strip()] if PATH.exists() else []


def _has_json(text: str) -> bool:
    """Some balanced {...} substring parses as a JSON object."""
    for start, ch in enumerate(text):
        if ch != "{":
            continue
        depth = 0
        for end in range(start, len(text)):
            depth += {"{": 1, "}": -1}.get(text[end], 0)
            if depth == 0:
                try:
                    if isinstance(json.loads(text[start : end + 1]), dict):
                        return True
                except ValueError:
                    pass
                break
    return False


def test_iot_shape():
    assert len(ROWS) == 20 and len({r["scenario"] for r in ROWS}) == 20
    for r in ROWS:
        assert len(r["messages"]) == 12, r["scenario"]
        for m in r["messages"]:
            assert m.isascii() and m == " ".join(m.split()), (r["scenario"], m[:60])
            assert 40 <= len(m.split()) <= 150, (r["scenario"], len(m.split()), m[:60])


def test_iot_json_parses():
    for r in ROWS:
        assert sum(_has_json(m) for m in r["messages"]) >= 6, r["scenario"]
