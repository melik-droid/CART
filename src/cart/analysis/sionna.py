"""Numbers and the figure for runs over the Sionna loss lists (channels named sionna-*, DENEY_6).

    uv run --with matplotlib python -m cart.analysis.sionna rows.csv[.gz] out.png [--lang en] [--source agent,free,support]

The figure shows the robust link only: times of the two links must not be averaged.
"""
from __future__ import annotations

import argparse
import gzip
import random
import re
import shutil
import statistics
import tempfile
from collections.abc import Callable, Hashable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from ..sim.experiment import Record, read_csv
from .stats import mean_ci

FRAMES, SLOTS_PER_TERMINAL = 40_000, 500  # of every list in data/sionna: 80 users, one after the other


@dataclass(frozen=True)
class SionnaChannel:
    link: str
    place: str
    kmh: int
    snr_db: int


def parse_channel(name: str) -> SionnaChannel:
    m = re.fullmatch(r"sionna-([a-z]+)_([a-z-]+)_(\d+)kmh_([+-]\d+)dB", name)
    if m is None:
        raise ValueError(f"not a Sionna channel: {name}")
    return SionnaChannel(m[1], m[2], int(m[3]), int(m[4]))


def start_terminal(message: str, seed: int) -> int:
    """The simulated user whose losses the data frames of this trial start in.

    run_one draws the start from the message and the seed. Trials that start in the same user
    share its fading, so they are not independent. A trial may run on into the next user, and
    the answers use another place in the list; both are ignored here.
    """
    start = random.Random(f"{seed}/{message}").getrandbits(63) % FRAMES  # as in Channel.loss
    return start // SLOTS_PER_TERMINAL


@dataclass(frozen=True)
class Diff:
    mean: float
    low: float  # 95% cluster bootstrap interval
    high: float
    n: int  # pairs used
    dropped: int  # pairs without a value because one side did not deliver


def cluster_diff(
    records: Iterable[Record], method: str, rival: str, cluster: Callable[[Record], Hashable],
    value: Callable[[Record], float] | None = None, draws: int = 2000,
) -> Diff:
    """Mean of (method - rival) over the same message and seed; whole clusters are resampled.

    Without `value` the times are compared, over pairs that both sides delivered.
    """
    sides: dict[str, dict[tuple[str, int], Record]] = {method: {}, rival: {}}
    for r in records:
        if r.method in sides:
            key = (r.message, r.seed)
            if key in sides[r.method]:
                raise ValueError(f"two {r.method} rows for {key}: select one channel first")
            sides[r.method][key] = r
    a, b = sides[method], sides[rival]
    if a.keys() != b.keys():
        raise ValueError(f"{method} and {rival} were not run on the same trials")
    groups: dict[Hashable, list[float]] = {}
    dropped = 0
    for key, x in a.items():
        y = b[key]
        if value is None and not (x.delivered and y.delivered):
            dropped += 1
            continue
        diff = x.time_ms - y.time_ms if value is None else value(x) - value(y)
        groups.setdefault(cluster(x), []).append(diff)
    sums = [(sum(g), len(g)) for g in groups.values()]
    n = sum(c for _, c in sums)
    rng = random.Random(0)
    means = []
    for _ in range(draws):
        drawn = rng.choices(sums, k=len(sums))
        means.append(sum(s for s, _ in drawn) / sum(c for _, c in drawn))
    means.sort()
    return Diff(sum(s for s, _ in sums) / n, means[int(0.025 * draws)], means[int(0.975 * draws) - 1], n, dropped)


def read_rows(path: str | Path) -> list[Record]:
    """read_csv, also for .gz."""
    if not str(path).endswith(".gz"):
        return read_csv(path)
    with tempfile.TemporaryDirectory() as folder:
        plain = Path(folder) / "rows.csv"
        with gzip.open(path) as src, open(plain, "wb") as dst:
            shutil.copyfileobj(src, dst)
        return read_csv(plain)


