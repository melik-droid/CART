"""UDP driver: the real-time twin of cart.sim.session.SimHost.

One select loop, no threads. A recovery call blocks the loop for as long as the model runs;
packets arriving meanwhile wait in the socket buffer, so the elapsed time is real.
"""
from __future__ import annotations

import select
import socket
import time
from collections.abc import Callable

from ..core.endpoint import Endpoint
from ..core.events import Action, Recover, Send
from ..core.packet import DataPacket, decode

MAX_DATAGRAM = 2048


def monotonic_ms() -> float:
    return time.monotonic() * 1000


class UdpHost:
    """Runs one endpoint over a UDP socket. Deliver, Acked and Failed are kept in `events`."""

    def __init__(
        self,
        endpoint: Endpoint,
        sock: socket.socket,
        peer: tuple[str, int],
        recoverer=None,
        clock: Callable[[], float] = monotonic_ms,
        on_event: Callable[[float, Action], None] | None = None,
        on_recover: Callable[[Recover, dict], None] | None = None,
        on_packet: Callable[[], None] | None = None,
    ) -> None:
        self.endpoint = endpoint
        self.sock = sock
        self.peer = peer
        self.recoverer = recoverer
        self.clock = clock
        self.on_event = on_event
        self.on_recover = on_recover  # called after the result is handed back (for the browser view)
        self.on_packet = on_packet  # called for every datagram that comes in
        self.events: list[tuple[float, Action]] = []
        self.recovered: dict[int, set[int]] = {}  # message_no -> token positions the LM filled
        self.first_seen: dict[int, float] = {}  # message_no -> arrival of its first data packet
        self.last_rx = clock()  # when the last datagram came in
        self.sock.setblocking(False)

    def send(self, text: str) -> int:
        number, actions = self.endpoint.send(text, self.clock())
        self._do(actions)
        return number

    def step(self, max_wait_ms: float) -> None:
        """One round: wait for a packet or the next timer, at most max_wait_ms."""
        wait = max_wait_ms
        at = self.endpoint.next_timeout()
        if at is not None:
            wait = min(wait, max(0.0, at - self.clock()))
        ready, _, _ = select.select([self.sock], [], [], wait / 1000)
        if ready:
            while True:
                try:
                    data, _ = self.sock.recvfrom(MAX_DATAGRAM)
                except (BlockingIOError, InterruptedError):
                    break
                now = self.clock()
                self.last_rx = now
                if self.on_packet:
                    self.on_packet()
                try:
                    packet = decode(data)
                    if isinstance(packet, DataPacket):
                        self.first_seen.setdefault(packet.header.message_no, now)
                except ValueError:
                    pass  # the endpoint counts it as malformed
                self._do(self.endpoint.on_packet(data, now))
        at = self.endpoint.next_timeout()
        if at is not None and at <= self.clock():
            self._do(self.endpoint.on_timer(self.clock()))

    def run_until(self, done: Callable[[], bool], timeout_ms: float) -> bool:
        end = self.clock() + timeout_ms
        while not done() and self.clock() < end:
            self.step(min(50.0, end - self.clock()))
        return done()

    def _do(self, actions: list[Action]) -> None:
        for action in actions:
            if isinstance(action, Send):
                self.sock.sendto(action.data, self.peer)
            elif isinstance(action, Recover):
                if self.recoverer is None:
                    raise RuntimeError("the endpoint asked for recovery but this host has no recoverer")
                if action.equations is not None:  # CART + FEC: parity equations instead of digests
                    results = self.recoverer.solve(action.equations, action.history)
                else:
                    results = self.recoverer.recover(action.tokens, action.missing, action.history, action.digests)
                filled = self.recovered.setdefault(action.message_no, set())
                for block, result in results.items():
                    if result.tokens is not None:
                        filled.update(action.missing[block])
                # The model's time has really passed: hand the result back at once.
                self._do(self.endpoint.on_recovered(action.message_no, results, self.clock()))
                if self.on_recover:
                    self.on_recover(action, results)
            else:
                now = self.clock()
                self.events.append((now, action))
                if self.on_event:
                    self.on_event(now, action)
