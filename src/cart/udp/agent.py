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


SIMPLE = Path(__file__).with_name("simple_talk.json")  # plain English, written for the demo page


def conversation(conv_id: str, path: Path = DATA) -> list[str]:
    if conv_id == "simple":
        return json.loads(SIMPLE.read_text(encoding="utf-8"))["messages"]
    for line in open(path):
        row = json.loads(line)
        if row["id"] == conv_id:
            return row["messages"]
    raise SystemExit(f"no conversation {conv_id!r} in {path}")


def build_recoverer(lm: str, cache: str | None, tokenizer):
    """The recoverer handles both methods: recover() for CART, solve() for CART + FEC."""
    if lm == "none":
        return None
    from ..recovery.lm import MaskedLM
    from .explain import TracingRecoverer

    return TracingRecoverer(MaskedLM(tokenizer=tokenizer, cache_path=cache))


def make_endpoint(method: str, tokenizer, timing: Timing, model: bool) -> Endpoint:
    """Both agents must use the same method: the packet formats differ."""
    if method == "cart":
        return Endpoint(tokenizer, timing=timing, policy=recover_first if model else request_only)
    from ..baselines.methods import HybridFormat, digest_budget, hybrid

    return hybrid("cart-fec", HybridFormat(digest_budget), use_model=model).endpoint(tokenizer, timing)