LINES = {  # method: line, marker, fill. Told apart without colour, for the report
    "tcp-full": (":", "x", "black"),
    "rs-full": ("--", "s", "white"),
    "cart-fec": ("-", "o", "black"),
    "rs-2": ("--", "^", "white"),
    "cart-fec-2": ("-", "^", "0.6"),
}
TEXT = {
    "tr": {"rural": "Açık arazi, 3 km/sa", "urban-nlos": "Şehir, 3 km/sa", "x": "Sinyal seviyesi, SNR (dB)",
           "time": "Ortalama süre (ms)", "waited": "Bekleyen mesaj (%)",
           "tcp-full": "TCP tarzı", "rs-full": "FEC, ~1 yedek", "cart-fec": "CART + FEC, ~1 yedek",
           "rs-2": "FEC, 2 yedek", "cart-fec-2": "CART + FEC, 2 yedek"},
    "en": {"rural": "Open field, 3 km/h", "urban-nlos": "City, 3 km/h", "x": "Mean SNR of one transmission (dB)",
           "time": "Mean completion time (ms)", "waited": "Messages that waited (%)",
           "tcp-full": "Retransmission only", "rs-full": "FEC, about 1 parity", "cart-fec": "CART+FEC, about 1 parity",
           "rs-2": "FEC, 2 parity", "cart-fec-2": "CART+FEC, 2 parity"},
}


def figure(records: Sequence[Record], path: str | Path, lang: str = "tr") -> None:
    """Time (of delivered messages) and share that waited against the signal level, robust link."""
    groups: dict[tuple[str, str, int], list[Record]] = {}
    for r in records:
        if r.channel.startswith("sionna-") and (c := parse_channel(r.channel)).link == "robust":
            groups.setdefault((c.place, r.method, c.snr_db), []).append(r)
    if not groups:
        raise ValueError("no rows of the robust Sionna lists")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    values = {
        "time": lambda g: mean_ci([r.time_ms for r in g if r.delivered])[0],
        "waited": lambda g: 100 * statistics.mean(r.waited for r in g),
    }
    text, places = TEXT[lang], sorted({p for p, _, _ in groups})
    style = {"font.family": "serif", "font.serif": ["Times New Roman", "STIXGeneral"], "font.size": 9,
             "pdf.fonttype": 42, "axes.linewidth": 0.6, "xtick.direction": "in", "ytick.direction": "in"}
    with plt.rc_context(style):
        fig, axes = plt.subplots(2, len(places), figsize=(3.55 * len(places), 4.2), sharex="col", sharey="row", squeeze=False)
        for col, place in enumerate(places):
            for row, (what, value) in enumerate(values.items()):
                ax = axes[row][col]
                for method, (line, marker, fill) in LINES.items():
                    snrs = sorted(s for p, m, s in groups if (p, m) == (place, method))
                    if snrs:
                        ax.plot(snrs, [value(groups[place, method, s]) for s in snrs], color="black", ls=line,
                                marker=marker, mfc=fill, mec="black", lw=0.9, ms=4.5, mew=0.7, label=text[method])
                ax.tick_params(top=True, right=True, width=0.6, length=3)
                if what == "time":
                    ax.set_yscale("log")
                    ax.set_yticks([500, 1000, 2000, 5000], ["500", "1000", "2000", "5000"])
                    ax.minorticks_off()
                else:
                    ax.set_ylim(bottom=0)
                if col == 0:
                    ax.set_ylabel(text[what])
            axes[0][col].set_title(text[place], fontsize=9)
            axes[-1][col].set_xlabel(text["x"])
        axes[0][-1].legend(fontsize=7.5, frameon=False, handlelength=3)
        fig.tight_layout()
        fig.savefig(path, dpi=200, bbox_inches="tight")
        plt.close(fig)


def main(argv: Sequence[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m cart.analysis.sionna")
    p.add_argument("csv")
    p.add_argument("out")
    p.add_argument("--lang", choices=sorted(TEXT), default="tr")
    p.add_argument("--source", help="comma separated message sources to keep, e.g. agent,free,support")
    a = p.parse_args(argv)
    keep = set(a.source.split(",")) if a.source else None
    figure([r for r in read_rows(a.csv) if keep is None or r.source in keep], a.out, a.lang)


if __name__ == "__main__":
    main()
