from cart.recovery.exact import find_exact_spans


def sub(text, spans):
    return [text[a:b] for a, b in spans]


def test_plain_text():
    assert find_exact_spans("Alice met Bob in Berlin today.") == []


def test_empty():
    assert find_exact_spans("") == []
    assert find_exact_spans("  \n ") == []


def test_numbers_dates_money():
    t = "Order 4821 ships on 2026-12-20, total $49.90."
    assert sub(t, find_exact_spans(t)) == ["4821", "2026-12-20", "$49.90"]


def test_strip_punctuation():
    t = "Due (2026-12-20); call +90-555-1234!"
    assert sub(t, find_exact_spans(t)) == ["2026-12-20", "+90-555-1234"]


def test_url_email_path():
    t = "See https://x.io/a?b=1, mail a.b@c.com or open src/main.py now"
    assert sub(t, find_exact_spans(t)) == ["https://x.io/a?b=1", "a.b@c.com", "src/main.py"]


def test_caps():
    t = "Use the API in USD"
    assert sub(t, find_exact_spans(t)) == ["API", "USD"]
    assert find_exact_spans(t, caps_exact=False) == []


def test_ids():
    t = "ticket A7F3-221 and 550e8400-e29b-41d4-a716-446655440000 and GPT-4"
    assert sub(t, find_exact_spans(t)) == ["A7F3-221", "550e8400-e29b-41d4-a716-446655440000", "GPT-4"]


def test_json_spaced():
    t = ('{"order_id": "A7F3-221", "status": "shipped", "eta": "2026-12-20", "items": 3, '
         '"express": true, "note": "Left at front door"}')
    assert sub(t, find_exact_spans(t)) == ["A7F3-221", "2026-12-20", "3"]


def test_compact_json():
    t = '{"items":3,"id":"A7F3","ok":false}'
    assert sub(t, find_exact_spans(t)) == ["3", "A7F3"]
