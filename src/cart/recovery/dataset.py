"""B2 conversations: loading, checking and turning them into experiment messages.

Each line of the file is one conversation: {"id", "src", "split", "messages"}. Message i of a
conversation becomes one experiment message whose history is messages 0..i-1, so the first
messages of a conversation, with little or no history, are measured too.
"""
from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from ..sim.experiment import Message

MIN_MESSAGES = 11
SOURCES = ("camel", "iot")
SPLITS = ("tune", "final")  # tune: B6 threshold; final: the last experiment


@dataclass(frozen=True)
class Conversation:
    id: str
    src: str
    split: str
    messages: tuple[str, ...]


def load_conversations(path: str | Path) -> list[Conversation]:
    """Every row checked; a conversation id may appear only once, so it sits in one split."""
    out: list[Conversation] = []
    seen: set[str] = set()
    with open(path) as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            r = json.loads(line)
            c = Conversation(r["id"], r["src"], r["split"], tuple(r["messages"]))
            if c.src not in SOURCES or c.split not in SPLITS:
                raise ValueError(f"line {n}: unknown src or split: {c.src!r}, {c.split!r}")
            if len(c.messages) < MIN_MESSAGES:
                raise ValueError(f"line {n}: {c.id} has {len(c.messages)} messages, at least {MIN_MESSAGES} needed")
            if c.id in seen:
                raise ValueError(f"line {n}: {c.id} appears twice")
            seen.add(c.id)
            out.append(c)
    return out


def to_messages(conversations: Iterable[Conversation]) -> list[Message]:
    return [
        Message(id=f"{c.id}-{i:02d}", text=text, history=c.messages[:i], source=c.src)
        for c in conversations
        for i, text in enumerate(c.messages)
    ]


def load_messages(path: str | Path, split: str, src: str | None = None) -> list[Message]:
    if split not in SPLITS or src not in (None, *SOURCES):
        raise ValueError(f"unknown split or src: {split!r}, {src!r}")  # a typo must not give zero messages
    return to_messages(c for c in load_conversations(path) if c.split == split and src in (None, c.src))


def describe(conversations: list[Conversation], tokenizer) -> list[dict]:
    """Per (src, split): sizes, exact share and how many messages fit in one text packet.

    A message with at most one text packet carries no digest (digests travel in another
    packet), so CART cannot recover it: those messages only measure retransmission.
    """
    import statistics

    from ..core.packetizer import Layout, PacketConfig

    config = PacketConfig()
    groups: dict[tuple[str, str], list[tuple[int, int, int, int]]] = {}
    for c in conversations:
        for m in c.messages:
            pairs = tokenizer.tokenize_message(m)
            exact = sum(e for _, e in pairs)
            text = len(pairs) - exact
            packets = len(Layout(text, config).packets) if text else 0
            groups.setdefault((c.src, c.split), []).append((len(m.split()), len(pairs), exact, packets))
    rows = []
    for (src, split), v in sorted(groups.items()):
        rows.append(
            {
                "src": src,
                "split": split,
                "conversations": sum(1 for c in conversations if (c.src, c.split) == (src, split)),
                "messages": len(v),
                "words_median": statistics.median(x[0] for x in v),
                "tokens_median": statistics.median(x[1] for x in v),
                "text_packets_median": statistics.median(x[3] for x in v),
                "exact_share": round(sum(x[2] for x in v) / max(1, sum(x[1] for x in v)), 3),
                "one_packet_share": round(sum(x[3] <= 1 for x in v) / len(v), 3),
            }
        )
    return rows


if __name__ == "__main__":
    import sys

    from .tokenizer import ModernBertTokenizer

    for row in describe(load_conversations(sys.argv[1]), ModernBertTokenizer()):
        print(json.dumps(row))
