from cart.fakes import FakeTokenizer
from cart.recovery.lm import MaskedLM, Prediction, Specials


class FakeScorer:
    name = "fake"
    specials = Specials(cls=1, sep=2, mask=3)
    max_len = 64
    machine = "fake-gpu"

    def __init__(self):
        self.calls = 0
        self.last_input = None

    def score(self, input_ids, mask_indices, top_k):
        self.calls += 1
        self.last_input = list(input_ids)
        return [{100 + i: -0.5, 200: -1.0} for i in range(len(mask_indices))]


def test_predict_returns_candidates_in_positions_order():
    lm = MaskedLM(scorer=FakeScorer(), tokenizer=FakeTokenizer())
    p = lm.predict([20, None, None], [2, 1], ["hello there"])
    assert p.candidates == [{100: -0.5, 200: -1.0}, {101: -0.5, 200: -1.0}]
    assert p.elapsed_ms >= 0


def test_second_call_uses_cache():
    s = FakeScorer()
    lm = MaskedLM(scorer=s, tokenizer=FakeTokenizer())
    a = lm.predict([20, None], [1], ["hi"])
    b = lm.predict([20, None], [1], ["hi"])
    assert s.calls == 1 and a == b  # same candidates and the stored elapsed_ms


def test_cache_key_includes_history():
    s = FakeScorer()
    lm = MaskedLM(scorer=s, tokenizer=FakeTokenizer())
    lm.predict([20, None], [1], ["hi"])
    lm.predict([20, None], [1], ["bye"])
    assert s.calls == 2


def test_cache_persists_across_instances(tmp_path):
    f = tmp_path / "lm.sqlite"
    tok = FakeTokenizer()
    a = MaskedLM(scorer=FakeScorer(), tokenizer=tok, cache_path=f).predict([None, 21], [0], [])
    s2 = FakeScorer()
    b = MaskedLM(scorer=s2, tokenizer=tok, cache_path=f).predict([None, 21], [0], [])
    assert s2.calls == 0 and a == b


def test_no_positions_skips_model():
    s = FakeScorer()
    assert MaskedLM(scorer=s, tokenizer=FakeTokenizer()).predict([20, 21], [], ["x"]) == Prediction([], 0.0)
    assert s.calls == 0


def test_history_budget_applied():
    s = FakeScorer()
    lm = MaskedLM(scorer=s, tokenizer=FakeTokenizer(), history_tokens=2)
    lm.predict([None], [0], ["a b c d"])
    assert len(s.last_input) == 1 + 2 + 1 + 1  # cls + 2 history + mask + sep


def test_cache_records_machine_per_entry(tmp_path):
    f = tmp_path / "lm.sqlite"
    tok = FakeTokenizer()
    MaskedLM(scorer=FakeScorer(), tokenizer=tok, cache_path=f).predict([None, 21], [0], [])
    other = FakeScorer()
    other.machine = "other-gpu"
    lm = MaskedLM(scorer=other, tokenizer=tok, cache_path=f)
    lm.predict([None, 21], [0], [])  # hit: still counted for the first machine
    lm.predict([None, 22], [0], [])  # miss: measured on the second machine
    assert lm.cache_machines() == {"fake-gpu": 1, "other-gpu": 1}
