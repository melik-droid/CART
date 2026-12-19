"""Runs messages through the simulator and records one row per message (A5).

Every message is a trial of its own: new endpoints, an idle link, and the earlier messages of
its conversation as history. The losses of a trial depend only on the channel, the seed and the
message, never on the method, so all methods face the same channel.

The CSV has one column per field of Record. With pandas:

    df = pd.read_csv("results.csv")
    df[df.delivered].groupby(["method", "loss_rate"]).time_ms.mean()

A sample with a fake language model, to develop plots with: python -m cart.sim.experiment out.csv
"""
from __future__ import annotations

import csv
import math
import random
import statistics
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, fields
from functools import lru_cache
from pathlib import Path

from ..core.endpoint import Endpoint
from ..core.events import Acked, Deliver, Failed, ReceiveStats, SendStats, Timing
from ..fakes import FakeRecoverer
from ..interface import Recoverer, Tokenizer
from .clock import Simulator
from .link import LinkConfig
from .loss import GilbertElliott, IndependentLoss, LossModel, NoLoss, TraceLoss
from .session import SimHost, connect

SATELLITE = LinkConfig(frame_bytes=85, rtt_ms=600, rate_bps=26_000)


@dataclass(frozen=True)
class Message:
    id: str
    text: str
    history: tuple[str, ...] = ()  # earlier messages of the conversation, oldest first
    source: str = ""


@dataclass(frozen=True)
class Channel:
    """Frame loss, the same in both directions but drawn separately. Names end up in the CSV.

    burst 0 means independent losses. A trace (Sionna, A6) replaces rate and burst; every
    trial starts at a random place in it.
    """

    name: str
    rate: float = 0.0
    burst: float = 0.0
    trace: tuple[int, ...] | None = None

    def loss(self, rng: random.Random) -> LossModel:
        seed = rng.getrandbits(63)
        if self.trace is not None:
            return TraceLoss(self.trace, seed % len(self.trace))
        if not self.rate:
            return NoLoss()
        if self.burst:
            return GilbertElliott(self.rate, self.burst, seed)
        return IndependentLoss(self.rate, seed)

    @property
    def loss_rate(self) -> float:
        return self.rate if self.trace is None else sum(self.trace) / len(self.trace)


@dataclass(frozen=True)
class Method:
    """A way to get messages across: CART or one of its rivals (A4)."""

    name: str
    endpoint: Callable[[Tokenizer, Timing], Endpoint]


CART = Method("cart", lambda tokenizer, timing: Endpoint(tokenizer, timing=timing))


@dataclass(frozen=True)
class Recovery:
    """Which language model a run uses. `make` gets the message's token ids and the trial's seed."""

    name: str
    make: Callable[[Sequence[int], int], Recoverer]


def fake_recovery(success_rate: float, elapsed_ms: float) -> Recovery:
    """Not for results. The name in the CSV says so."""

    def make(tokens: Sequence[int], seed: int) -> Recoverer:
        recoverer = FakeRecoverer(success_rate, elapsed_ms, seed)
        recoverer.register(tokens)
        return recoverer

    return Recovery(f"fake-{success_rate:g}-{elapsed_ms:g}ms", make)


@dataclass(frozen=True)
class Record:
    # what was run
    method: str
    recovery: str
    channel: str
    loss_rate: float
    burst: float
    rtt_ms: float
    rate_bps: float
    frame_bytes: int
    seed: int
    # the message
    message: str
    source: str
    history: int  # number of earlier messages
    tokens: int
    exact_tokens: int
    # what came out
    delivered: bool
    time_ms: float  # from sending until the verified message is there; nan if not delivered
    waited: bool  # not complete before a NACK or a probe; a probe for a lost ACK does not count
    data_frames: int  # everything on the link, lost frames included
    control_frames: int  # ACK and NACK
    data_bytes: int  # with headers and digests, without the unused part of frames
    control_bytes: int
    resent_packets: int  # because of a NACK
    probes: int  # sent because no answer came
    requests: int  # times a NACK was sent
    recover_calls: int
    recover_ms: float
    blocks_tried: int
    blocks_recovered: int
    hash_failures: int  # wrong text accepted by the digests but caught by the message hash


class _Cached:
    """The same messages are tokenized for every method and setting."""

    def __init__(self, tokenizer: Tokenizer) -> None:
        self.tokenize_message = lru_cache(maxsize=10_000)(tokenizer.tokenize_message)
        self._decode = lru_cache(maxsize=10_000)(tokenizer.decode)

    def decode(self, token_ids: Sequence[int]) -> str:
        return self._decode(tuple(token_ids))


def run(
    methods: Iterable[Method],
    messages: Sequence[Message],
    channels: Iterable[Channel],
    tokenizer: Tokenizer,
    recovery: Recovery,
    link: LinkConfig = SATELLITE,
    seeds: Iterable[int] = (0,),
) -> Iterator[Record]:
    """Every combination. Write the result with write_csv."""
    cached = _Cached(tokenizer)
    methods, seeds = list(methods), list(seeds)
    for channel in channels:
        for seed in seeds:
            for method in methods:
                for message in messages:
                    yield run_one(method, message, channel, cached, recovery, link, seed)


