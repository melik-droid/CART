"""Deney 7: what the Sionna loss lists look like. Plot and burst table.

    python 2_listeler.py            (needs numpy and matplotlib)
"""
import csv
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from cart.sim.satellite import load_trace, read_header  # noqa: E402

HERE = Path(__file__).parent
LISTS = HERE.parents[2] / "data" / "sionna"
GEO_DL = (-10.5, -2.2)  # 3GPP TR 36.763 17.0.0, 6.2.2.1: downlink C/N of the GEO cases

print(f"{'list':34} {'loss':>6} {'burst':>6} {'if indep.':>9} {'P(l|l)':>7} {'longest':>7}  loss of terminals, 10/50/90 %")
for path in sorted(LISTS.glob("*.txt"), key=lambda p: (p.stem.rsplit("_", 1)[0], float(read_header(p)["snr_db"]))):
    x = np.array(load_trace(path)[0].trace).reshape(-1, int(read_header(path)["slots_per_terminal"]))
    runs = [len(r) for row in x for r in "".join(map(str, row)).split("0") if r]
    again = x[:, 1:][x[:, :-1] == 1].mean()
    each = np.percentile(x.mean(1), [10, 50, 90])
    print(f"{path.stem:34} {x.mean():6.1%} {np.mean(runs):6.2f} {1 / (1 - x.mean()):9.2f} {again:7.1%} {max(runs):7d}"
          f"  {each[0]:.1%} / {each[1]:.1%} / {each[2]:.1%}")

INK, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
SERIES = [("rural", "3", "Open field, walking (3 km/h)", "#257de0", "o"),
          ("rural", "50", "Open field, car (50 km/h)", "#f47230", "s"),
          ("urban-nlos", "3", "City, satellite blocked (3 km/h)", "#00b894", "^")]
rows = list(csv.DictReader(open(HERE / "sonuc_1.csv")))
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9.5, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED})
fig, axes = plt.subplots(1, 2, figsize=(10, 4.3), sharey=True, facecolor=SURFACE)
for ax, profile, title in ((axes[0], "fast", "Fast link: 26 kbps, no repetition"),
                           (axes[1], "robust", "Robust link: 10 kbps, sent 4 times")):
    ax.set_facecolor(SURFACE)
    ax.axvspan(*GEO_DL, color="#efeeea", lw=0)
    for place, kmh, label, color, marker in SERIES:
        p = [(float(r["snr_db"]), float(r["loss"])) for r in rows if (r["place"], r["kmh"], r["profile"]) == (place, kmh, profile)]
        if p:
            ax.plot(*zip(*p), color=color, marker=marker, lw=2, ms=7, mec=SURFACE, mew=1.5, label=label, zorder=3)
    p = [(float(r["snr_db"]), float(r["loss"])) for r in rows if r["place"] == "steady" and r["profile"] == profile and float(r["loss"]) > 0.002]
    ax.plot(*zip(*p), color=MUTED, lw=1.5, ls=(0, (4, 3)), label="No fading (reference)", zorder=2)
    ax.set_title(title, loc="left", fontsize=10.5, fontweight="bold")
    ax.set_yscale("log")
    ax.set_ylim(0.01, 1)
    ax.set_yticks([0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1], ["1%", "2%", "5%", "10%", "20%", "50%", "100%"])
    ax.minorticks_off()
    ax.set_xlim(-12, 19)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(length=0)
    ax.set_xlabel("Average received signal level, SNR per transmission (dB)")
    ax.text(-10.3, 0.0108, "3GPP\nGEO\nrange", ha="left", va="bottom", color=MUTED, fontsize=8.5)
axes[0].set_ylabel("Lost frames (85 bytes)")
axes[0].legend(frameon=False, fontsize=8.5, loc="lower left", bbox_to_anchor=(0, 1.1), ncols=4)
fig.savefig(HERE / "kayip_sinyal.png", dpi=170, bbox_inches="tight", facecolor=SURFACE)
