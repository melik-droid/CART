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
    low: float = math.nan  # lower and upper end of the 95% interval
    high: float = math.nan


def is_fake(records: Iterable[Record]) -> bool:
    return any(r.recovery.startswith("fake") for r in records)


def load(path: str | Path, allow_fake: bool = False) -> list[Record]:
    records = read_csv(path)
    if not allow_fake:
        records = [r for r in records if not r.recovery.startswith("fake")]
    if not records:
        raise ValueError(f"{path}: no rows left" + ("" if allow_fake else " (fake-LM rows need --allow-fake)"))
    check_single_recovery(records)
    return records


def check_single_recovery(records: Iterable[Record]) -> None:
    """One language model per method: two would be averaged into one line without notice."""
    seen: dict[str, set[str]] = {}
    for r in records:
        seen.setdefault(r.method, set()).add(r.recovery)
    mixed = {m: sorted(v) for m, v in seen.items() if len(v) > 1}
    if mixed:
        raise ValueError(f"several recovery values for one method, split the CSV first: {mixed}")


TRACE_PREFIXES = ("sionna", "trace")


def synthetic(records: Iterable[Record]) -> list[Record]:
    """Rows of generated loss (independent or burst). Trace channels (A6, named sionna-* or
    trace-*) record their average as loss_rate and burst 0, so they would pass for independent loss."""
    return [r for r in records if not r.channel.startswith(TRACE_PREFIXES)]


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
            share = sum(r.delivered for r in group) / len(group)
            pts.append(Point(xv, mean, half, len(group), share, mean - half, mean + half))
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


def incomplete_cells(
    records: Iterable[Record], cart: str = "cart", rivals: Sequence[str] | None = None, **fixed
) -> set[tuple[float, float]]:
    """(loss_rate, burst) cells where a compared method failed to deliver some message: there the
    gain map compares means over different sets of messages."""
    return {
        (r.loss_rate, r.burst)
        for r in select(records, **fixed)
        if not r.delivered and (r.method == cart or rivals is None or r.method in rivals)
    }


def wilson(got: int, tried: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson interval of a proportion; unlike p +- z*sqrt(p(1-p)/n) it is not zero wide at 0 or 1."""
    p = got / tried
    centre = (p + z * z / (2 * tried)) / (1 + z * z / tried)
    half = z * math.sqrt(p * (1 - p) / tried + z * z / (4 * tried * tried)) / (1 + z * z / tried)
    # Rounding can put p a hair outside the ends at 0 or 1; the interval always contains p.
    return min(p, max(0.0, centre - half)), max(p, min(1.0, centre + half))


def recovery_by_history(records: Iterable[Record], method: str = "cart") -> dict[str, list[Point]]:
    """Per source: share of tried blocks recovered, by number of earlier messages.

    The interval is Wilson's over blocks. Blocks of one message are not independent, so the real
    uncertainty is somewhat wider."""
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
            low, high = wilson(got, tried)
            pts.append(Point(h, got / tried, (high - low) / 2, tried, 1.0, low, high))
        out[source] = pts
    return out


def pair_gain(records: Iterable[Record], method: str, rival: str, **fixed) -> dict[tuple[float, float], float]:
    """(loss_rate, burst) -> mean time of `method` minus that of `rival` (same parity budget)."""
    return gain_map([r for r in records if r.method in (method, rival)], method, [rival], **fixed)


def paired_diff(records: Iterable[Record], method: str, rival: str, **fixed) -> tuple[float, float, int, int]:
    """Mean of (method - rival) over the same message and seed, its 95% half width, the pairs used
    and the pairs dropped because one side did not deliver (they are not silently compared)."""
    a: dict[tuple[str, int], Record] = {}
    b: dict[tuple[str, int], Record] = {}
    for r in select(records, **fixed):
        side = a if r.method == method else b if r.method == rival else None
        if side is None:
            continue
        key = (r.message, r.seed)
        if key in side:
            raise ValueError(f"two {r.method} rows for {key}: fix every channel field (loss_rate, burst, rtt_ms ...)")
        side[key] = r
    keys = a.keys() & b.keys()
    diffs = [a[k].time_ms - b[k].time_ms for k in keys if a[k].delivered and b[k].delivered]
    mean, half = mean_ci(diffs)
    one_sided = len(a.keys() ^ b.keys())
    return mean, half, len(diffs), len(keys) - len(diffs) + one_sided