def run_one(
    method: Method,
    message: Message,
    channel: Channel,
    tokenizer: Tokenizer,
    recovery: Recovery,
    link: LinkConfig = SATELLITE,
    seed: int = 0,
) -> Record:
    tokens = tokenizer.tokenize_message(message.text)
    ids = [t for t, _ in tokens]
    rng = random.Random(f"{seed}/{message.id}")  # not the method, see the module docstring
    there, back, recovery_seed = channel.loss(rng), channel.loss(rng), rng.getrandbits(63)

    sim = Simulator()
    timing = Timing(rtt_ms=link.rtt_ms, frame_ms=link.frame_ms, frame_bytes=link.frame_bytes)
    recoverer = recovery.make(ids, recovery_seed)
    a, b = (SimHost(sim, method.endpoint(tokenizer, timing), recoverer) for _ in range(2))
    for host in (a, b):
        host.endpoint.history.extend(message.history)
    connect(sim, a, b, link, there, back)
    a.send(message.text)
    sim.run()

    delivered = [(at, e) for at, e in b.events if isinstance(e, Deliver)]
    if len(delivered) > 1 or any(e.tokens != ids for _, e in delivered):
        raise AssertionError(f"{method.name} delivered message {message.id} twice or changed")
    sent = next((e.stats for _, e in a.events if isinstance(e, (Acked, Failed))), SendStats())
    got = next((e.stats for _, e in b.events if isinstance(e, (Deliver, Failed))), ReceiveStats())
    time_ms = delivered[0][0] if delivered else math.nan
    assert a.link is not None and b.link is not None
    return Record(
        method=method.name,
        recovery=recovery.name,
        channel=channel.name,
        loss_rate=channel.loss_rate,
        burst=channel.burst,
        rtt_ms=link.rtt_ms,
        rate_bps=link.rate_bps,
        frame_bytes=link.frame_bytes,
        seed=seed,
        message=message.id,
        source=message.source,
        history=len(message.history),
        tokens=len(ids),
        exact_tokens=sum(exact for _, exact in tokens),
        delivered=bool(delivered),
        time_ms=time_ms,
        waited=not delivered or got.requests > 0 or sent.first_probe_at < time_ms,
        data_frames=a.link.stats.frames,
        control_frames=b.link.stats.frames,
        data_bytes=a.link.stats.bytes,
        control_bytes=b.link.stats.bytes,
        resent_packets=sent.resent_packets,
        probes=sent.probes,
        requests=got.requests,
        recover_calls=got.recover_calls,
        recover_ms=got.recover_ms,
        blocks_tried=got.blocks_tried,
        blocks_recovered=got.blocks_recovered,
        hash_failures=got.hash_failures,
    )


def write_csv(path: str | Path, records: Iterable[Record]) -> int:
    """Writes rows as they come. Returns how many."""
    names = [f.name for f in fields(Record)]
    count = 0
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(names)
        for record in records:
            writer.writerow([getattr(record, n) for n in names])
            count += 1
    return count


def read_csv(path: str | Path) -> list[Record]:
    parse = {"str": str, "int": int, "float": float, "bool": lambda s: {"True": True, "False": False}[s]}
    with open(path, newline="", encoding="utf-8") as file:
        return [
            Record(**{f.name: parse[str(f.type)](row[f.name]) for f in fields(Record)})
            for row in csv.DictReader(file)
        ]


def summary(records: Iterable[Record]) -> list[dict[str, float | str]]:
    """Averages per method, channel and link, in the order they were run."""
    groups: dict[tuple, list[Record]] = {}
    for r in records:
        key = (r.method, r.recovery, r.channel, r.rtt_ms, r.rate_bps, r.frame_bytes)
        groups.setdefault(key, []).append(r)
    rows = []
    for (method, _, channel, rtt, rate, _), group in groups.items():
        # An undelivered message counts as infinitely late, so it cannot improve a percentile.
        times = sorted(r.time_ms if r.delivered else math.inf for r in group)
        rows.append({
            "method": method,
            "channel": channel,
            "rtt_ms": rtt,
            "rate_bps": rate,
            "messages": len(group),
            "undelivered": sum(not r.delivered for r in group),
            "mean_ms": statistics.mean([t for t in times if t < math.inf] or [math.nan]),
            "p50_ms": times[math.ceil(0.5 * len(times)) - 1],
            "p95_ms": times[math.ceil(0.95 * len(times)) - 1],
            "waited": statistics.mean(r.waited for r in group),
            "frames": statistics.mean(r.data_frames + r.control_frames for r in group),
            "bytes": statistics.mean(r.data_bytes + r.control_bytes for r in group),
        })
    return rows


def print_summary(records: Iterable[Record]) -> None:
    for i, row in enumerate(summary(records)):
        if i == 0:
            print("  ".join(f"{name:>11}" for name in row))
        print("  ".join(f"{v:>11.2f}" if isinstance(v, float) else f"{v:>11}" for v in row.values()))


def _sample(path: str) -> None:
    from ..fakes import FakeTokenizer

    rng = random.Random(0)
    words = [a + b + c for a in "bdklmst" for b in "aeiou" for c in "nrst"] + ["42", "A7-221", "12:30"]
    messages = [
        Message(f"sample-{i}", " ".join(rng.choices(words, k=rng.randint(20, 160))), source="sample")
        for i in range(50)
    ]
    channels = [Channel("none")]
    channels += [Channel(f"iid-{p:g}", p) for p in (0.02, 0.05, 0.1)]
    channels += [Channel("burst-0.1", 0.1, 3)]
    records = list(run([CART], messages, channels, FakeTokenizer(), fake_recovery(0.9, 40), seeds=range(2)))
    write_csv(path, records)
    print_summary(records)


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        sys.exit("usage: python -m cart.sim.experiment out.csv")
    _sample(sys.argv[1])
