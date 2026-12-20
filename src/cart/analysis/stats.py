"""Plot-ready numbers from experiment records (no plotting library needed).

Times: only delivered messages count; the share delivered is given apart. Means come with a
95% confidence half width, 1.96 * stdev / sqrt(n).
"""
from __future__ import annotations

import math
import statistics
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from ..sim.experiment import Record, read_csv


@dataclass(frozen=True)
class Point:
    x: float
    mean: float  # nan if nothing delivered
    half: float  # 95% confidence half width
    n: int  # messages (or blocks, for recovery) in the group
    delivered: float  # share delivered


def is_fake(records: Iterable[Record]) -> bool:
    return any(r.recovery.startswith("fake") for r in records)


def load(path: str | Path, allow_fake: bool = False) -> list[Record]:
    records = read_csv(path)
    if not allow_fake:
        records = [r for r in records if not r.recovery.startswith("fake")]
    if not records:
        raise ValueError(f"{path}: no rows left" + ("" if allow_fake else " (fake-LM rows need --allow-fake)"))
    return records


def mean_ci(values: Sequence[float]) -> tuple[float, float]:
    if not values:
        return math.nan, 0.0
    if len(values) < 2:
        return float(values[0]), 0.0
    return statistics.mean(values), 1.96 * statistics.stdev(values) / math.sqrt(len(values))


def select(records: Iterable[Record], **fixed) -> list[Record]:
    return [r for r in records if all(getattr(r, k) == v for k, v in fixed.items())]


def _points(records: Iterable[Record], x: str, value: Callable[[Record], float], delivered_only: bool) -> dict[str, list[Point]]:
    groups: dict[str, dict[float, list[Record]]] = {}
    for r in records:
        groups.setdefault(r.method, {}).setdefault(getattr(r, x), []).append(r)
    out = {}
    for method, by_x in groups.items():
        pts = []
        for xv in sorted(by_x):
            group = by_x[xv]
            mean, half = mean_ci([value(r) for r in group if r.delivered or not delivered_only])
            pts.append(Point(xv, mean, half, len(group), sum(r.delivered for r in group) / len(group)))
        out[method] = pts
    return out


def time_by(records: Iterable[Record], x: str, **fixed) -> dict[str, list[Point]]:
    """Mean completion time per method along `x`, other fields held at `fixed`."""
    return _points(select(records, **fixed), x, lambda r: r.time_ms, delivered_only=True)


def cost_by(records: Iterable[Record], x: str, what: str, **fixed) -> dict[str, list[Point]]:
    """Frames or bytes per message (data and control, lost frames included), over all messages."""
    value = {
        "frames": lambda r: r.data_frames + r.control_frames,
        "bytes": lambda r: r.data_bytes + r.control_bytes,
    }[what]
    return _points(select(records, **fixed), x, value, delivered_only=False)


def cdf(records: Iterable[Record], **fixed) -> dict[str, tuple[list[float], float, float]]:
    """Per method: sorted delivered times, share finished without waiting, share delivered."""
    groups: dict[str, list[Record]] = {}
    for r in select(records, **fixed):
        groups.setdefault(r.method, []).append(r)
    return {
        method: (
            sorted(r.time_ms for r in group if r.delivered),
            sum(not r.waited for r in group) / len(group),
            sum(r.delivered for r in group) / len(group),
        )
        for method, group in groups.items()
    }


def gain_map(
    records: Iterable[Record], cart: str = "cart", rivals: Sequence[str] | None = None, **fixed
) -> dict[tuple[float, float], float]:
    """(loss_rate, burst) -> CART's mean time minus the best rival's; cells lacking either are left out."""
    times: dict[tuple[float, float], dict[str, list[float]]] = {}
    for r in select(records, **fixed):
        if r.delivered:
            times.setdefault((r.loss_rate, r.burst), {}).setdefault(r.method, []).append(r.time_ms)
    out = {}
    for cell, by_method in times.items():
        others = [statistics.mean(v) for m, v in by_method.items() if m != cart and (rivals is None or m in rivals)]
        if cart in by_method and others:
            out[cell] = statistics.mean(by_method[cart]) - min(others)
    return out


def recovery_by_history(records: Iterable[Record], method: str = "cart") -> dict[str, list[Point]]:
    """Per source: share of tried blocks recovered, by number of earlier messages (binomial CI)."""
    groups: dict[str, dict[int, list[int]]] = {}
    for r in records:
        if r.method == method and r.blocks_tried > 0:
            g = groups.setdefault(r.source, {}).setdefault(r.history, [0, 0])
            g[0] += r.blocks_recovered
            g[1] += r.blocks_tried
    out = {}
    for source, by_h in groups.items():
        pts = []
        for h in sorted(by_h):
            got, tried = by_h[h]
            p = got / tried
            pts.append(Point(h, p, 1.96 * math.sqrt(p * (1 - p) / tried), tried, 1.0))
        out[source] = pts
    return out
