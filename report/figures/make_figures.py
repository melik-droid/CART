"""Figures of the report. From the repository root, with matplotlib installed:

    PYTHONPATH=src python report/figures/make_figures.py

loss_vs_snr.pdf  measured: frame loss of the Sionna lists (docs/deneyler/deney_7/sonuc_1.csv)
timeline.pdf     the real protocol code in the simulator, for one message with two chosen losses.
                 Only the recovery time is assumed (RECOVERY_MS), and recovery is made to succeed.
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cart.baselines.hybrid import HybridFormat
from cart.baselines.methods import CART_FEC, RS_FULL, TCP_FULL
from cart.core.events import Deliver, Timing
from cart.core.packet import ControlPacket, decode, decode_tokens
from cart.fakes import FakeTokenizer
from cart.interface import Result
from cart.sim.clock import Simulator
from cart.sim.link import Link
from cart.sim.loss import NoLoss, TraceLoss
from cart.sim.satellite import ROBUST
from cart.sim.session import SimHost, connect

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
DARK, LIGHT = "0.35", "0.85"  # greys; otherwise black and white, like the text
END_MS = 1700
RECOVERY_MS = 40.0
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "STIXGeneral"], "font.size": 9,
                     "mathtext.fontset": "stix", "pdf.fonttype": 42, "axes.linewidth": 0.6, "hatch.linewidth": 0.5,
                     "xtick.direction": "in", "ytick.direction": "in"})


def loss_vs_snr() -> None:
    geo = (-10.5, -2.2)  # 3GPP TR 36.763 17.0.0, 6.2.2.1: downlink C/N of the GEO cases
    series = [("rural", "3", "Open field, 3 km/h", "-", "o", "black"),
              ("rural", "50", "Open field, 50 km/h", "--", "s", "white"),
              ("urban-nlos", "3", "City, 3 km/h", "-.", "^", "0.6")]
    rows = list(csv.DictReader(open(ROOT / "docs/deneyler/deney_7/sonuc_1.csv")))
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.5), sharey=True)
    for ax, profile, title in ((axes[0], "fast", "(a) Fast link: 26 kbps, no repetition"),
                               (axes[1], "robust", "(b) Robust link: 10 kbps, 4 repetitions")):
        ax.axvspan(*geo, color="0.92", lw=0)
        ax.text(geo[0] + 0.3, 0.0115, "3GPP\nGEO", va="bottom", fontsize=8)
        for place, kmh, label, line, marker, fill in series:
            p = [(float(r["snr_db"]), float(r["loss"])) for r in rows
                 if (r["place"], r["kmh"], r["profile"]) == (place, kmh, profile)]
            if p:
                ax.plot(*zip(*p), color="black", ls=line, marker=marker, lw=0.9, ms=4.5, mfc=fill, mec="black",
                        mew=0.7, label=label, zorder=3)
        p = [(float(r["snr_db"]), float(r["loss"])) for r in rows
             if r["place"] == "steady" and r["profile"] == profile and float(r["loss"]) > 0.002]
        ax.plot(*zip(*p), color=DARK, lw=0.9, ls=":", label="No fading", zorder=2)
        ax.set_title(title, fontsize=9)
        ax.set_yscale("log")
        ax.set_ylim(0.01, 1)
        ax.set_yticks([0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1], ["1%", "2%", "5%", "10%", "20%", "50%", "100%"])
        ax.minorticks_off()
        ax.set_xlim(-12, 19)
        ax.tick_params(top=True, right=True, width=0.6, length=3)
        ax.set_xlabel("Mean SNR of one transmission (dB)")
    axes[0].set_ylabel("Lost frames")
    # The driving user is only in (a), so its legend names every line; (b) has room for it.
    axes[1].legend(*axes[0].get_legend_handles_labels(), loc="upper right", fontsize=8, frameon=False, handlelength=3)
    fig.tight_layout(w_pad=1.5)
    fig.savefig(HERE / "loss_vs_snr.pdf", bbox_inches="tight")


class KnownAnswer:
    """Recovery that finds the lost packets after RECOVERY_MS: the figure shows timing, not skill."""

    def __init__(self, message: str) -> None:
        self.packets = [decode(p) for p in HybridFormat().packetize(0, FakeTokenizer().tokenize_message(message))]

    def solve(self, equations, history):
        return {d: Result(decode_tokens(self.packets[d].body), RECOVERY_MS, 1.0) for d in equations.lost_packets}


def trial(method, message, lost_slots):
    """(events, delivery time); an event is (kind, sent from, left at, arrives at or None)."""
    events = []
    plain_send = Link.send

    def send(self, data):
        before = self.stats.frames_lost
        done = plain_send(self, data)
        packet = decode(data)
        if isinstance(packet, ControlPacket):
            kind = packet.type.name
        else:
            h = packet.header
            kind = "parity" if h.packet_no >= count - h.parity_packets else "data"
        arrives = done + self.config.rtt_ms / 2 if self.stats.frames_lost == before else None
        events.append((kind, names[id(self)], done - self.config.frame_ms, done, arrives))
        return done

    link = ROBUST.link
    timing = Timing(rtt_ms=link.rtt_ms, frame_ms=link.frame_ms)
    sim, tokenizer = Simulator(), FakeTokenizer()
    a, b = (SimHost(sim, method.endpoint(tokenizer, timing), KnownAnswer(message)) for _ in range(2))
    connect(sim, a, b, link, TraceLoss([i in lost_slots for i in range(1000)]), NoLoss())
    names = {id(a.link): "A", id(b.link): "B"}
    probe = method.endpoint(tokenizer, timing)
    count = len(probe.send(message, 0.0)[1])
    Link.send = send
    try:
        a.send(message)
        sim.run()
    finally:
        Link.send = plain_send
    delivered = [t for t, e in b.events if isinstance(e, Deliver)]
    return events, delivered[0]


def timeline() -> None:
    message = " ".join(f"word{i}" for i in range(150))
    lost = {1, 3}
    fig, axes = plt.subplots(3, 1, figsize=(7.1, 3.5), sharex=True)
    for ax, method, title in zip(axes, (TCP_FULL, RS_FULL, CART_FEC),
                                 ("(a) Retransmission only", "(b) FEC with one parity packet",
                                  "(c) CART+FEC with one parity packet")):
        events, delivered = trial(method, message, lost)
        print(method.name, round(delivered), [(k, w, round(t), r and round(r)) for k, w, _, t, r in events])
        ax.hlines([0, 1], -20, END_MS, color="black", lw=0.6, zorder=1)
        for kind, who, start, left, arrives in events:
            y0, y1 = (1, 0) if who == "A" else (0, 1)
            line = "-" if who == "A" else (0, (4, 2))
            if who == "A":
                ax.add_patch(plt.Rectangle((start, 1), left - start, 0.2, fc=LIGHT if kind == "parity" else "white",
                                           ec="black", lw=0.6, hatch="////" if kind == "parity" else None, zorder=3))
            if arrives is None:
                ax.plot([left, left + 150], [y0, 0.5], color="black", lw=0.7, zorder=2)
                ax.plot(left + 150, 0.5, marker="x", color="black", ms=5, mew=1.1, zorder=4)
            elif arrives < END_MS:
                ax.annotate("", (arrives, y1), (left, y0), zorder=2,
                            arrowprops={"arrowstyle": "-|>", "color": "black", "lw": 0.7, "ls": line, "shrinkA": 0,
                                        "shrinkB": 0, "mutation_scale": 6})
            if who == "B" and arrives < END_MS:
                ax.text(left + 130, 0.25, kind, fontsize=7.5)
            if kind == "parity":
                ax.text(left + 8, 1.07, "parity", fontsize=8)
        if method is CART_FEC:
            ax.add_patch(plt.Rectangle((delivered - RECOVERY_MS, -0.2), RECOVERY_MS, 0.2, fc=DARK, ec="black", lw=0.6, zorder=3))
            ax.text(delivered - RECOVERY_MS - 8, -0.14, "model", ha="right", va="center", fontsize=8)
        ax.plot(delivered, 0, marker="o", color="black", ms=4.5, zorder=5)
        ax.text(delivered + 14, -0.16, f"complete, {delivered:.0f} ms", va="center", fontsize=8.5)
        ax.set_title(title, loc="left", fontsize=9, pad=2)
        ax.set_yticks([0, 1], ["Receiver", "Sender"])
        ax.set_ylim(-0.32, 1.25)
        ax.set_xlim(-20, END_MS)
        ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
        ax.tick_params(length=0)
    axes[-1].set_xlabel("Time (ms)")
    fig.tight_layout(h_pad=0.6)
    fig.savefig(HERE / "timeline.pdf", bbox_inches="tight")


if __name__ == "__main__":
    loss_vs_snr()
    timeline()
