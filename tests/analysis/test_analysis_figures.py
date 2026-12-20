import pytest
from helpers import rec

pytest.importorskip("matplotlib")

from cart.analysis.figures import FIGURES, make_all  # noqa: E402


def records(rtts=(300.0, 600.0)):
    rs = []
    for method, base in (("cart", 500.0), ("rs-full", 450.0)):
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
            rs.append(rec("cart", 0.1, 0.0, 520.0, history=h, source=src, blocks_tried=3, blocks_recovered=min(3, 1 + h)))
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
