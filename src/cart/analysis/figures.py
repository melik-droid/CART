"""The seven B7 figures from one command.

    uv run --with matplotlib python -m cart.analysis.figures results.csv out/ [--methods a,b] [--allow-fake] [--loss 0.1]

Each figure is written as PDF (report) and PNG (slides). A figure whose conditions are not in
the data is skipped and the reason is printed. Rows from a fake LM are refused unless
--allow-fake is given; their figures say "SAHTE LM" in the title.
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Sequence
from pathlib import Path

from ..sim.experiment import Record
from . import stats

CART = "cart"
MAIN = "cart-fec"  # the project's main method since 20 Dec 2026
# Each CART + FEC method next to the rival with the same parity budget.
PAIRS = (("cart-fec", "rs-full"), ("cart-fec-2", "rs-2"), ("cart-fec-equal", "rs-equal"))
WAIT_MS = 600.0  # one retransmission round trip on the satellite link
CDF_CONDITIONS = ((0.1, 0.0), (0.1, 3.0))
_PALETTE = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf"]


def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def _main_link(records: Sequence[Record]) -> dict:
    """The most common link settings, held fixed where a figure varies something else."""
    return {
        f: Counter(getattr(r, f) for r in records).most_common(1)[0][0] for f in ("rtt_ms", "rate_bps", "frame_bytes")
    }


def pick_main(records: Sequence[Record], wanted: str = MAIN) -> str | None:
    """The method drawn in bold and used by the gain map and the history figure."""
    present = {r.method for r in records}
    return next((m for m in (wanted, CART) if m in present), None)


_MAIN = [MAIN]  # set by make_all; read by _style


def _style(methods: Sequence[str]) -> dict[str, dict]:
    main = _MAIN[0]
    others = sorted(m for m in methods if m != main)
    out = {m: {"color": _PALETTE[i % len(_PALETTE)], "linewidth": 1.4} for i, m in enumerate(others)}
    out[main] = {"color": "black", "linewidth": 2.6}
    return out


def _title(ax, text: str, fake: bool) -> None:
    ax.set_title(("SAHTE LM - " if fake else "") + text)


def _save(fig, out: Path, name: str) -> None:
    for ext in ("pdf", "png"):
        fig.savefig(out / f"{name}.{ext}", dpi=150, bbox_inches="tight")
    _plt().close(fig)


def _lines(ax, series: dict[str, list[stats.Point]], scale: float = 1.0) -> None:
    style = _style(list(series))
    for method in sorted(series, key=lambda m: (m != _MAIN[0], m)):
        pts = [p for p in series[method] if p.mean == p.mean]  # skip nan
        if pts:
            ax.errorbar([p.x * scale for p in pts], [p.mean for p in pts],
                        yerr=[[p.mean - p.low for p in pts], [p.high - p.mean for p in pts]],
                        label=method, marker="o", capsize=3, **style[method])
            for p in pts:
                if p.delivered < 1:  # the mean covers only the delivered messages
                    ax.annotate(f"teslim %{p.delivered * 100:.0f}", (p.x * scale, p.mean), fontsize=6,
                                xytext=(3, 3), textcoords="offset points", color=style[method]["color"])
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)


def _need(values, count: int, what: str) -> str | None:
    return None if len(set(values)) >= count else f"needs at least {count} values of {what}"


def fig_time_vs_loss(records, out, fake, loss):
    link = _main_link(records)
    sel = stats.select(records, burst=0.0, **link)
    if why := _need((r.loss_rate for r in sel), 2, "loss_rate at burst 0"):
        return why
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6, 4))
    _lines(ax, stats.time_by(sel, "loss_rate"), scale=100)
    ax.set_xlabel("Kayıp oranı (%)")
    ax.set_ylabel("Ortalama tamamlanma süresi (ms)")
    _title(ax, f"Süre - kayıp (RTT {link['rtt_ms']:g} ms)", fake)
    _save(fig, out, "1_time_vs_loss")


def fig_time_vs_burst(records, out, fake, loss):
    link = _main_link(records)
    sel = stats.select(records, loss_rate=loss, **link)
    if why := _need((r.burst for r in sel), 2, f"burst at loss {loss}"):
        return why
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6, 4))
    _lines(ax, stats.time_by(sel, "burst"))
    ax.set_xlabel("Ortalama burst uzunluğu (0: bağımsız kayıp)")
    ax.set_ylabel("Ortalama tamamlanma süresi (ms)")
    _title(ax, f"Süre - burst (kayıp %{loss * 100:g})", fake)
    _save(fig, out, "2_time_vs_burst")


def fig_time_vs_rtt(records, out, fake, loss):
    link = _main_link(records)
    sel = stats.select(records, loss_rate=loss, burst=0.0, rate_bps=link["rate_bps"], frame_bytes=link["frame_bytes"])
    if why := _need((r.rtt_ms for r in sel), 2, f"rtt_ms at loss {loss}, burst 0"):
        return why
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6, 4))
    _lines(ax, stats.time_by(sel, "rtt_ms"))
    ax.set_xlabel("RTT (ms)")
    ax.set_ylabel("Ortalama tamamlanma süresi (ms)")
    _title(ax, f"Süre - RTT (kayıp %{loss * 100:g})", fake)
    _save(fig, out, "3_time_vs_rtt")


def fig_cost_vs_loss(records, out, fake, loss):
    link = _main_link(records)
    sel = stats.select(records, burst=0.0, **link)
    if why := _need((r.loss_rate for r in sel), 2, "loss_rate at burst 0"):
        return why
    plt = _plt()
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4))
    _lines(a, stats.cost_by(sel, "loss_rate", "frames"), scale=100)
    _lines(b, stats.cost_by(sel, "loss_rate", "bytes"), scale=100)
    a.set_ylabel("Çerçeve / mesaj (ACK ve NACK dahil)")
    b.set_ylabel("Byte / mesaj (veri ve kontrol)")
    for ax in (a, b):
        ax.set_xlabel("Kayıp oranı (%)")
    _title(a, "Maliyet - kayıp", fake)
    _save(fig, out, "4_cost_vs_loss")


def fig_cdf(records, out, fake, loss):
    link = _main_link(records)
    conds = [(lr, bu) for lr, bu in CDF_CONDITIONS if stats.select(records, loss_rate=lr, burst=bu, **link)]
    if not conds:
        return f"no rows for {CDF_CONDITIONS}"
    plt = _plt()
    fig, axes = plt.subplots(1, len(conds), figsize=(6 * len(conds), 4), squeeze=False)
    for ax, (lr, bu) in zip(axes[0], conds):
        data = stats.cdf(records, loss_rate=lr, burst=bu, **link)
        style = _style(list(data))
        for method in sorted(data, key=lambda m: (m != _MAIN[0], m)):
            times, not_waited, delivered = data[method]
            n = len(times) / delivered if delivered else 0
            ys = [(i + 1) / n for i in range(len(times))] if n else []
            ax.step(times, ys, where="post", label=f"{method} (beklemeden %{not_waited * 100:.0f})", **style[method])
        ax.axvline(WAIT_MS, color="grey", linestyle="--", linewidth=1)
        ax.set_xlabel("Tamamlanma süresi (ms)")
        ax.set_ylabel("Tamamlanan mesaj oranı")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7)
        _title(ax, f"Süre dağılımı (kayıp %{lr * 100:g}, burst {bu:g})", fake)
    _save(fig, out, "5_cdf")


def fig_gain_map(records, out, fake, loss):
    link = _main_link(records)
    main = _MAIN[0]
    rivals = [m for m in {r.method for r in records} if m != main and not m.startswith(CART)]
    cells = stats.gain_map(records, main, rivals, **link)
    partial = stats.incomplete_cells(records, main, rivals, **link)
    if not cells:
        return f"no (loss, burst) cell with both {main} and a rival"
    plt = _plt()
    losses = sorted({c[0] for c in cells})
    bursts = sorted({c[1] for c in cells})
    grid = [[cells.get((lr, bu), float("nan")) for lr in losses] for bu in bursts]
    top = max(abs(v) for v in cells.values()) or 1.0
    fig, ax = plt.subplots(figsize=(1.4 * len(losses) + 3, 1.0 * len(bursts) + 2))
    im = ax.imshow(grid, cmap="RdYlGn_r", vmin=-top, vmax=top, aspect="auto")
    for i, bu in enumerate(bursts):
        for j, lr in enumerate(losses):
            if (lr, bu) in cells:
                mark = "*" if (lr, bu) in partial else ""
                ax.text(j, i, f"{cells[(lr, bu)]:+.0f}{mark}", ha="center", va="center", fontsize=9)
    ax.set_xticks(range(len(losses)), [f"%{lr * 100:g}" for lr in losses])
    ax.set_yticks(range(len(bursts)), [f"{bu:g}" for bu in bursts])
    ax.set_xlabel("Kayıp oranı")
    ax.set_ylabel("Ortalama burst (0: bağımsız)")
    fig.colorbar(im, ax=ax, label=f"{main} - en iyi rakip (ms); negatif: {main} hızlı; *: teslim edilmeyen mesaj var")
    _title(ax, f"Kazanç haritası ({main})", fake)
    _save(fig, out, "6_gain_map")


def fig_recovery_vs_history(records, out, fake, loss):
    main = _MAIN[0]
    series = stats.recovery_by_history(records, main)
    if not series:
        return f"no {main} rows with blocks_tried > 0"
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6, 4))
    for i, source in enumerate(sorted(series)):
        pts = series[source]
        ax.errorbar([p.x for p in pts], [p.mean for p in pts],
                    yerr=[[p.mean - p.low for p in pts], [p.high - p.mean for p in pts]],
                    label=source, marker="o", capsize=3, color=_PALETTE[i])
    ax.set_xlabel("Geçmiş mesaj sayısı")
    ax.set_ylabel("Kurtarılan blok oranı")
    ax.set_ylim(0, 1.05)
    ax.grid(alpha=0.3)
    ax.legend()
    _title(ax, f"Kurtarma - geçmiş ({main})", fake)
    _save(fig, out, "7_recovery_vs_history")


def pair_panels(records) -> list[tuple[str, str, str | None]]:
    """Every pair with at least one half in the data, and why its panel is empty (None if not)."""
    present = {r.method for r in records}
    out = []
    for m, r in PAIRS:
        if m in present or r in present:
            missing = [x for x in (m, r) if x not in present]
            out.append((m, r, f"{missing[0]} veride yok" if missing else None))
    return out


def _empty_panel(ax, note: str) -> None:
    ax.text(0.5, 0.5, note, ha="center", va="center", transform=ax.transAxes, fontsize=10, color="grey")
    ax.set_xticks([])
    ax.set_yticks([])


def fig_pairs_time_vs_loss(records, out, fake, loss):
    link = _main_link(records)
    sel = stats.select(records, burst=0.0, **link)
    panels = pair_panels(sel)
    if not any(note is None for _, _, note in panels):
        return "no CART + FEC method together with its rival"
    if why := _need((r.loss_rate for r in sel), 2, "loss_rate at burst 0"):
        return why
    plt = _plt()
    series = stats.time_by(sel, "loss_rate")
    fig, axes = plt.subplots(1, len(panels), figsize=(5.5 * len(panels), 4), squeeze=False, sharey=True)
    for ax, (m, r, note) in zip(axes[0], panels):
        _title(ax, f"{m} ve {r}", fake)
        if note:
            _empty_panel(ax, note)
            continue
        _lines(ax, {k: v for k, v in series.items() if k in (m, r)}, scale=100)
        ax.set_xlabel("Kayıp oranı (%)")
    axes[0][0].set_ylabel("Ortalama tamamlanma süresi (ms)")
    _save(fig, out, "8_pairs_time_vs_loss")


def fig_pairs_gain_map(records, out, fake, loss):
    link = _main_link(records)
    panels = [(m, r, note, {} if note else stats.pair_gain(records, m, r, **link)) for m, r, note in pair_panels(records)]
    filled = [cells for *_, cells in panels if cells]
    if not filled:
        return "no cell with a CART + FEC method and its rival"
    plt = _plt()
    top = max(abs(v) for cells in filled for v in cells.values()) or 1.0
    fig, axes = plt.subplots(1, len(panels), figsize=(4.5 * len(panels) + 1, 3.5), squeeze=False)
    im = None
    for ax, (m, r, note, cells) in zip(axes[0], panels):
        _title(ax, f"{m} - {r}", fake)
        if not cells:
            _empty_panel(ax, note or "ortak hücre yok")
            continue
        losses = sorted({c[0] for c in cells})
        bursts = sorted({c[1] for c in cells})
        grid = [[cells.get((lr, bu), float("nan")) for lr in losses] for bu in bursts]
        im = ax.imshow(grid, cmap="RdYlGn_r", vmin=-top, vmax=top, aspect="auto")
        for i, bu in enumerate(bursts):
            for j, lr in enumerate(losses):
                if (lr, bu) in cells:
                    ax.text(j, i, f"{cells[(lr, bu)]:+.0f}", ha="center", va="center", fontsize=8)
        ax.set_xticks(range(len(losses)), [f"%{lr * 100:g}" for lr in losses])
        ax.set_yticks(range(len(bursts)), [f"{bu:g}" for bu in bursts])
        ax.set_xlabel("Kayıp oranı")
    axes[0][0].set_ylabel("Ortalama burst (0: bağımsız)")
    fig.colorbar(im, ax=list(axes[0]), label="ms; negatif: CART + FEC hızlı")
    _save(fig, out, "9_pairs_gain_map")


FIGURES: list[tuple[str, Callable]] = [
    ("1_time_vs_loss", fig_time_vs_loss),
    ("2_time_vs_burst", fig_time_vs_burst),
    ("3_time_vs_rtt", fig_time_vs_rtt),
    ("4_cost_vs_loss", fig_cost_vs_loss),
    ("5_cdf", fig_cdf),
    ("6_gain_map", fig_gain_map),
    ("7_recovery_vs_history", fig_recovery_vs_history),
    ("8_pairs_time_vs_loss", fig_pairs_time_vs_loss),
    ("9_pairs_gain_map", fig_pairs_gain_map),
]


def make_all(
    records: Sequence[Record], out_dir, methods: Sequence[str] | None = None, fake: bool = False,
    loss: float = 0.1, main: str = MAIN, sources: Sequence[str] | None = None,
) -> dict[str, str | None]:
    """Draw every figure; returns name -> None if written, or the reason it was skipped."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stats.check_single_recovery(records)
    if methods:
        records = [r for r in records if r.method in methods]
    if sources:
        records = [r for r in records if r.source in sources]
    # Trace channels (A6) would pass for independent loss in every loss-axis figure.
    records = stats.synthetic(records)
    chosen = pick_main(records, main)
    _MAIN[0] = chosen or main
    results = {}
    for name, draw in FIGURES:
        if chosen is None and name in ("6_gain_map", "7_recovery_vs_history"):
            results[name] = f"neither {main} nor {CART} in the data"
        else:
            results[name] = draw(records, out, fake, loss)
    return results


