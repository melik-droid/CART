import pytest

pytest.importorskip("tokenizers")

from cart.core.events import Deliver, ReceiveStats  # noqa: E402
from cart.recovery.tokenizer import ModernBertTokenizer  # noqa: E402
from cart.udp.display import render, segments, summary_line  # noqa: E402

GREEN, RESET = "\033[32m", "\033[0m"


@pytest.fixture(scope="module")
def tok():
    return ModernBertTokenizer()


def test_render_plain_equals_text(tok):
    text = "Sensor WX-114 at -6.4 °C, çalışıyor 🙂 ok"
    ids = [t for t, _ in tok.tokenize_message(text)]
    assert "".join(segments(tok, ids)) == tok.decode(ids)
    assert render(tok, ids, set(), color=False) == tok.decode(ids)
    colored = render(tok, ids, {0, 1})
    assert GREEN in colored and colored.replace(GREEN, "").replace(RESET, "") == tok.decode(ids)


def test_summary_line():
    d = Deliver(3, [1, 2], ReceiveStats(requests=0, blocks_recovered=2))
    line = summary_line(d, 812.4, 2)
    assert "812 ms" in line and "kurtarılan blok: 2" in line and "beklemeden" in line


class SplitBytes:
    """Decodes like a byte-level tokenizer: a half character shows as U+FFFD until completed."""

    pieces = [b"a", "\u00e7".encode()[:1], "\u00e7".encode()[1:], b"b"]

    def decode(self, ids):
        return b"".join(self.pieces[i] for i in ids).decode("utf-8", errors="replace")


def test_segments_join_when_a_character_is_split_over_tokens():
    tok = SplitBytes()
    parts = segments(tok, [0, 1, 2, 3])
    assert "".join(parts) == "a\u00e7b" and "\ufffd" not in "".join(parts)
