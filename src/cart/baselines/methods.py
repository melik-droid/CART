"""The rivals and CART + FEC, ready for cart.sim.experiment.run.

The rivals use CART's own sender and receiver, with recovery switched off. Small packets carry as many
tokens as a CART text packet, full ones fill the 85-byte frame.
"""
from __future__ import annotations

from dataclasses import replace

from ..core.endpoint import Endpoint
from ..core.events import Timing
from ..core.packet import PLAIN_HEADER_BYTES, TOKEN_BYTES
from ..core.packetizer import PacketConfig
from ..core.receiver import recover_first, request_only
from ..interface import Tokenizer
from ..sim.experiment import Method
from .hybrid import HybridFormat
from .plain import Budget, PlainFormat, Tokens, cart_frames, digest_budget

_CART = PacketConfig()
SMALL = _CART.block_tokens * _CART.blocks_per_packet
FULL = (_CART.frame_bytes - PLAIN_HEADER_BYTES) // TOKEN_BYTES


def rival(name: str, format_: PlainFormat) -> Method:
    def endpoint(tokenizer: Tokenizer, timing: Timing) -> Endpoint:
        # Nothing to recover, so the sender need not allow time for it.
        return Endpoint(tokenizer, format_, replace(timing, recover_ms=0.0), request_only)

    return Method(name, endpoint)


TCP_SMALL = rival("tcp-small", PlainFormat(SMALL))
TCP_FULL = rival("tcp-full", PlainFormat(FULL))
ONE_PACKET = rival("one-packet", PlainFormat(None))
XOR_SMALL = rival("xor-small", PlainFormat(SMALL, digest_budget, "xor"))
XOR_FULL = rival("xor-full", PlainFormat(FULL, digest_budget, "xor"))
RS_SMALL = rival("rs-small", PlainFormat(SMALL, digest_budget, "rs"))
RS_FULL = rival("rs-full", PlainFormat(FULL, digest_budget, "rs"))
# Strongest rival: as many frames as CART, all the spare ones used for parity.
RS_EQUAL = rival("rs-equal", PlainFormat(FULL, cart_frames, "rs"))

RIVALS = [TCP_SMALL, TCP_FULL, ONE_PACKET, XOR_SMALL, XOR_FULL, RS_SMALL, RS_FULL, RS_EQUAL]


def fixed_parity(packets: int) -> Budget:
    """The same number of parity packets for every message."""

    def budget(tokens: Tokens, data_packets: int, packet_bytes: int) -> int:
        return packets

    return budget


def hybrid(name: str, format_: HybridFormat, use_model: bool = True) -> Method:
    """CART + FEC. Needs a recovery with `solve`: cart.baselines.solver.parity_recovery(lm)."""

    def endpoint(tokenizer: Tokenizer, timing: Timing) -> Endpoint:
        if not use_model:
            return Endpoint(tokenizer, format_, replace(timing, recover_ms=0.0), request_only)
        return Endpoint(tokenizer, format_, timing, recover_first)

    return Method(name, endpoint)


# CART + FEC, each next to the rival with the same parity budget: rs-full, rs-2, rs-equal.
RS_2 = rival("rs-2", PlainFormat(FULL, fixed_parity(2), "rs"))
CART_FEC = hybrid("cart-fec", HybridFormat(digest_budget))
CART_FEC_2 = hybrid("cart-fec-2", HybridFormat(fixed_parity(2)))
CART_FEC_EQUAL = hybrid("cart-fec-equal", HybridFormat(cart_frames))