def main(argv: Sequence[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m cart.analysis.figures")
    p.add_argument("csv")
    p.add_argument("out_dir")
    p.add_argument("--methods", help="comma separated, e.g. cart,tcp-full,rs-full,rs-equal")
    p.add_argument("--allow-fake", action="store_true", help="use rows from a fake LM (development only)")
    p.add_argument("--loss", type=float, default=0.1, help="loss rate held fixed in the burst and RTT figures")
    p.add_argument("--source", help="comma separated message sources to keep, e.g. camel,iot")
    p.add_argument("--main", default=MAIN, help="method drawn in bold and used by the gain map (falls back to cart)")
    a = p.parse_args(argv)
    try:
        records = stats.load(a.csv, a.allow_fake)
    except ValueError as e:
        raise SystemExit(str(e)) from e
    methods = a.methods.split(",") if a.methods else None
    for name, why in make_all(records, a.out_dir, methods, stats.is_fake(records), a.loss, a.main,
                              a.source.split(",") if a.source else None).items():
        print(f"{name}: {'written' if why is None else 'skipped, ' + why}")
    for m, r, note in pair_panels(stats.synthetic(records)):
        if note:
            print(f"  eşleşme {m} / {r}: panel boş, {note}")


if __name__ == "__main__":
    main()
