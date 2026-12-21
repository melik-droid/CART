"""A lossy, slow link between two UDP agents.

Each direction is a Channel: every packet takes one frame, frames go one after another, and
a packet arrives half an RTT after its frame is sent, unless the loss model drops its slot.
"""
from __future__ import annotations

import heapq
import select
import threading
from collections.abc import Callable

from ..core.packet import DataPacket, decode
from ..sim.loss import LossModel


class Channel:
    """One direction of the link. Pure: the caller gives the time."""

    def __init__(self, loss: LossModel, rtt_ms: float, frame_ms: float) -> None:
        self.loss = loss
        self.rtt_ms = rtt_ms
        self.frame_ms = frame_ms
        self.slots = 0
        self._free_at = 0.0  # when the transmitter is free again

    def admit(self, now: float, lost: bool | None = None) -> float | None:
        """Delivery time of a packet handed over at `now`, or None if it is lost.

        A lost packet still uses its frame, as on a real link. `lost` overrides the loss model
        (the selected demo mode decides itself)."""
        sent = max(now, self._free_at) + self.frame_ms
        self._free_at = sent
        slot = self.slots
        self.slots += 1
        if (self.loss.lost(slot) if lost is None else lost):
            return None
        return sent + self.rtt_ms / 2


def describe(data: bytes) -> dict:
    """What the view needs to know about a packet; kind is "data", "control" or "malformed"."""
    try:
        p = decode(data)
    except ValueError:
        return {"kind": "malformed"}
    if isinstance(p, DataPacket):
        h = p.header
        return {"kind": "data", "msg": h.message_no, "pkt": h.packet_no, "parity_packets": h.parity_packets}
    return {"kind": "control", "msg": p.message_no, "control": p.type.name}


class SelectedLoss:
    """Drops the chosen packet numbers of every message, the first time each is seen.

    Retransmissions and control packets pass, so every message still completes."""

    def __init__(self, drop: set[int]) -> None:
        self.drop = set(drop)
        self._seen: set[tuple[str, int, int]] = set()

    def decide(self, direction: str, data: bytes) -> bool:
        info = describe(data)
        if info["kind"] != "data":
            return False
        key = (direction, info["msg"], info["pkt"])
        if key in self._seen:
            return False
        self._seen.add(key)
        return info["pkt"] in self.drop


class Proxy:
    """Forwards datagrams between two agents through one Channel per direction."""

    def __init__(
        self,
        a_side,
        b_side,
        a_addr: tuple[str, int],
        b_addr: tuple[str, int],
        loss_ab: LossModel,
        loss_ba: LossModel,
        rtt_ms: float,
        frame_ms: float,
        log: Callable[[str], None] = print,
        clock: Callable[[], float] | None = None,
        selected: SelectedLoss | None = None,
        mode: str = "random",
        reporter=None,
        control=None,
    ) -> None:
        from .host import monotonic_ms

        self.selected = selected
        self.mode = mode if selected else "random"
        self.reporter = reporter
        self.control = control
        self._seen: set[tuple[str, int, int]] = set()
        if control is not None:
            control.setblocking(False)

        self.a_side, self.b_side = a_side, b_side
        self.a_addr, self.b_addr = a_addr, b_addr
        self.ab = Channel(loss_ab, rtt_ms, frame_ms)
        self.ba = Channel(loss_ba, rtt_ms, frame_ms)
        self.log = log
        self.clock = clock or monotonic_ms
        self._queue: list[tuple[float, int, object, tuple[str, int], bytes]] = []
        self._count = 0
        for s in (a_side, b_side):
            s.setblocking(False)

    def step(self, max_wait_ms: float) -> None:
        now = self.clock()
        wait = max_wait_ms if not self._queue else max(0.0, min(max_wait_ms, self._queue[0][0] - now))
        watched = [self.a_side, self.b_side] + ([self.control] if self.control is not None else [])
        ready, _, _ = select.select(watched, [], [], wait / 1000)
        for sock in ready:
            if sock is self.control:
                self._on_control()
                continue
            while True:
                try:
                    data, _ = sock.recvfrom(2048)
                except (BlockingIOError, InterruptedError):
                    break
                if sock is self.a_side:
                    self._admit(self.ab, data, self.b_side, self.b_addr, "A→B")
                else:
                    self._admit(self.ba, data, self.a_side, self.a_addr, "B→A")
        now = self.clock()
        while self._queue and self._queue[0][0] <= now:
            _, _, sock, addr, data = heapq.heappop(self._queue)
            sock.sendto(data, addr)

    def run(self, stop: threading.Event | None = None) -> None:
        while stop is None or not stop.is_set():
            self.step(50.0)

    def _on_control(self) -> None:
        import json

        while True:
            try:
                data, _ = self.control.recvfrom(2048)
            except (BlockingIOError, InterruptedError):
                return
            try:
                cmd = json.loads(data)
            except ValueError:
                continue
            if cmd.get("cmd") == "loss" and cmd.get("mode") in ("selected", "random"):
                if cmd["mode"] == "selected" and self.selected is None:
                    continue
                self.mode = cmd["mode"]
                self.log(f"loss mode: {self.mode}")
                if self.reporter:
                    self.reporter.emit("mode", **self.mode_view())

    def mode_view(self) -> dict:
        return {"loss": self.mode, "rate": getattr(self.ab.loss, "rate", 0.0),
                "drop": sorted(self.selected.drop) if self.selected else []}

    def delivery(self, channel: Channel, label: str, data: bytes) -> float | None:
        """When the packet arrives, or None if dropped. In selected mode only the chosen packets
        are lost, never by chance; in random mode the loss model decides. Both modes record what
        was seen, so a switch to selected mode does not drop a retransmission."""
        chosen = self.selected.decide(label, data) if self.selected is not None else False
        if self.mode == "selected" and self.selected is not None:
            return channel.admit(self.clock(), lost=chosen)
        return channel.admit(self.clock())

    def _admit(self, channel: Channel, data: bytes, sock, addr, label: str) -> None:
        at = self.delivery(channel, label, data)
        slot = channel.slots - 1
        if self.reporter:
            info = describe(data)
            key = (label, info.get("msg", -1), info.get("pkt", -1))
            retry = info["kind"] == "data" and key in self._seen
            self._seen.add(key)
            self.reporter.emit("packet", dir=label, dropped=at is None, retry=retry, **info)
        if at is None:
            self.log(f"{label} packet {slot:4d} ({len(data):3d} B)  LOST")
            return
        self.log(f"{label} packet {slot:4d} ({len(data):3d} B)  passed")
        self._count += 1
        heapq.heappush(self._queue, (at, self._count, sock, addr, data))


