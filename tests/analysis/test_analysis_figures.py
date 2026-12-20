import pytest
from helpers import rec

pytest.importorskip("matplotlib")

from cart.analysis.figures import FIGURES, make_all, pick_main  # noqa: E402


def records(rtts=(300.0, 600.0), methods=(("cart", 500.0), ("rs-full", 450.0), ("cart-fec", 440.0))):
    rs = []
    for method, base in methods:
        for loss in (0.0, 0.05, 0.1):
            for k in range(3):
                rs.append(rec(method, loss, 0.0, base + 1000 * loss + 10 * k, waited=k == 2))
        for k in range(3):
            rs.append(rec(method, 0.1, 3.0, base + 200 + 10 * k, waited=k > 0))
        for rtt in rtts:
            if rtt != 600.0:
                rs.append(rec(method, 0.1, 0.0, base + rtt / 2, rtt_ms=rtt))
    for h in range(4):
        for src in ("camel", "iot"):
            rs.append(rec(methods[-1][0], 0.1, 0.0, 520.0, history=h, source=src, blocks_tried=3, blocks_recovered=min(3, 1 + h)))
    return rs


def test_make_all_writes_files(tmp_path):
    result = make_all(records(), tmp_path)
    assert all(v is None for v in result.values()), result
    for name, _ in FIGURES:
        assert (tmp_path / f"{name}.pdf").exists() and (tmp_path / f"{name}.png").exists()


def test_missing_axis_skips_figure(tmp_path):
    result = make_all(records(rtts=(600.0,)), tmp_path)
    assert result["3_time_vs_rtt"] and result["1_time_vs_loss"] is None
    assert not (tmp_path / "3_time_vs_rtt.png").exists()


def test_main_falls_back_to_cart():
    assert pick_main([rec("cart")]) == "cart" and pick_main([rec("cart-fec"), rec("cart")]) == "cart-fec"
    assert pick_main([rec("rs-full")]) is None


def test_pairs_with_missing_half(tmp_path):
    result = make_all(records(methods=(("cart-fec", 440.0), ("rs-full", 450.0))), tmp_path)
    assert result["8_pairs_time_vs_loss"] is None and result["9_pairs_gain_map"] is None
    only_rival = make_all(records(methods=(("rs-full", 450.0),)), tmp_path / "x")
    assert only_rival["8_pairs_time_vs_loss"] and only_rival["9_pairs_gain_map"]


def test_pair_panels_keep_every_pair_with_a_note():
    from cart.analysis.figures import pair_panels

    rs = [rec("cart-fec"), rec("rs-full"), rec("rs-2"), rec("cart-fec-equal")]
    assert pair_panels(rs) == [
        ("cart-fec", "rs-full", None),
        ("cart-fec-2", "rs-2", "cart-fec-2 veride yok"),
        ("cart-fec-equal", "rs-equal", "rs-equal veride yok"),
    ]
    assert pair_panels([rec("tcp-full")]) == []


def test_source_filter(tmp_path):
    rs = records()
    iot = [r for r in rs if r.source == "iot"]
    assert iot  # records() has iot rows only in the history part
    result = make_all(rs, tmp_path, sources=["iot"])
    assert result["1_time_vs_loss"]  # no iot rows at several losses: skipped, not drawn from camel rows
