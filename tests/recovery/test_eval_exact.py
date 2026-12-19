from cart.recovery.eval_exact import evaluate


def test_evaluate_counts():
    rows = [{"text": "pay $5 to Bob", "exact": ["$5"]}, {"text": "id 77 ok", "exact": []}]
    r = evaluate(rows)
    assert r["labeled_chars"] == 2 and r["missed_chars"] == 0 and r["extra_chars"] == 2


def test_evaluate_counts_every_standalone_occurrence():
    rows = [{"text": "step 1 then 1 more, not 10", "exact": ["1"]}]
    r = evaluate(rows)
    assert r["labeled_chars"] == 2 and r["missed_chars"] == 0 and r["extra_chars"] == 2  # "10" is extra


def test_evaluate_reports_missed_examples():
    rows = [{"text": "order abcdef cancelled", "exact": ["abcdef"]}]
    r = evaluate(rows)
    assert r["missed_chars"] == 6 and r["missed_examples"] == [("order abcdef cancelled", "abcdef")]