def main(argv=None) -> None:
    import argparse
    import socket

    from ..sim.loss import GilbertElliott, IndependentLoss

    p = argparse.ArgumentParser(prog="python -m cart.udp.proxy")
    p.add_argument("--a-port", type=int, default=9000, help="where agent A sends")
    p.add_argument("--b-port", type=int, default=9002, help="where agent B sends")
    p.add_argument("--a-peer", type=int, default=9001, help="agent A's port")
    p.add_argument("--b-peer", type=int, default=9003, help="agent B's port")
    p.add_argument("--loss", type=float, default=0.1)
    p.add_argument("--burst", type=float, default=0.0, help="mean burst length; 0: independent losses")
    p.add_argument("--rtt", type=float, default=600.0)
    p.add_argument("--rate", type=float, default=26_000.0)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--mode", choices=["random", "selected"], default="random",
                   help="selected: drop the --drop packet numbers of every message once (demo)")
    p.add_argument("--drop", default="1,2", help="packet numbers dropped in selected mode")
    p.add_argument("--viewer", type=int, help="UDP port of the browser view (cart.udp.web)")
    p.add_argument("--control", type=int, help="UDP port for commands from the browser view")
    a = p.parse_args(argv)

    def loss(seed: int):
        return GilbertElliott(a.loss, a.burst, seed) if a.burst else IndependentLoss(a.loss, seed)

    socks = []
    for port in (a.a_port, a.b_port):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", port))
        socks.append(s)
    print(f"proxy: loss {a.loss * 100:g}%, burst {a.burst:g}, RTT {a.rtt:g} ms, {a.rate:g} bps", flush=True)
    from .events import Reporter

    control = None
    if a.control:
        control = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        control.bind(("127.0.0.1", a.control))
    selected = SelectedLoss({int(x) for x in a.drop.split(",") if x.strip()})
    proxy = Proxy(socks[0], socks[1], ("127.0.0.1", a.a_peer), ("127.0.0.1", a.b_peer),
                  loss(a.seed), loss(a.seed + 1), a.rtt, 85 * 8000 / a.rate,
                  log=lambda line: print(line, flush=True), selected=selected, mode=a.mode,
                  reporter=Reporter("proxy", ("127.0.0.1", a.viewer) if a.viewer else None), control=control)
    if proxy.reporter:
        proxy.reporter.emit("mode", **proxy.mode_view())
    try:
        proxy.run()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