def main(argv: Sequence[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m cart.udp.agent")
    p.add_argument("name", choices=["A", "B"])
    p.add_argument("--port", type=int)
    p.add_argument("--proxy", type=int)
    p.add_argument("--method", choices=["cart-fec", "cart"], default="cart-fec",
                   help="cart-fec: parity packets, the model fills what they cannot (main method); cart: digests")
    p.add_argument("--lm", choices=["real", "none"], default="none")
    p.add_argument("--cache", help="SQLite cache for the LM (B4)")
    p.add_argument("--rtt", type=float, default=600.0)
    p.add_argument("--rate", type=float, default=26_000.0)
    p.add_argument("--script", help="conversation to play: simple, or a B2 id such as iot-00")
    p.add_argument("--limit", type=int, help="play only the first N messages")
    p.add_argument("--timeout", type=float, default=120.0, help="seconds before giving up on a script")
    p.add_argument("--no-color", action="store_true")
    p.add_argument("--viewer", type=int, help="UDP port of the browser view (cart.udp.web)")
    p.add_argument("--control", type=int, help="UDP port for commands from the browser view")
    p.add_argument("--step", action="store_true", help="send each scripted message on the view's 'next' button")
    p.add_argument("--warm", action="store_true", help="keep the GPU awake between messages (demo, see warm.py)")
    a = p.parse_args(argv)
    if a.step and not a.control:
        p.error("--step needs --control, the port the browser view sends 'next' to")
    if a.viewer and a.method != "cart-fec":
        p.error("the browser view explains cart-fec only")
    port = a.port or (9001 if a.name == "A" else 9003)
    proxy = a.proxy or (9000 if a.name == "A" else 9002)

    from ..recovery.tokenizer import ModernBertTokenizer

    tok = ModernBertTokenizer()
    recoverer = build_recoverer(a.lm, a.cache, tok)
    activity = warm = None
    if a.warm and recoverer is not None:
        from .warm import Activity, WarmScorer

        activity = Activity(quiet_ms=2 * a.rtt)
        warm = recoverer.lm.scorer = WarmScorer(recoverer.lm.scorer, activity.idle)
    timing = Timing(rtt_ms=a.rtt, frame_ms=85 * 8000 / a.rate, recover_ms=200.0 if recoverer else 0.0)
    endpoint = make_endpoint(a.method, tok, timing, model=recoverer is not None)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((ADDR, port))
    name = a.name
    sent_at: dict[int, float] = {}
    from ..baselines.hybrid import HybridFormat
    from .explain import layout_view, recover_view, safe
    from .events import Reporter

    report = Reporter(name, (ADDR, a.viewer) if a.viewer else None)
    control = None
    if a.control:
        control = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        control.bind((ADDR, a.control))

    def on_event(now: float, e) -> None:
        if isinstance(e, Deliver):
            first = host.first_seen.get(e.message_no, now)
            filled = host.recovered.get(e.message_no, set())
            print(f"← [{name}] message {e.message_no} delivered:")
            print("   " + render(tok, e.tokens, filled, color=not a.no_color))
            print("   " + summary_line(e, now - first, e.stats.blocks_recovered), flush=True)
            delivered[e.message_no] = list(e.tokens)
            if e.message_no in gave_up:  # recovery failed earlier; only now is the true text known
                passes, ms = gave_up.pop(e.message_no)
                emit_recovery(e.message_no, passes, ok=False, ms=ms)
            report.emit("deliver", msg=e.message_no, ms=now - first, recover_calls=e.stats.recover_calls,
                        requests=e.stats.requests, requested_packets=e.stats.requested_packets)
        elif isinstance(e, Acked):
            report.emit("acked", msg=e.message_no)
            print(f"✓ [{name}] message {e.message_no} acknowledged ({now - sent_at.get(e.message_no, now):.0f} ms)", flush=True)
        elif isinstance(e, Failed):
            print(f"✗ [{name}] message {e.message_no} {'not sent' if e.sending else 'not received'}", flush=True)
            report.emit("failed", msg=e.message_no, sending=e.sending)

    delivered: dict[int, list[int]] = {}

    script = conversation(a.script)[: a.limit] if a.script else []
    gave_up: dict[int, tuple[list, float]] = {}  # message_no -> what an unsuccessful recovery tried

    def emit_recovery(message_no: int, passes: list, ok: bool, ms: float) -> None:
        view = safe(recover_view, tok, passes, delivered[message_no], ok, ms)
        if view is not None:
            report.emit("recover", msg=message_no, **view)

    def on_recover(action, results) -> None:
        if not report.viewer or action.equations is None:
            return
        ms = max((r.elapsed_ms for r in results.values()), default=0.0)
        if action.message_no in delivered:
            emit_recovery(action.message_no, recoverer.passes, ok=True, ms=ms)
        else:
            gave_up[action.message_no] = (recoverer.passes, ms)

    def on_ready(index: int, text: str) -> None:
        view = safe(layout_view, tok, text, HybridFormat()) if report.viewer else None
        if view is not None:
            # A side numbers its own messages from 0, and the two sides take turns.
            report.emit("ready", msg=index // 2, index=index, total=len(script), **view)

    host = UdpHost(endpoint, sock, (ADDR, proxy), recoverer, on_event=on_event, on_recover=on_recover,
                   on_packet=activity.touch if activity else None)
    if warm:
        warm.start()

    def send(text: str) -> None:
        if activity:
            activity.touch()
        no = host.send(text)
        sent_at[no] = host.clock()
        print(f"→ [{name}] message {no} sent", flush=True)
        report.emit("sent", msg=no)

    if a.script:
        # Stay long enough after the end to answer probes for an ACK that got lost.
        quiet = 3 * (timing.answer_ms + timing.recover_ms)
        play(host, name, script, send, a.timeout * 1000, quiet,
             control=control, step=a.step, on_ready=on_ready)
    else:
        interactive(host, name, send)
    if warm:
        warm.stop()


def _count(host: UdpHost, kind) -> int:
    return sum(isinstance(e, kind) for _, e in host.events)


def peer_messages_done(host) -> int:
    """Peer messages that are over for this side: delivered, or given up on."""
    return _count(host, Deliver) + sum(isinstance(e, Failed) and not e.sending for _, e in host.events)


def linger(host: UdpHost, quiet_ms: float, cap_ms: float) -> None:
    """Keep answering until nothing has arrived for quiet_ms (at most cap_ms).

    If our last ACK was lost, the peer probes; leaving at once would make it give up on a
    message we already have and report a false failure."""
    end = host.clock() + cap_ms
    while host.clock() - host.last_rx < quiet_ms and host.clock() < end:
        host.step(20.0)


def _nexts(control) -> int:
    """How many "next" commands the browser view sent since the last look."""
    count = 0
    while control is not None:
        try:
            data, _ = control.recvfrom(2048)
        except (BlockingIOError, InterruptedError):
            break
        try:
            count += json.loads(data).get("cmd") == "next"
        except (ValueError, AttributeError):
            continue
    return count


def play(host: UdpHost, name: str, messages: list[str], send, timeout_ms: float, quiet_ms: float = 300.0,
         control=None, step: bool = False, on_ready=None) -> None:
    """With step, a message goes only when a "next" command arrives while it is ready to send.
    The browser view sends "next" only to the side whose turn it is; one that arrives while
    this side is not ready is dropped. on_ready(index, text) is called once when a message may go."""
    if control is not None:
        control.setblocking(False)
    mine = [i for i in range(len(messages)) if (i % 2 == 0) == (name == "A")]
    peer_total = len(messages) - len(mine)
    queue = list(mine)
    announced = None  # the message on_ready was last called for

    def done() -> bool:
        finished = _count(host, Acked) + sum(isinstance(e, Failed) and e.sending for _, e in host.events)
        return not queue and finished >= len(mine) and peer_messages_done(host) >= peer_total

    end = host.clock() + timeout_ms
    while not done():
        # With step the presenter sets the pace, and both sides wait for as long as they talk.
        if not step and host.clock() > end:
            raise SystemExit(f"[{name}] script did not finish in time")
        # Message i may go once every peer message before it is over (delivered or failed).
        # Limit: a message the peer's sender gave up on never arrives here; then this side
        # waits until --timeout, or with --step until it is stopped.
        asked = _nexts(control) if step else 0
        ready = bool(queue) and peer_messages_done(host) >= sum(1 for j in range(queue[0]) if j not in mine)
        if ready and on_ready and announced != queue[0]:
            announced = queue[0]
            on_ready(announced, messages[announced])
        if ready and (not step or asked):
            send(messages[queue.pop(0)])
        host.step(20.0)
    host.last_rx = host.clock()
    linger(host, quiet_ms, cap_ms=60_000.0)


def interactive(host: UdpHost, name: str, send) -> None:
    print(f"[{name}] type a line and press Enter (Ctrl-D to quit)", flush=True)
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
