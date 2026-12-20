"""One demo agent over UDP.

    python -m cart.udp.agent A --port 9001 --proxy 9000 --lm none --script iot-00
    python -m cart.udp.agent B --port 9003 --proxy 9002 --lm real --cache lm.sqlite

With --script, a B2 conversation is played: A sends messages 0, 2, 4 ..., B sends 1, 3, 5 ...,
each after the other side's previous message has arrived. Without it, every line typed is sent.
"""
from __future__ import annotations

import argparse
import json
import select
import socket
import sys
from collections.abc import Sequence
from pathlib import Path

from ..core.endpoint import Endpoint
from ..core.events import Acked, Deliver, Failed, Timing
from ..core.receiver import recover_first, request_only
from .display import render, summary_line
from .host import UdpHost

DATA = Path(__file__).resolve().parents[3] / "data" / "b2" / "conversations.jsonl"
ADDR = "127.0.0.1"


def conversation(conv_id: str, path: Path = DATA) -> list[str]:
    for line in open(path):
        row = json.loads(line)
        if row["id"] == conv_id:
            return row["messages"]
    raise SystemExit(f"no conversation {conv_id!r} in {path}")


def build_recoverer(lm: str, cache: str | None, tokenizer):
    if lm == "none":
        return None
    from ..recovery.lm import MaskedLM
    from ..recovery.recoverer import LMRecoverer

    return LMRecoverer(MaskedLM(tokenizer=tokenizer, cache_path=cache))


def main(argv: Sequence[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m cart.udp.agent")
    p.add_argument("name", choices=["A", "B"])
    p.add_argument("--port", type=int)
    p.add_argument("--proxy", type=int)
    p.add_argument("--lm", choices=["real", "none"], default="none")
    p.add_argument("--cache", help="SQLite cache for the LM (B4)")
    p.add_argument("--rtt", type=float, default=600.0)
    p.add_argument("--rate", type=float, default=26_000.0)
    p.add_argument("--script", help="B2 conversation id to play, e.g. iot-00")
    p.add_argument("--limit", type=int, help="play only the first N messages")
    p.add_argument("--timeout", type=float, default=120.0, help="seconds before giving up on a script")
    p.add_argument("--no-color", action="store_true")
    a = p.parse_args(argv)
    port = a.port or (9001 if a.name == "A" else 9003)
    proxy = a.proxy or (9000 if a.name == "A" else 9002)

    from ..recovery.tokenizer import ModernBertTokenizer

    tok = ModernBertTokenizer()
    recoverer = build_recoverer(a.lm, a.cache, tok)
    timing = Timing(rtt_ms=a.rtt, frame_ms=85 * 8000 / a.rate, recover_ms=200.0 if recoverer else 0.0)
    endpoint = Endpoint(tok, timing=timing, policy=recover_first if recoverer else request_only)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((ADDR, port))
    name = a.name
    sent_at: dict[int, float] = {}

    def on_event(now: float, e) -> None:
        if isinstance(e, Deliver):
            first = host.first_seen.get(e.message_no, now)
            filled = host.recovered.get(e.message_no, set())
            print(f"← [{name}] mesaj {e.message_no} teslim alındı:")
            print("   " + render(tok, e.tokens, filled, color=not a.no_color))
            print("   " + summary_line(e, now - first, e.stats.blocks_recovered), flush=True)
        elif isinstance(e, Acked):
            print(f"✓ [{name}] mesaj {e.message_no} karşıya ulaştı ({now - sent_at.get(e.message_no, now):.0f} ms)", flush=True)
        elif isinstance(e, Failed):
            print(f"✗ [{name}] mesaj {e.message_no} {'gönderilemedi' if e.sending else 'alınamadı'}", flush=True)

    host = UdpHost(endpoint, sock, (ADDR, proxy), recoverer, on_event=on_event)

    def send(text: str) -> None:
        no = host.send(text)
        sent_at[no] = host.clock()
        print(f"→ [{name}] mesaj {no} gönderildi", flush=True)

    if a.script:
        play(host, name, conversation(a.script)[: a.limit], send, a.timeout * 1000)
    else:
        interactive(host, name, send)


def _count(host: UdpHost, kind) -> int:
    return sum(isinstance(e, kind) for _, e in host.events)


def play(host: UdpHost, name: str, messages: list[str], send, timeout_ms: float) -> None:
    mine = [i for i in range(len(messages)) if (i % 2 == 0) == (name == "A")]
    peer_total = len(messages) - len(mine)
    queue = list(mine)

    def done() -> bool:
        finished = _count(host, Acked) + sum(isinstance(e, Failed) and e.sending for _, e in host.events)
        received = _count(host, Deliver) + sum(isinstance(e, Failed) and not e.sending for _, e in host.events)
        return not queue and finished >= len(mine) and received >= peer_total

    end = host.clock() + timeout_ms
    while not done():
        if host.clock() > end:
            raise SystemExit(f"[{name}] script did not finish in time")
        received = _count(host, Deliver)
        # Message i may go once every peer message before it has arrived.
        if queue and received >= sum(1 for j in range(queue[0]) if j not in mine):
            send(messages[queue.pop(0)])
        host.step(20.0)
    # Let the last ACKs leave before closing.
    host.run_until(lambda: False, 300.0)


def interactive(host: UdpHost, name: str, send) -> None:
    print(f"[{name}] yazın ve Enter'a basın (Ctrl-D ile çıkış)", flush=True)
    while True:
        ready, _, _ = select.select([sys.stdin], [], [], 0)
        if ready:
            line = sys.stdin.readline()
            if not line:
                return
            if line.strip():
                send(line.rstrip("\n"))
        host.step(20.0)


if __name__ == "__main__":
    main()
