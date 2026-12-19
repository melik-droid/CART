from itertools import groupby

import pytest

from cart.sim import (
    GilbertElliott,
    IndependentLoss,
    Link,
    LinkConfig,
    NoLoss,
    Simulator,
    TraceLoss,
)

# 100-byte frames at 80 kbit/s: one frame takes exactly 10 ms
CONFIG = LinkConfig(frame_bytes=100, rtt_ms=600, rate_bps=80_000)


def make_link(loss, config=CONFIG):
    sim, got = Simulator(), []
    link = Link(sim, config, loss, lambda data: got.append((sim.now, data)))
    return sim, link, got


# --- clock


def test_events_run_in_time_order_and_ties_in_schedule_order():
    sim, seen = Simulator(), []
    for time, name in [(5, "c"), (1, "a"), (5, "d"), (2, "b")]:
        sim.at(time, seen.append, name)
    sim.run()
    assert seen == ["a", "b", "c", "d"] and sim.now == 5


def test_event_can_schedule_another_and_be_cancelled():
    sim, seen = Simulator(), []
    sim.at(1, lambda: sim.after(2, lambda: seen.append(sim.now)))
    sim.at(2, seen.append, "cancelled").cancel()
    sim.run()
    assert seen == [3]


def test_run_until_stops_and_continues():
    sim, seen = Simulator(), []
    sim.at(1, seen.append, 1)
    sim.at(9, seen.append, 9)
    sim.run(until=5)
    assert seen == [1] and sim.now == 5
    sim.run()
    assert seen == [1, 9]


def test_cannot_schedule_in_the_past():
    sim = Simulator()
    sim.run(until=5)
    with pytest.raises(ValueError):
        sim.at(4, print)


# --- loss models


@pytest.mark.parametrize("rate", [0.01, 0.05, 0.10, 0.30])
def test_independent_loss_matches_rate_and_is_memoryless(rate):
    n = 200_000
    loss = IndependentLoss(rate, seed=1)
    x = [loss.lost(i) for i in range(n)]
    assert sum(x) / n == pytest.approx(rate, rel=0.07)
    after_loss = [b for a, b in zip(x, x[1:]) if a]
    assert sum(after_loss) / len(after_loss) == pytest.approx(rate, abs=0.02)


@pytest.mark.parametrize("rate,burst", [(0.02, 2), (0.10, 3), (0.10, 5)])
def test_gilbert_elliott_matches_rate_and_burst_length(rate, burst):
    n = 300_000
    loss = GilbertElliott(rate, burst, seed=2)
    x = [loss.lost(i) for i in range(n)]
    runs = [len(list(g)) for lost, g in groupby(x) if lost]
    assert sum(x) / n == pytest.approx(rate, rel=0.07)
    assert sum(runs) / len(runs) == pytest.approx(burst, rel=0.07)


def test_same_seed_same_channel_in_any_order():
    a, b = GilbertElliott(0.1, 3, seed=7), GilbertElliott(0.1, 3, seed=7)
    b.lost(999)  # asking ahead must not change earlier answers
    assert [a.lost(i) for i in range(1000)] == [b.lost(i) for i in range(1000)]
    other = GilbertElliott(0.1, 3, seed=8)
    assert [a.lost(i) for i in range(1000)] != [other.lost(i) for i in range(1000)]


def test_extreme_rates():
    assert not any(IndependentLoss(0, seed=1).lost(i) for i in range(1000))
    for bad in (-0.1, 1, 1.5):
        with pytest.raises(ValueError):
            IndependentLoss(bad, seed=1)
    with pytest.raises(ValueError):
        GilbertElliott(0.9, 1, seed=1)


def test_trace_from_file_start_and_wrap(tmp_path):
    path = tmp_path / "trace.txt"
    path.write_text("# SNR 3 dB\n0100\n1 0\n")
    trace = TraceLoss.from_file(path)
    assert [trace.lost(i) for i in range(7)] == [False, True, False, False, True, False, False]
    assert trace.rate == pytest.approx(2 / 6)
    assert TraceLoss.from_file(path, start=4).lost(0)
    path.write_text("0120")
    with pytest.raises(ValueError):
        TraceLoss.from_file(path)


# --- link


def test_arrival_time_and_queueing():
    sim, link, got = make_link(NoLoss())
    link.send(b"a")  # a small packet still takes a whole 10 ms frame
    link.send(b"b" * 250)  # 3 frames, waits for the first packet
    sim.run()
    assert got == [(310, b"a"), (340, b"b" * 250)]
    assert (link.stats.frames, link.stats.bytes, link.stats.airtime_ms) == (4, 251, 40)


def test_frames_start_on_slot_boundaries():
    sim, link, got = make_link(NoLoss())
    sim.at(20, link.send, b"a")  # exactly on a boundary
    sim.at(33, link.send, b"b")  # waits until 40
    sim.run()
    assert [t for t, _ in got] == [330, 350]


def test_variable_frames_take_time_by_size():
    config = LinkConfig(frame_bytes=100, rtt_ms=50, rate_bps=80_000, fixed_frames=False)
    sim, link, got = make_link(TraceLoss([0, 1, 0, 0]), config)
    for data in (b"a" * 10, b"b" * 10, b"c" * 150):
        link.send(data)
    sim.run()
    assert got == [(26, b"a" * 10), (42, b"c" * 150)]


def test_one_lost_fragment_loses_the_whole_packet():
    sim, link, got = make_link(TraceLoss([0, 1, 0, 0, 0, 0]))
    link.send(b"a" * 300)
    link.send(b"b" * 300)
    sim.run()
    assert got == [(360, b"b" * 300)]  # the lost packet still took its time
    assert (link.stats.packets_lost, link.stats.frames_lost) == (1, 1)


def test_fragmented_packet_loss_rate():
    sim, link, _ = make_link(IndependentLoss(0.05, seed=3))
    for _ in range(20_000):
        link.send(b"x" * 1500)  # 15 frames
    assert link.stats.frames_lost / link.stats.frames == pytest.approx(0.05, rel=0.05)
    assert 1 - link.stats.packets_lost / link.stats.packets == pytest.approx(0.95**15, rel=0.05)


def test_retransmission_sees_the_channel_at_its_own_time():
    sim, link, got = make_link(TraceLoss([1, 1, 1, 0, 1]))
    sim.at(0, link.send, b"first")
    sim.at(30, link.send, b"again")
    sim.run()
    assert got == [(340, b"again")]


def test_whole_run_is_reproducible():
    def run(seed):
        sim, link, got = make_link(GilbertElliott(0.1, 3, seed))
        for i in range(500):
            sim.at(i * 7.3, link.send, i.to_bytes(2, "big"))
        sim.run()
        return got

    assert run(1) == run(1)
    assert run(1) != run(2)


@pytest.mark.parametrize("kwargs", [{"frame_bytes": 0}, {"rtt_ms": -1}, {"rate_bps": 0}])
def test_invalid_config(kwargs):
    with pytest.raises(ValueError):
        LinkConfig(**{"frame_bytes": 85, "rtt_ms": 600, "rate_bps": 1000, **kwargs})


def test_empty_packet_is_rejected():
    _, link, _ = make_link(NoLoss())
    with pytest.raises(ValueError):
        link.send(b"")
