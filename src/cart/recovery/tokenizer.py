"""ModernBERT tokenizer with exact flags: B's implementation of cart.interface.Tokenizer."""
from __future__ import annotations

import unicodedata
from collections.abc import Sequence

from tokenizers import Tokenizer as _HFTokenizer

from .exact import find_exact_spans

MODEL_NAME = "answerdotai/ModernBERT-large"


class ModernBertTokenizer:
    """Splits a message into (token_id, is_exact) pairs with the masked LM's own tokenizer.

    The message is tokenized in one piece; a token that shares even one character with an
    exact field is exact as a whole, so exact boundaries always fall on token boundaries.
    """

    def __init__(self, caps_exact: bool = True) -> None:
        self.caps_exact = caps_exact
        self._tok = _HFTokenizer.from_pretrained(MODEL_NAME)
        # Text like "[MASK]" in a message is ordinary text, never a special token.
        self._tok.encode_special_tokens = True

    def tokenize_message(self, message: str) -> list[tuple[int, bool]]:
        text = unicodedata.normalize("NFC", message)
        enc = self._tok.encode(text, add_special_tokens=False)
        spans = find_exact_spans(text, self.caps_exact)
        return [(i, any(s < b and a < e for a, b in spans)) for i, (s, e) in zip(enc.ids, enc.offsets)]

    def decode(self, token_ids: Sequence[int]) -> str:
        return self._tok.decode(list(token_ids), skip_special_tokens=False)
