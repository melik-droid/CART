"""Contract between role A (protocol, Alperen) and role B (recovery, Melik).

Agreed in docs/GOREV_DAGILIMI.md ("Arayüz"). Change it only together: both sides depend on it.

Sender:   message --Tokenizer.tokenize_message--> (token_id, is_exact) list --packetizer--> packets
Receiver: packets with gaps --Recoverer.recover--> recovered packets --Tokenizer.decode--> message

The digest helpers live here because the sender computes digests and B's search checks
candidates against them: both must use exactly the same function.
"""
from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

DIGEST_BYTES = 4
MESSAGE_HASH_BYTES = 8
MAX_TOKEN_ID = 0xFFFF  # token ids travel as 2 bytes


@dataclass(frozen=True)
class Result:
    """Recovery result for one lost packet."""

    tokens: list[int] | None  # the packet's tokens in the order of its missing positions; None if not recovered
    # Model and search time from the start of the recover() call until this result.
    # The call as a whole takes the largest value; the simulator adds that to its clock.
    elapsed_ms: float
    confidence: float  # 0..1


class Tokenizer(Protocol):
    """Implemented by B with the masked LM's own tokenizer."""

    def tokenize_message(self, message: str) -> list[tuple[int, bool]]:
        """Split a message into (token_id, is_exact) pairs.

        Exact fields (IDs, dates, amounts, URLs) are never predicted; their boundaries
        fall on token boundaries. No special tokens. The text is NFC-normalised first.
        """
        ...

    def decode(self, token_ids: Sequence[int]) -> str:
        """Inverse of tokenize_message: decode(ids of tokenize_message(m)) == NFC(m)."""
        ...


class Recoverer(Protocol):
    """Implemented by B (masked LM + digest search); A uses a fake until then."""

    def recover(
        self,
        tokens: Sequence[int | None],
        missing: dict[int, list[int]],
        history: Sequence[str],
        digests: dict[int, bytes],
    ) -> dict[int, Result]:
        """Try to recover every lost packet of one message.

        tokens:  all tokens of the message in text order, None where missing
        missing: packet number -> its missing token positions (indices into tokens)
        history: previous verified messages, oldest first
        digests: packet number -> digest; packets whose digest was also lost are absent
        returns: one Result per packet number in missing. A Result with tokens is only
                 returned when packet_digest matches, so it is never knowingly wrong.
        """
        ...


def _pack_ids(token_ids: Sequence[int]) -> bytes:
    for t in token_ids:
        if not 0 <= t <= MAX_TOKEN_ID:
            raise ValueError(f"token id {t} does not fit in 2 bytes")
    return b"".join(t.to_bytes(2, "big") for t in token_ids)


def packet_digest(packet_no: int, token_ids: Sequence[int]) -> bytes:
    """4-byte digest of one text packet: packet number and its token ids."""
    data = packet_no.to_bytes(1, "big") + _pack_ids(token_ids)
    return hashlib.blake2b(data, digest_size=DIGEST_BYTES).digest()


def message_hash(token_ids: Sequence[int]) -> bytes:
    """8-byte hash of the whole message, to catch a wrong accept the digests missed."""
    return hashlib.blake2b(_pack_ids(token_ids), digest_size=MESSAGE_HASH_BYTES).digest()
