import math

from cart import interface
from cart.interface import packet_digest
from cart.recovery.recoverer import search


def d(block, ids):
    return packet_digest(block, ids)


C = [{5: -0.1, 6: -2.0}, {7: -0.2, 8: -0.3}]


def test_finds_best_first():
    f = search(C, 3, d(3, [5, 7]), 3000)
    assert f.tokens == [5, 7] and f.tries == 1 and math.isclose(f.logprob, -0.3)


def test_finds_lower_ranked():
    f = search(C, 3, d(3, [5, 8]), 3000)
    assert f.tokens == [5, 8] and f.tries == 2


def test_small_space_exhausted():
    f = search(C, 3, d(3, [9, 9]), 3000)
    assert f.tokens is None and f.tries == 4 and f.logprob == float("-inf")


def test_truth_not_in_candidates():
    many = [{i: -i * 0.01 for i in range(100)} for _ in range(8)]
    f = search(many, 0, d(0, [999] * 8), 3000)
    assert f.tokens is None and f.tries == 3000


def test_no_duplicate_tries(monkeypatch):
    seen = []
    real = interface.packet_digest

    def recording(block, ids):
        seen.append(tuple(ids))
        return real(block, ids)

    monkeypatch.setattr(interface, "packet_digest", recording)
    search([{1: -0.1, 2: -0.2}] * 3, 0, b"\0\0\0\0", 3000)
    assert len(seen) == len(set(seen)) == 8


def test_truncated_digest_compares_prefix():
    full = d(3, [5, 8])
    f = search(C, 3, full[:1] + b"\xff\xff\xff", 3000, digest_bytes=1)
    assert f.tokens is not None and f.tries <= 2  # first byte match is enough
