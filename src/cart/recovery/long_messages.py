"""Held-out long messages for the main experiment (DENEY_5).

    python -m cart.recovery.long_messages data/b2/uzun_final.jsonl
    (needs: uv run --with datasets --with huggingface_hub)

Same sources and rules as experiment 2 (docs/deneyler/deney_2/1_veri.py): 150 messages each from
CAMEL (agent), OASST (free) and Bitext (support), 100-200 words, ASCII, with up to 10 earlier
messages as history. Nothing already used (experiment 2's items, the B2 conversations) is taken:
these messages were never seen while the settings were chosen.
"""
from __future__ import annotations

import json
import random
import re
import sys
from collections.abc import Iterable
from pathlib import Path

from ..sim.experiment import Message

SEED = 2026
PER_SOURCE = 150
HISTORY = 10
ROOT = Path(__file__).resolve().parents[3]
ITEMS = ROOT / "data" / "deney_2" / "items.json"
CONVERSATIONS = ROOT / "data" / "b2" / "conversations.jsonl"


def norm(text: str) -> str:
    """Bitext placeholders {{a b}} -> {{a_b}}; whitespace to single spaces (as in experiment 2)."""
    text = re.sub(r"\{\{(.*?)\}\}", lambda m: "{{" + m.group(1).replace(" ", "_") + "}}", text)
    return " ".join(text.split())


def eligible(text: str) -> bool:
    return 100 <= len(text.split()) <= 200 and text.isascii() and "```" not in text


def pick(pool: list[dict], count: int, seen: set[str], rng: random.Random) -> list[dict]:
    fresh = [x for x in pool if x["text"] not in seen and not any(h in seen for h in x["history"])]
    return rng.sample(fresh, min(count, len(fresh)))


def camel_pool(chats: Iterable[list[str]], rng: random.Random) -> list[dict]:
    pool = []
    for chat in chats:
        msgs = [norm(m) for m in chat]
        choices = [j for j in range(HISTORY, len(msgs)) if eligible(msgs[j])]
        if choices:
            j = rng.choice(choices)
            pool.append({"text": msgs[j], "history": msgs[j - HISTORY : j]})
    return pool


def oasst_pool(rows: Iterable[dict]) -> list[dict]:
    rows = list(rows)
    by_id = {r["message_id"]: r for r in rows}
    pool, trees = [], set()
    for r in rows:
        if r["lang"] != "en" or not r["parent_id"] or r["message_tree_id"] in trees:
            continue
        text = norm(r["text"])
        if not eligible(text):
            continue
        chain, q = [], r["parent_id"]
        while q and q in by_id:
            chain.append(norm(by_id[q]["text"]))
            q = by_id[q]["parent_id"]
        if len(chain) < 3:
            continue
        trees.add(r["message_tree_id"])
        pool.append({"text": text, "history": chain[::-1][-HISTORY:]})
    return pool


def bitext_pool(rows: Iterable[dict]) -> list[dict]:
    pool = []
    for r in rows:
        text = norm(r["response"])
        if eligible(text):
            pool.append({"text": text, "history": [norm(r["instruction"])]})
    return pool


def seen_texts(items_path: Path = ITEMS, conversations_path: Path = CONVERSATIONS) -> set[str]:
    seen: set[str] = set()
    for x in json.load(open(items_path)):
        seen.add(norm(x["text"]))
        seen.update(norm(h) for h in x["hist"])
    for line in open(conversations_path):
        if line.strip():
            seen.update(norm(m) for m in json.loads(line)["messages"])
    return seen


def load_long(path: str | Path) -> list[Message]:
    out = []
    for line in open(path):
        if line.strip():
            r = json.loads(line)
            out.append(Message(r["id"], r["text"], tuple(r["history"]), source=r["src"]))
    return out


def main(out_path: str) -> None:
    from datasets import load_dataset
    from huggingface_hub import hf_hub_download, list_repo_files

    from .build_dataset import read_camel

    rng = random.Random(SEED)
    seen = seen_texts()
    repo = "camel-ai/ai_society"
    name = next(f for f in list_repo_files(repo, repo_type="dataset") if "chat" in f and f.endswith(".gz"))
    pools = {
        "agent": camel_pool(read_camel(hf_hub_download(repo, name, repo_type="dataset")), rng),
        "free": oasst_pool(load_dataset("OpenAssistant/oasst1", split="train+validation")),
        "support": bitext_pool(
            load_dataset("bitext/Bitext-customer-support-llm-chatbot-training-dataset", split="train")
        ),
    }
    rows = []
    for src, pool in pools.items():
        chosen = pick(pool, PER_SOURCE, seen, rng)
        assert len(chosen) == PER_SOURCE, f"{src}: only {len(chosen)} fresh messages"
        for i, x in enumerate(chosen):
            assert x["text"] not in seen and not any(h in seen for h in x["history"])
            rows.append({"id": f"long-{src}-{i:03d}", "src": src, "text": x["text"], "history": x["history"]})
        print(f"{src}: pool {len(pool)}, chose {len(chosen)}", flush=True)
    with open(out_path, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"wrote {len(rows)} messages to {out_path}")


if __name__ == "__main__":
    main(sys.argv[1])
