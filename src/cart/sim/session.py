"""Simulator driver: carries out an endpoint's actions on the virtual clock."""
from __future__ import annotations

from typing import Any

from ..core.endpoint import Endpoint
from ..core.events import Action, Recover, Send
from .clock import Simulator, Timer
from .link import Link, LinkConfig
from .loss import LossModel


class SimHost:
    """Runs one endpoint. Everything but Send and Recover is kept in `events` with its time.

    recoverer: a cart.interface.Recoverer; with CART + FEC one that also has `solve`.
    """

    def __init__(self, sim: Simulator, endpoint: Endpoint, recoverer: Any = None) -> None:
        self.sim = sim
        self.endpoint = endpoint
        self.recoverer = recoverer
        self.link: Link | None = None  # towards the other host; set by connect()
        self.events: list[tuple[float, Action]] = []
        self._timer: Timer | None = None

    def send(self, message: str) -> int:
        number, actions = self.endpoint.send(message, self.sim.now)
        self._do(actions)
        return number

    def receive(self, data: bytes) -> None:
        self._do(self.endpoint.on_packet(data, self.sim.now))

    def _do(self, actions: list[Action]) -> None:
        for action in actions:
            if isinstance(action, Send):
                assert self.link is not None, "connect() the hosts first"
                self.link.send(action.data)
            elif isinstance(action, Recover):
                assert self.recoverer is not None, "this policy needs a recoverer"
                if action.equations is not None:
                    results = self.recoverer.solve(action.equations, action.history)
                else:
                    results = self.recoverer.recover(
                        action.tokens, action.missing, action.history, action.digests
                    )
                elapsed = max((r.elapsed_ms for r in results.values()), default=0.0)
                self.sim.after(elapsed, self._recovered, action.message_no, results)
            else:
                self.events.append((self.sim.now, action))
        self._set_timer()

    def _recovered(self, message_no: int, results: dict) -> None:
        self._do(self.endpoint.on_recovered(message_no, results, self.sim.now))

    def _timeout(self) -> None:
        self._do(self.endpoint.on_timer(self.sim.now))

    def _set_timer(self) -> None:
        if self._timer:
            self._timer.cancel()
        at = self.endpoint.next_timeout()
        self._timer = None if at is None else self.sim.at(max(at, self.sim.now), self._timeout)


def connect(
    sim: Simulator, a: SimHost, b: SimHost, config: LinkConfig, loss_ab: LossModel, loss_ba: LossModel
) -> None:
    """Join two hosts with one link per direction."""
    a.link = Link(sim, config, loss_ab, b.receive)
    b.link = Link(sim, config, loss_ba, a.receive)
