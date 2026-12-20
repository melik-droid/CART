"""One agent's side of a conversation: text in, text out. Both directions share the history."""
from __future__ import annotations

from collections import deque
from dataclasses import replace

from ..interface import Result, Tokenizer
from .events import Action, Deliver, Recover, Timing
from .packet import DataPacket, decode
from .packetizer import Format, PacketConfig
from .receiver import GapPolicy, Receiver, recover_first
from .sender import Sender

HISTORY_MESSAGES = 100  # the recoverer itself uses only the newest ~250 tokens


class Endpoint:
    """Used by every driver. See events.py for what a driver has to do.

    Messages are delivered as soon as they are complete, also before an older one.
    """

    def __init__(
        self,
        tokenizer: Tokenizer,
        config: Format = PacketConfig(),
        timing: Timing = Timing(),
        policy: GapPolicy = recover_first,
        first_message_no: int = 0,
    ) -> None:
        self.tokenizer = tokenizer
        self.sender = Sender(config, timing, first_message_no)
        self.receiver = Receiver(config, timing, policy)
        # Messages this side knows for certain: its own, and verified ones from the other side.
        self.history: deque[str] = deque(maxlen=HISTORY_MESSAGES)
        self.malformed = 0

    def send(self, message: str, now: float) -> tuple[int, list[Action]]:
        tokens = self.tokenizer.tokenize_message(message)
        number, actions = self.sender.send(tokens, now)
        self.history.append(self.tokenizer.decode([t for t, _ in tokens]))
        return number, actions

    def on_packet(self, data: bytes, now: float) -> list[Action]:
        """A packet that makes no sense is counted and dropped, as if it had been lost."""
        try:
            packet = decode(data)
            if not isinstance(packet, DataPacket):
                return self.sender.on_control(packet, now)
            return self._finish(self.receiver.on_data(packet, now))
        except ValueError:
            self.malformed += 1
            return []

    def on_recovered(self, message_no: int, results: dict[int, Result], now: float) -> list[Action]:
        return self._finish(self.receiver.on_recovered(message_no, results, now))

    def next_timeout(self) -> float | None:
        times = [self.sender.next_timeout(), self.receiver.next_timeout()]
        return min((t for t in times if t is not None), default=None)

    def on_timer(self, now: float) -> list[Action]:
        return self.sender.on_timer(now) + self._finish(self.receiver.on_timer(now))

    def _finish(self, actions: list[Action]) -> list[Action]:
        """Add what only this level knows: text and history."""
        out: list[Action] = []
        for action in actions:
            if isinstance(action, Deliver):
                action = replace(action, text=self.tokenizer.decode(action.tokens))
                self.history.append(action.text)
            elif isinstance(action, Recover):
                action = replace(action, history=list(self.history))
            out.append(action)
        return out
