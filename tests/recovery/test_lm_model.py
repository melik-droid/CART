import pytest

pytest.importorskip("torch")
pytest.importorskip("transformers")

from cart.recovery.lm import MaskedLM  # noqa: E402
from cart.recovery.tokenizer import ModernBertTokenizer  # noqa: E402


def test_real_model_predicts_obvious_word():
    lm = MaskedLM()  # downloads the model once
    tok = ModernBertTokenizer()
    ids = [t for t, _ in tok.tokenize_message("The capital of France is Paris.")]
    i = ids.index(tok.tokenize_message(" Paris")[0][0])
    p = lm.predict([None if j == i else t for j, t in enumerate(ids)], [i], [])
    assert max(p.candidates[0], key=p.candidates[0].get) == ids[i]
    assert len(p.candidates[0]) == 100
    assert not set(p.candidates[0]) & set(lm.scorer.banned_ids)
