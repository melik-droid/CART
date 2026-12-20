"""The loss lists made with Sionna, as the simulator reads them (A6)."""
from pathlib import Path

import pytest

from cart.analysis.stats import synthetic
from cart.fakes import FakeTokenizer
from cart.sim.clock import Simulator
from cart.sim.experiment import CART, Channel, Message, fake_recovery, run
from cart.sim.link import Link
from cart.sim.loss import TraceLoss
from cart.sim.satellite import FAST, PROFILES, ROBUST, load_trace, read_header, write_trace

LISTS = sorted((Path(__file__).parent.parent / "data" / "sionna").glob("*.txt"))


def test_profiles_leave_room_for_the_frame_in_its_slot():
    for p in PROFILES.values():
        assert p.airtime_ms < p.frame_ms
    assert FAST.frame_ms == pytest.approx(26.15, abs=0.01)
    assert ROBUST.frame_ms == 68


def test_write_and_load(tmp_path):
    path = tmp_path / "x.txt"
    lost = [0, 1, 1, 0] * 60
    write_trace(path, lost, {"profile": "robust", "snr_db": -2})
    channel, link = load_trace(path)
    assert channel.trace == tuple(lost) and channel.name == "sionna-x" and channel.loss_rate == 0.5
    assert link.rate_bps == 10_000 and link.frame_bytes == 85
    assert read_header(path)["snr_db"] == "-2"


@pytest.mark.parametrize("old,new", [("# lost: 1", "# lost: 2"), ("# frames: 4", "# frames: 5"), ("0100", "0x00")])
def test_damaged_list_is_refused(tmp_path, old, new):
    path = tmp_path / "x.txt"
    write_trace(path, [0, 1, 0, 0], {"profile": "fast"})
    path.write_text(path.read_text().replace(old, new))
    with pytest.raises(ValueError):
        load_trace(path)


def test_lists_are_there():
    assert len(LISTS) == 29


@pytest.mark.parametrize("path", LISTS, ids=lambda p: p.stem)
def test_simulated_link_loses_exactly_what_sionna_lost(path):
    """Full frames sent back to back over the whole list: the loss rate of Sionna comes out."""
    channel, config = load_trace(path)
    head = read_header(path)
    sim, arrived = Simulator(), []
    link = Link(sim, config, TraceLoss(channel.trace), arrived.append)
    for _ in channel.trace:
        link.send(bytes(config.frame_bytes))
    sim.run()
    assert link.stats.frames == int(head["frames"])
    assert link.stats.frames_lost == int(head["lost"])
    assert len(arrived) == int(head["frames"]) - int(head["lost"])


def test_experiment_runs_on_a_list():
    channel, link = load_trace(LISTS[0])
    message = Message("m", "the pump stopped at noon and the valve is open " * 8)
    rows = list(run([CART], [message], [channel], FakeTokenizer(), fake_recovery(0.9, 40), link, seeds=range(5)))
    assert all(r.channel == f"sionna-{LISTS[0].stem}" and r.rate_bps == link.rate_bps for r in rows)
    assert all(r.loss_rate == channel.loss_rate for r in rows)


def test_plots_do_not_take_a_list_for_independent_loss():
    """The plots know rows of a list only by the name of the channel."""
    message = Message("m", "the pump stopped at noon and the valve is open")
    for path in LISTS:
        channel, link = load_trace(path)
        rows = list(run([CART], [message], [channel, Channel("iid-0.1", 0.1)], FakeTokenizer(),
                        fake_recovery(0.9, 40), link))
        assert [r.channel for r in synthetic(rows)] == ["iid-0.1"]
