"""The satellite link profiles and the loss lists made by `sionna_traces.py` (A6).

    channel, link = load_trace("data/sionna/fast_rural_3kmh_+6dB.txt")
    run(methods, messages, [channel], tokenizer, recovery, link)

A list only fits the link it was made for: the time between two entries is the slot of that link.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from .experiment import Channel
from .link import LinkConfig

FRAME_BYTES = 85
RTT_MS = 600.0


@dataclass(frozen=True)
class Profile:
    """How a frame is sent. 680 bits fit in 4 or in 10 subframes of 1 ms (TS 36.213, NPDSCH)."""

    name: str
    rate_bps: float
    subframes: int
    repetitions: int

    @property
    def airtime_ms(self) -> int:
        return self.subframes * self.repetitions

    @property
    def frame_ms(self) -> float:
        """From one frame to the next, with the control messages and gaps in between."""
        return self.link.frame_ms

    @property
    def link(self) -> LinkConfig:
        return LinkConfig(frame_bytes=FRAME_BYTES, rtt_ms=RTT_MS, rate_bps=self.rate_bps)


FAST = Profile("fast", 26_000, subframes=4, repetitions=1)
ROBUST = Profile("robust", 10_000, subframes=10, repetitions=4)
PROFILES = {p.name: p for p in (FAST, ROBUST)}


def write_trace(path: Path, lost: Iterable[int], about: Mapping[str, object]) -> None:
    digits = "".join("1" if x else "0" for x in lost)
    head = {**about, "frames": len(digits), "lost": digits.count("1")}
    lines = [f"# {k}: {v}" for k, v in head.items()]
    lines += [digits[i:i + 100] for i in range(0, len(digits), 100)]
    path.write_text("\n".join(lines) + "\n")


def read_header(path: str | Path) -> dict[str, str]:
    pairs = (x[1:].split(":", 1) for x in Path(path).read_text().splitlines() if x.startswith("#"))
    return {k.strip(): v.strip() for k, v in pairs}


def load_trace(path: str | Path) -> tuple[Channel, LinkConfig]:
    """The channel and the link to run it with.

    The channel is called sionna-<file name>: the plots tell lists from independent loss by this
    prefix (cart.analysis.stats.synthetic).
    """
    path = Path(path)
    head = read_header(path)
    body = "".join(x for x in path.read_text().splitlines() if not x.startswith("#"))
    if set(body) - {"0", "1"} or len(body) != int(head["frames"]) or body.count("1") != int(head["lost"]):
        raise ValueError(f"{path}: the list does not match its header")
    return Channel(f"sionna-{path.stem}", trace=tuple(map(int, body))), PROFILES[head["profile"]].link
