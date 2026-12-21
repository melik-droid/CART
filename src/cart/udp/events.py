"""Demo events for the browser view: one JSON object per UDP datagram, fire and forget.

Every event has src ("A", "B" or "proxy"), type and t (monotonic ms). The agents and the proxy
keep running when nobody listens.
"""
from __future__ import annotations

import json
import socket
import time


class Reporter:
    def __init__(self, src: str, viewer: tuple[str, int] | None) -> None:
        self.src = src
        self.viewer = viewer
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM) if viewer else None
        if self._sock is not None:  # macOS sends at most 9 KB per datagram without this
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65535)

    def emit(self, type: str, **fields) -> None:
        if self._sock is None:
            return
        event = {"src": self.src, "type": type, "t": time.monotonic() * 1000, **fields}
        try:
            self._sock.sendto(json.dumps(event).encode(), self.viewer)
        except OSError:
            pass  # the view is optional; never disturb the protocol
