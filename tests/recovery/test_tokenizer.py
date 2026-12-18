import unicodedata

import pytest

pytest.importorskip("tokenizers")  # optional dependency (comes with the "lm" extra)

from cart.interface import MAX_TOKEN_ID, Tokenizer
from cart.recovery.tokenizer import ModernBertTokenizer

T = ModernBertTokenizer()


def d(i):
    return T.decode([i])


def test_contract():
    t: Tokenizer = T
    assert t


def test_empty():
    assert T.tokenize_message("") == []


def test_plain_not_exact():
    assert all(not e for _, e in T.tokenize_message("Alice met Bob in Berlin."))


def test_exact_tokens():
    m = "Order 4821 ships on 2026-12-20, total $49.90."
    assert "".join(d(i) for i, e in T.tokenize_message(m) if e) == " 4821 2026-12-20 $49.90"


def test_boundary_token():
    # the " $" token starts on the space before "$"
    flags = [(d(i), e) for i, e in T.tokenize_message("total $49")]
    assert (" $", True) in flags and ("total", False) in flags


def test_json_keys_not_exact():
    toks = {d(i): e for i, e in T.tokenize_message('{"order_id":"A7F3-221","items":3}')}
    assert toks["order"] is False and toks["221"] is True and toks["3"] is True


def test_caps_setting():
    assert any(e for _, e in T.tokenize_message("Use the API"))
    assert not any(e for _, e in ModernBertTokenizer(caps_exact=False).tokenize_message("Use the API"))


@pytest.mark.parametrize(
    "m",
    ["Order 4821, total $49.90.", "Merhaba dünya 😀 naïve", "İstanbul ığüşöç",
     "a  b\n\tc", "x\r\ny", '{"a":1}', "cafe\u0301", ""],
)
def test_roundtrip(m):
    ids = [i for i, _ in T.tokenize_message(m)]
    assert T.decode(ids) == unicodedata.normalize("NFC", m)
    assert all(0 <= i <= MAX_TOKEN_ID for i in ids)
