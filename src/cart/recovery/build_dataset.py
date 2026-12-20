"""Build data/b2/conversations.jsonl: CAMEL conversations plus the hand-written IoT ones.

Run: python -m cart.recovery.build_dataset data/b2/conversations.jsonl data/b2/iot.jsonl
(needs huggingface_hub to download CAMEL: uv run --with huggingface_hub ...)
"""
from __future__ import annotations

import json
import random
import sys
import tarfile
from collections.abc import Iterable, Iterator
from dataclasses import asdict
from pathlib import Path

from .dataset import Conversation

LENGTH = 12
CAMEL_COUNT = 60
SEED = 476


def normalize(text: str) -> str:
    return " ".join(text.split())


def camel_conversations(chats: Iterable[list[str]], count: int, length: int, seed: int) -> list[list[str]]:
    """Conversations with at least `length` ASCII messages, cut to `length`; `count` drawn at random."""
    eligible = []
    for chat in chats:
        msgs = [normalize(m) for m in chat]
        if len(msgs) >= length and all(m.isascii() and m for m in msgs[:length]):
            eligible.append(msgs[:length])
    return random.Random(seed).sample(eligible, min(count, len(eligible)))


def read_camel(tar_path: str | Path) -> Iterator[list[str]]:
    """Message contents of every chat in the CAMEL archive, in member-name order."""
    with tarfile.open(tar_path) as t:
        members = sorted((m for m in t.getmembers() if m.isfile() and m.name.endswith(".json")), key=lambda m: m.name)
        for m in members:
            d = json.load(t.extractfile(m))
            msgs, k = [], 1
            while f"message_{k}" in d:
                msgs.append(d[f"message_{k}"]["content"])
                k += 1
            yield msgs


def assign_splits(ids: list[str], seed: int) -> dict[str, str]:
    """A third of the conversations (rounded) to "tune", the rest to "final"."""
    order = list(ids)
    random.Random(seed).shuffle(order)
    tune = round(len(order) / 3)
    return {c: ("tune" if i < tune else "final") for i, c in enumerate(order)}


def build(camel: list[list[str]], iot: list[list[str]], seed: int) -> list[Conversation]:
    out = []
    for src, convs, width in (("camel", camel, 3), ("iot", iot, 2)):
        ids = [f"{src}-{i:0{width}d}" for i in range(len(convs))]
        splits = assign_splits(ids, seed)
        out += [Conversation(c, src, splits[c], tuple(m)) for c, m in zip(ids, convs)]
    return out


def main(out_path: str, iot_path: str) -> None:
    from huggingface_hub import hf_hub_download, list_repo_files

    repo = "camel-ai/ai_society"
    name = next(f for f in list_repo_files(repo, repo_type="dataset") if "chat" in f and f.endswith(".gz"))
    camel = camel_conversations(read_camel(hf_hub_download(repo, name, repo_type="dataset")), CAMEL_COUNT, LENGTH, SEED)
    iot = [json.loads(line)["messages"] for line in open(iot_path) if line.strip()]
    convs = build(camel, iot, SEED)
    with open(out_path, "w") as f:
        for c in convs:
            f.write(json.dumps({**asdict(c), "messages": list(c.messages)}) + "\n")
    print(f"wrote {len(convs)} conversations to {out_path}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
