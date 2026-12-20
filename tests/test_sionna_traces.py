"""The parts of the generator that can be checked by hand. Skipped where Sionna is not installed."""
import pytest

pytest.importorskip("openntn")
torch = pytest.importorskip("torch")

from cart.sim.satellite import FAST, ROBUST  # noqa: E402
from cart.sim.sionna_traces import OPEN, Receiver, data_subcarriers, fading, losses, rate_matching  # noqa: E402


def test_rate_matching_sends_each_bit_once_before_repeating():
    order = rate_matching(710, 3200)
    assert sorted(order[:2130]) == list(range(2130))
    assert order[2130:] == order[:1070]
    assert all(i % 3 == 0 for i in order[:710]) and order[0] == 3 * (32 + 1 - 26)


def test_subframe_has_160_data_symbols():
    assert len(data_subcarriers()) == 160


@pytest.mark.parametrize("profile,bad,good", [(FAST, 0, 6), (ROBUST, -10, -4)])
def test_steady_channel_goes_from_all_lost_to_none(profile, bad, good):
    h = torch.ones(1, 100, profile.subframes, profile.repetitions, 12, dtype=torch.complex64)
    receiver = Receiver(profile)
    assert sum(losses(h, receiver, bad)) >= 99
    assert sum(losses(h, receiver, good)) <= 1


def test_channel_changes_slowly_for_a_walker_and_fast_for_a_car():
    def likeness(kmh):
        p = (fading(OPEN, kmh, FAST, 16, 100).abs() ** 2).mean((2, 3, 4))
        p = p - p.mean(1, keepdim=True)
        return float((p[:, 1:] * p[:, :-1]).mean() / (p * p).mean())

    assert likeness(3) > 0.8 > 0.5 > likeness(50)
