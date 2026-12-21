import random

import pytest
from helpers import rec

from cart.analysis.sionna import cluster_diff, parse_channel, start_terminal
from cart.sim.experiment import Channel


def test_parse_channel():
    c = parse_channel("sionna-robust_urban-nlos_3kmh_-2dB")
    assert (c.link, c.place, c.kmh, c.snr_db) == ("robust", "urban-nlos", 3, -2)
    assert parse_channel("sionna-fast_rural_50kmh_+10dB").snr_db == 10
    with pytest.raises(ValueError):
        parse_channel("iid-0.1")


def test_start_terminal_is_where_the_trial_reads_the_list():
    # Entry i of the list belongs to user i // 500; here a user's entries are all lost or all fine.
    trace = tuple(int(i // 500 % 2 == 0) for i in range(40_000))
    for seed in range(20):
        first = Channel("t", trace=trace).loss(random.Random(f"{seed}/m1"))
        user = start_terminal("m1", seed)
        assert 0 <= user < 80 and first.lost(0) == (user % 2 == 0)


def pairs(diffs):
    return [rec(m, message=f"m{i}", time_ms=500.0 + d) for i, d in enumerate(diffs) for m, d in (("a", d), ("b", 0))]


def test_cluster_diff_is_wider_when_trials_share_a_user():
    rs = pairs([-100] * 10 + [100] * 10)
    alone = cluster_diff(rs, "a", "b", lambda r: r.message)
    shared = cluster_diff(rs, "a", "b", lambda r: int(r.message[1:]) // 10)
    assert alone.mean == shared.mean == 0 and alone.n == 20
    assert shared.high - shared.low > 2 * (alone.high - alone.low)


def test_cluster_diff_drops_pairs_without_a_time_but_not_for_shares():
    rs = pairs([10, 20]) + [rec("a", message="x", delivered=False, waited=True), rec("b", message="x", time_ms=700)]
    times = cluster_diff(rs, "a", "b", lambda r: r.message)
    assert (times.mean, times.n, times.dropped) == (15, 2, 1)
    share = cluster_diff(rs, "a", "b", lambda r: r.message, lambda r: float(r.waited))
    assert share.n == 3 and share.dropped == 0 and share.mean == pytest.approx(1 / 3)


def test_cluster_diff_refuses_mixed_channels():
    with pytest.raises(ValueError):
        cluster_diff(pairs([1]) + pairs([2]), "a", "b", lambda r: r.message)


def test_figure(tmp_path):
    pytest.importorskip("matplotlib")
    from cart.analysis.sionna import figure

    rs = [rec(m, channel=f"sionna-robust_{p}_3kmh_{s:+d}dB", message=f"m{k}", time_ms=500.0 + k)
          for m in ("cart-fec", "rs-full", "tcp-full") for p in ("rural", "urban-nlos") for s in (-2, 0) for k in range(3)]
    figure(rs, tmp_path / "f.pdf", "en")
    assert (tmp_path / "f.pdf").exists()
    with pytest.raises(ValueError):
        figure([rec()], tmp_path / "g.pdf", "en")
