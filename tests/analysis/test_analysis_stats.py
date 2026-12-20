import math

import pytest
from helpers import rec

from cart.analysis.stats import cdf, gain_map, load, mean_ci, recovery_by_history, time_by
from cart.sim.experiment import write_csv


def test_mean_ci():
    m, h = mean_ci([1.0, 2.0, 3.0])
    assert m == 2.0 and math.isclose(h, 1.96 * 1.0 / math.sqrt(3))
    assert mean_ci([5.0]) == (5.0, 0.0) and math.isnan(mean_ci([])[0])


def test_time_by_groups_and_sorts():
    rs = [rec(loss_rate=0.1, time_ms=600), rec(loss_rate=0.02, time_ms=400), rec(loss_rate=0.1, time_ms=800)]
    p1, p2 = time_by(rs, "loss_rate", burst=0)["cart"]
    assert (p1.x, p1.mean, p1.n) == (0.02, 400, 1) and (p2.x, p2.mean, p2.n) == (0.1, 700, 2)


def test_group_with_no_delivery():
    (p,) = time_by([rec(delivered=False)], "loss_rate")["cart"]
    assert math.isnan(p.mean) and p.delivered == 0.0


def test_only_fake_rows_raises(tmp_path):
    path = tmp_path / "r.csv"
    write_csv(path, [rec(recovery="fake-0.9-40ms"), rec(recovery="fake-0.9-40ms")])
    with pytest.raises(ValueError):
        load(path)
    assert len(load(path, allow_fake=True)) == 2


def test_gain_map_needs_both():
    rs = [rec("cart", 0.1, 0, 600), rec("rs-full", 0.1, 0, 500), rec("cart", 0.05, 0, 400)]
    assert gain_map(rs) == {(0.1, 0.0): 100.0}


def test_cdf_shares():
    rs = [rec(time_ms=300, waited=False), rec(time_ms=900, waited=True), rec(delivered=False, waited=True)]
    times, not_waited, delivered = cdf(rs)["cart"]
    assert times == [300, 900] and math.isclose(not_waited, 1 / 3) and math.isclose(delivered, 2 / 3)


def test_recovery_by_history():
    rs = [
        rec(history=0, source="iot", blocks_tried=4, blocks_recovered=2),
        rec(history=0, source="iot", blocks_tried=0, blocks_recovered=0),
        rec(history=3, source="iot", blocks_tried=2, blocks_recovered=2),
    ]
    assert [(p.x, p.mean) for p in recovery_by_history(rs)["iot"]] == [(0, 0.5), (3, 1.0)]


def test_mean_matches_experiment_summary():
    from cart.fakes import FakeTokenizer
    from cart.sim.experiment import CART, Channel, Message, fake_recovery, run, summary

    msgs = [Message(f"m{i}", " ".join(["word"] * (30 + 7 * i)), source="camel") for i in range(8)]
    chans = [Channel("iid-0.05", 0.05), Channel("iid-0.1", 0.1)]
    rs = list(run([CART], msgs, chans, FakeTokenizer(), fake_recovery(0.9, 40), seeds=range(2)))
    mine = {p.x: p.mean for p in time_by(rs, "loss_rate")["cart"]}
    for row in summary(rs):
        rate = 0.05 if row["channel"] == "iid-0.05" else 0.1
        assert math.isclose(mine[rate], row["mean_ms"])


def test_several_recoveries_for_one_method_are_refused(tmp_path):
    path = tmp_path / "r.csv"
    write_csv(path, [rec(recovery="modernbert-large"), rec(recovery="modernbert-base")])
    with pytest.raises(ValueError):
        load(path)


def test_trace_channels_are_not_synthetic_loss():
    from cart.analysis.stats import synthetic

    rs = [rec(channel="iid-0.1"), rec(channel="sionna-snr3", loss_rate=0.083), rec(channel="trace-a")]
    assert [r.channel for r in synthetic(rs)] == ["iid-0.1"]


def test_gain_cells_with_undelivered_messages_are_flagged():
    from cart.analysis.stats import incomplete_cells

    rs = [rec("cart", 0.1, 0, 600), rec("rs-full", 0.1, 0, 500), rec("rs-full", 0.1, 0, delivered=False),
          rec("cart", 0.05, 0, 400), rec("rs-full", 0.05, 0, 300)]
    assert incomplete_cells(rs) == {(0.1, 0.0)}


def test_recovery_interval_is_wilson():
    (p,) = recovery_by_history([rec(history=8, source="camel", blocks_tried=3, blocks_recovered=3)])["camel"]
    assert p.mean == 1.0 and p.high == 1.0 and math.isclose(p.low, 3 / (3 + 1.96**2))


def test_wilson_interval_contains_the_proportion():
    from cart.analysis.stats import wilson

    for tried in range(1, 300):
        for got in (0, tried // 2, tried):
            low, high = wilson(got, tried)
            assert low <= got / tried <= high, (got, tried, low, high)


def test_pair_gain():
    from cart.analysis.stats import pair_gain

    rs = [rec("cart-fec", 0.1, 0, 500), rec("rs-full", 0.1, 0, 540), rec("rs-full", 0.05, 0, 400)]
    assert pair_gain(rs, "cart-fec", "rs-full") == {(0.1, 0.0): -40.0}


def test_paired_diff_drops_unpaired():
    from cart.analysis.stats import paired_diff

    rs = [rec("cart-fec", time_ms=500, message="m1"), rec("rs-full", time_ms=520, message="m1"),
          rec("cart-fec", time_ms=600, message="m2"), rec("rs-full", delivered=False, message="m2"),
          rec("cart-fec", time_ms=400, message="m3"), rec("rs-full", time_ms=380, message="m3")]
    mean, half, n, dropped = paired_diff(rs, "cart-fec", "rs-full")
    assert (mean, n, dropped) == (0.0, 2, 1) and half > 0


def test_paired_diff_counts_one_sided_and_refuses_duplicates():
    from cart.analysis.stats import paired_diff

    rs = [rec("cart-fec", time_ms=500, message="m1"), rec("rs-full", time_ms=520, message="m1"),
          rec("cart-fec", time_ms=600, message="m2")]
    assert paired_diff(rs, "cart-fec", "rs-full")[2:] == (1, 1)
    dup = rs + [rec("cart-fec", time_ms=700, message="m1", rtt_ms=900.0)]
    with pytest.raises(ValueError):
        paired_diff(dup, "cart-fec", "rs-full")  # rtt not fixed: two rows for one (message, seed)
