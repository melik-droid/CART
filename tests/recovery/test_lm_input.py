import pytest

from cart.recovery.lm import Specials, build_input, history_ids

S = Specials(cls=1, sep=2, mask=3)


def test_history_ids_keeps_newest():
    assert history_ids([[10, 11], [12]], sep=2, budget=10) == [10, 11, 2, 12, 2]
    assert history_ids([[10, 11], [12]], sep=2, budget=3) == [2, 12, 2]
    assert history_ids([[10]], sep=2, budget=0) == []


def test_build_input_layout():
    ids, at = build_input([20, None, 22, None], [3, 1], [10, 2], S, max_len=100)
    assert ids == [1, 10, 2, 20, 3, 22, 3, 2]
    assert at == [6, 4]  # positions order kept


def test_empty_history():
    ids, at = build_input([None, 21], [0], [], S, max_len=100)
    assert ids == [1, 3, 21, 2] and at == [1]


def test_positions_must_match_none():
    with pytest.raises(ValueError):
        build_input([None, None], [0], [], S, 100)  # a None not in positions
    with pytest.raises(ValueError):
        build_input([20, None], [0, 1], [], S, 100)  # a position that is not None
    with pytest.raises(ValueError):
        build_input([None], [0, 0], [], S, 100)  # duplicate position
    with pytest.raises(ValueError):
        build_input([None], [1], [], S, 100)  # out of range


def test_long_input_trims_history_first():
    ids, at = build_input([None, 21], [0], [10, 11, 12, 2], S, max_len=6)
    assert ids == [1, 12, 2, 3, 21, 2] and at == [3]


def test_message_too_long():
    with pytest.raises(ValueError):
        build_input([None, 21, 22], [0], [], S, max_len=4)
