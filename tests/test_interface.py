import pytest

from cart.fakes import FakeRecoverer, FakeTokenizer
from cart.interface import Recoverer, Tokenizer, message_hash, packet_digest


def test_digest_sizes_and_determinism():
    d = packet_digest(3, [6279, 13, 247])
    assert len(d) == 4 and d == packet_digest(3, [6279, 13, 247])
    assert len(message_hash([1, 2, 3])) == 8


def test_digest_depends_on_packet_number_and_tokens():
    assert packet_digest(3, [1, 2]) != packet_digest(4, [1, 2])
    assert packet_digest(3, [1, 2]) != packet_digest(3, [2, 1])


def test_token_ids_must_fit_two_bytes():
    with pytest.raises(ValueError):
        packet_digest(0, [70000])


def test_fakes_satisfy_contracts():
    tokenizer: Tokenizer = FakeTokenizer()
    recoverer: Recoverer = FakeRecoverer(0.9)
    assert tokenizer and recoverer


@pytest.mark.parametrize("text", ["Pay 250 USD by Friday.", "  two  spaces\tand tab\n", "cafe\u0301"])
def test_fake_tokenizer_round_trip(text):
    import unicodedata

    t = FakeTokenizer()
    pairs = t.tokenize_message(text)
    assert t.decode([i for i, _ in pairs]) == unicodedata.normalize("NFC", text)


def test_fake_tokenizer_marks_exact():
    t = FakeTokenizer()
    assert [e for _, e in t.tokenize_message("Pay 250 USD")] == [False, True, False]


def test_fake_recoverer_is_never_wrong_and_respects_rate():
    msg = list(range(100, 140))
    r = FakeRecoverer(0.7, seed=1)
    r.register(msg)
    hits = 0
    for _ in range(1000):
        tokens = [None if i % 10 == 3 else t for i, t in enumerate(msg)]
        missing = {0: [i for i in range(40) if i % 10 == 3]}
        res = r.recover(tokens, missing, [], {0: b"dgst"})[0]
        if res.tokens is not None:
            hits += 1
            assert res.tokens == [msg[i] for i in missing[0]]
    assert 650 < hits < 750


def test_fake_recoverer_gives_up_without_digest():
    r = FakeRecoverer(1.0)
    r.register([1, 2, 3])
    assert r.recover([1, None, 3], {0: [1]}, [], {})[0].tokens is None
