import json
import socket

import pytest

pytest.importorskip("tokenizers")

from cart.baselines.hybrid import HybridFormat, hash_tokens_of  # noqa: E402
from cart.baselines.solver import ParityRecoverer  # noqa: E402
from cart.core.packet import decode  # noqa: E402
from cart.recovery.lm import Prediction  # noqa: E402
from cart.recovery.tokenizer import ModernBertTokenizer  # noqa: E402
from cart.udp.events import Reporter  # noqa: E402
from cart.udp.explain import TracingRecoverer, layout_view, recover_view, safe  # noqa: E402

TEXT = ("Irrigation control agent here. Start a long cycle on the drip valve, which feeds the lower rows, and read "
        "the probe again after the cycle ends. If the moisture rises by less than expected, the line is probably "
        "blocked and we send a technician. Please tell the field team before noon so that they can plan the visit. "
        "The spare parts are in the small shed behind the pump house, and the key is with the night guard. Take "
        "pictures of the filter before and after the repair, because the supplier wants to see them this week.")
TOK = ModernBertTokenizer()
IDS = [t for t, _ in TOK.tokenize_message(TEXT)]
WRONG = TOK.tokenize_message(" banana")[0][0]


class LM:
    """Knows two of three tokens at once; `hard` positions are never among its candidates."""

    def __init__(self, hard=(), hopeless=False):
        self.hard, self.hopeless = set(hard), hopeless

    def predict(self, tokens, positions, history):
        out = []
        for p in positions:
            if self.hopeless or p in self.hard:
                out.append({WRONG: -0.1})
            else:
                out.append({IDS[p]: -0.1, WRONG: -3.0})
        return Prediction(out, 5.0)


def equations(lost):
    format_ = HybridFormat()
    packets = [decode(b) for b in format_.packetize(0, TOK.tokenize_message(TEXT))]
    here = [p for i, p in enumerate(packets) if i not in lost]
    r = format_.reassembly(here[0])
    for p in here[1:]:
        r.add(p)
    return r.equations()


def test_layout_matches_the_packets_that_are_sent():
    view = layout_view(TOK, TEXT, HybridFormat())
    assert "".join(view["pieces"]) == TEXT
    placed = sorted(p for packet in view["packets"] for p in packet if p is not None)
    assert placed == list(range(len(IDS) + 4))  # every token once, and the four hash parts
    assert [int(h, 16) for h in view["hash"]] == hash_tokens_of(IDS)
    assert len(view["packets"]) + view["parity"] == len(HybridFormat().packetize(0, TOK.tokenize_message(TEXT)))


def test_tracing_changes_no_result_and_explains_it():
    eq = equations({0, 1})
    lost = [p for column in eq.columns for _, p in column[0]]
    hard = [next(p for p in lost if p < len(IDS) and TOK.decode([IDS[p]]).strip().isalpha())]
    plain = ParityRecoverer(LM(hard)).solve(eq, [])
    tracing = TracingRecoverer(LM(hard))
    assert tracing.solve(eq, []) == plain and all(r.tokens for r in plain.values())
    view = recover_view(TOK, tracing, IDS, True, 12.0)
    assert view["runs"][-1]["found"] and view["runs"][-1]["tries"] >= 1
    assert view["guesses"][str(hard[0])][::2] == [" banana", False]
    pair = view["pair"]
    assert pair["hard"] == hard[0] and pair["hard_rank"] is None and pair["easy_rank"] == 1
    assert pair["rows"][0]["right"] and pair["rows"][0]["hard"] == TOK.decode([IDS[hard[0]]])
    assert pair["rows"][0]["p"] > pair["rows"][1]["p"] and pair["rows"][1]["first"]


def test_the_example_shown_is_a_code_if_one_was_recovered(monkeypatch):
    text = TEXT.replace("The spare parts are", "The code is K7Q9 and the spare parts are")
    ids = [t for t, _ in TOK.tokenize_message(text)]
    monkeypatch.setitem(globals(), "TEXT", text)
    monkeypatch.setitem(globals(), "IDS", ids)
    eq = equations({0, 1})
    lost = [p for column in eq.columns for _, p in column[0] if p < len(ids)]
    words = [next(p for p in lost if TOK.decode([ids[p]]).strip().isalpha())]
    codes = [p for p in lost if any(c.isdigit() for c in TOK.decode([ids[p]]))]
    assert codes
    tracing = TracingRecoverer(LM(words + codes))
    assert all(r.tokens for r in tracing.solve(eq, []).values())
    assert recover_view(TOK, tracing, ids, True, 1.0)["pair"]["hard"] in codes


def test_failed_recovery_is_explained_too():
    tracing = TracingRecoverer(LM(hopeless=True))
    results = tracing.solve(equations({0, 1}), [])
    assert all(r.tokens is None for r in results.values())
    view = recover_view(TOK, tracing.passes, IDS, False, 5.0)
    assert not view["ok"] and view["pair"] is None and not any(r["found"] for r in view["runs"])
    json.dumps(view)


def test_a_broken_view_returns_nothing():
    assert safe(recover_view, TOK, [{"nonsense": 1}], IDS, True, 1.0) is None


def test_large_events_arrive():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
        s.settimeout(2)
        Reporter("A", s.getsockname()).emit("big", text="x" * 40_000)
        assert len(json.loads(s.recv(65536))["text"]) == 40_000
