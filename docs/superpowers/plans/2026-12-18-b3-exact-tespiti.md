# B3 Exact Tespiti: Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Amaç:** `src/cart/interface.py` içindeki `Tokenizer` sözleşmesini ModernBERT tokenizer'ıyla uygulayan sınıf (`tokenize_message` ve `decode`), testleri ve exact kurallarının elle etiketlenmiş sette ölçümü.

**Mimari:** İki katman. `find_exact_spans` yalnızca metne bakar, kurallarla exact parçaların karakter aralıklarını bulur; tokenizer kullanmaz. `ModernBertTokenizer.tokenize_message` mesajı NFC ile normalleştirir, tek parça halinde tokenize eder ve bir exact aralıkla çakışan her token'ı exact sayar.

**Teknoloji:** Python 3.12, `tokenizers<1` (0.23; 1.0 sürümünün API'si farklı), `pytest`. İskelet Alperen'in (`pyproject.toml`); `tokenizers`, `lm` seçeneğindeki `transformers` ile zaten geliyor. Testler `torch` indirmeden `--with "tokenizers<1"` ile çalışır; `pyproject.toml` değiştirilmez.

**Tasarım:** [GOREV_DAGILIMI.md](../../GOREV_DAGILIMI.md), B3 bölümü ("Tasarım (18 Aralık 2026, Melik)").

## Genel kısıtlar

- Tokenizer: `answerdotai/ModernBERT-large`, `add_special_tokens=False`. Göndericiyle alıcı aynı tokenizer'ı kullanır.
- Exact: rakam içeren her parça, URL, e-posta, dosya yolu, tamamı büyük harfli kelime (en az 2 harf; ayar `caps_exact=True`).
- Exact değil: özel isimler, JSON anahtarları, JSON noktalaması, `true`/`false`/`null`, düz kelimeli değerler.
- Exact bir aralıkla en az bir karakteri çakışan token'ın tamamı exact.
- Kod `src/cart/recovery/`, testler `tests/recovery/` altında. `src/cart/interface.py` ve Alperen'in dosyaları değiştirilmez.
- Sözleşme: `decode(tokenize_message(m) numaraları) == NFC(m)`, özel token yok, token numarası 2 B'a sığar (`MAX_TOKEN_ID`).
- Bütün komutlar depo kökünden çalışır: `uv run --python 3.12 --extra dev --with "tokenizers<1" pytest tests/recovery -v`
- Kod, isimler ve yorumlar İngilizce; belgeler Türkçe.

## Dikkat edilecekler

1. **Türkçe karakter, emoji, birden fazla boşluk, satır sonu, NFC dışı yazım (`cafe\u0301`):** `decode(ids) == NFC(message)` birebir tutmalı; tutmazsa alıcı farklı metin kurar ve mesaj hash'i tutmaz. (Görev 2, `test_roundtrip`)
2. **Boşluksuz JSON** (`{"items":3,"id":"A7F3"}`): yalnızca değerler exact olmalı, anahtarlar değil. (Görev 1, `test_compact_json`)
3. **Noktalamaya yapışık exact parça** (`$49.90.`, `(2026-12-20)`): sondaki nokta ve parantez exact aralığa girmemeli, ama `$` girmeli. (Görev 1, `test_strip_punctuation`)
4. **Boş mesaj ve yalnızca boşluk:** hata vermeden `[]` dönmeli. (Görev 1 ve 2, `test_empty`)
5. **Exact aralığın sınırına değen token** (`Ġ$`, offset'i baştaki boşluğu da kapsar): exact sayılmalı. (Görev 2, `test_boundary_token`)

---

### Görev 1: Kurallarla exact aralıklar

**Dosyalar:**
- Oluştur: `src/cart/recovery/exact.py`
- Test: `tests/recovery/test_exact_spans.py`

**Arayüzler:**
- Üretir: `find_exact_spans(text: str, caps_exact: bool = True) -> list[tuple[int, int]]`. Karakter aralıkları `[start, end)`, sıralı, çakışmayan (çakışanlar birleştirilir).

- [ ] **Adım 1: Başarısız testleri yaz**

`sub(text, spans)` yardımcı fonksiyonu aralıkları alt metinlere çevirir.

```python
def test_plain_text():           assert find_exact_spans("Alice met Bob in Berlin today.") == []
def test_empty():                assert find_exact_spans("") == [] and find_exact_spans("  \n ") == []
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
    t = '{"order_id": "A7F3-221", "status": "shipped", "eta": "2026-12-20", "items": 3, "express": true, "note": "Left at front door"}'
    assert sub(t, find_exact_spans(t)) == ["A7F3-221", "2026-12-20", "3"]
def test_compact_json():
    t = '{"items":3,"id":"A7F3","ok":false}'
    assert sub(t, find_exact_spans(t)) == ["3", "A7F3"]
```

- [ ] **Adım 2: Çalıştır, başarısız olduğunu gör**

Çalıştır: `uv run --python 3.12 --extra dev pytest tests/recovery/test_exact_spans.py -v`
Beklenen: FAIL, `ModuleNotFoundError: No module named 'cart.recovery.exact'`

- [ ] **Adım 3: `find_exact_spans` fonksiyonunu `src/cart/recovery/exact.py` içinde yaz**

Algoritma:
1. URL (`https?://\S+` ve `www\.\S+`) ve e-posta (`[\w.+-]+@[\w-]+\.[\w.-]+`) önce ham metinde aranır; sondaki `.,;:!?)]}"'` karakterleri aralıktan çıkarılır.
2. Kalan metin `[^\s{}\[\],"]+` ile parçalara bölünür; JSON'un yapı karakterleri parça içine girmez.
3. Her parçanın başından ve sonundan `.,;:!?()'` karakterleri soyulur (`$ % # + -` soyulmaz).
4. Soyulmuş parça exact sayılır, eğer: rakam içeriyorsa, `/` ya da `\` içeriyor ve iki yanında karakter varsa, veya `caps_exact` açık ve `^[A-Z]{2,}$` ise.
5. Aralıklar sıralanır, çakışan ya da bitişik olanlar birleştirilir.

- [ ] **Adım 4: Çalıştır, geçtiğini gör**

Çalıştır: Adım 2'deki komut. Beklenen: 9 passed.

- [ ] **Adım 5: Commit**

```bash
git add src/cart/recovery/exact.py tests/recovery/test_exact_spans.py
git commit -m "feat(recovery): find exact spans with rules"
```

---

### Görev 2: `Tokenizer` sözleşmesini uygulayan sınıf

**Dosyalar:**
- Oluştur: `src/cart/recovery/tokenizer.py`
- Test: `tests/recovery/test_tokenizer.py`

**Arayüzler:**
- Kullanır: `find_exact_spans` (Görev 1), `cart.interface.Tokenizer`, `cart.interface.MAX_TOKEN_ID`.
- Üretir: `MODEL_NAME = "answerdotai/ModernBERT-large"` ve `class ModernBertTokenizer` (`__init__(self, caps_exact: bool = True)`; tokenizer bir kez yüklenir):
  - `tokenize_message(self, message: str) -> list[tuple[int, bool]]`
  - `decode(self, token_ids: Sequence[int]) -> str`

- [ ] **Adım 1: Başarısız testleri yaz**

Testler modül düzeyinde tek bir `T = ModernBertTokenizer()` kullanır; `d(i) = T.decode([i])`.

```python
def test_contract():          t: Tokenizer = T; assert t
def test_empty():             assert T.tokenize_message("") == []
def test_plain_not_exact():   assert all(not e for _, e in T.tokenize_message("Alice met Bob in Berlin."))
def test_exact_tokens():
    m = "Order 4821 ships on 2026-12-20, total $49.90."
    assert "".join(d(i) for i, e in T.tokenize_message(m) if e) == " 4821 2026-12-20 $49.90"
def test_boundary_token():   # " $" token starts on the space before "$"
    flags = [(d(i), e) for i, e in T.tokenize_message("total $49")]
    assert (" $", True) in flags and ("total", False) in flags
def test_json_keys_not_exact():
    toks = {d(i): e for i, e in T.tokenize_message('{"order_id":"A7F3-221","items":3}')}
    assert toks["order"] is False and toks["221"] is True and toks["3"] is True
def test_caps_setting():
    assert any(e for _, e in T.tokenize_message("Use the API"))
    assert not any(e for _, e in ModernBertTokenizer(caps_exact=False).tokenize_message("Use the API"))
@pytest.mark.parametrize("m", ["Order 4821, total $49.90.", "Merhaba dünya 😀 naïve", "İstanbul ığüşöç",
                               "a  b\n\tc", "x\r\ny", '{"a":1}', "cafe\u0301", ""])
def test_roundtrip(m):
    ids = [i for i, _ in T.tokenize_message(m)]
    assert T.decode(ids) == unicodedata.normalize("NFC", m) and all(0 <= i <= MAX_TOKEN_ID for i in ids)
```

- [ ] **Adım 2: Çalıştır, başarısız olduğunu gör**

Çalıştır: `uv run --python 3.12 --extra dev --with "tokenizers<1" pytest tests/recovery/test_tokenizer.py -v`
Beklenen: FAIL, `ModuleNotFoundError: No module named 'cart.recovery.tokenizer'`. İlk çalıştırmada tokenizer dosyası (birkaç MB) Hugging Face'ten iner.

- [ ] **Adım 3: `ModernBertTokenizer` sınıfını yaz**

`tokenizers.Tokenizer.from_pretrained(MODEL_NAME)`. Mesaj önce `unicodedata.normalize("NFC", ...)`; `encode(..., add_special_tokens=False)` sonucundaki `ids` ve `offsets` normalleştirilmiş metne göre kullanılır. Token `(s, e)` ile aralık `(a, b)` çakışıyorsa (`s < b and a < e`) token exact. `decode`, `skip_special_tokens=False` ile çağrılır.

- [ ] **Adım 4: Çalıştır, geçtiğini gör**

Çalıştır: `uv run --python 3.12 --extra dev --with "tokenizers<1" pytest -v`
Beklenen: Alperen'in testleri dahil bütün testler geçer.

- [ ] **Adım 5: Commit**

```bash
git add src/cart/recovery/tokenizer.py tests/recovery/test_tokenizer.py
git commit -m "feat(recovery): ModernBERT tokenizer with exact flags"
```

---

### Görev 3: Elle etiketlenmiş set ve ölçüm

**Dosyalar:**
- Oluştur: `data/exact_etiketli.jsonl`, `src/cart/recovery/eval_exact.py`
- Test: `tests/recovery/test_eval_exact.py`
- Değiştir: `data/README.md`, `docs/GOREV_DAGILIMI.md` (B3), `docs/IS_PLANI.md`

**Arayüzler:**
- Kullanır: `find_exact_spans` (Görev 1).
- Üretir: `evaluate(rows: list[dict], caps_exact: bool = True) -> dict` ile `{"missed_chars", "extra_chars", "labeled_chars", "missed_examples"}`. Komut satırı: `python -m cart.recovery.eval_exact data/exact_etiketli.jsonl`.

- [ ] **Adım 1: Etiketli seti oluştur**

Satır biçimi: `{"src": "...", "text": "...", "exact": ["4821", "$49.90"]}`. `exact`, metinde exact olması gereken alt metinlerin listesidir (her geçiş etiketlenir; aynı alt metin iki kez geçiyorsa iki kez yazılır).
- 50 mesaj `data/deney_2/items.json` içinden (`random.Random(476)`, her kaynaktan 17/17/16).
- 50 JSON'lu agent mesajı elle yazılır: boşluklu ve boşluksuz JSON, ID, tarih, tutar, URL, metin içinde JSON.
- **Etiketler kurala bakmadan, metni okuyarak konur.** Kuraldan üretilen etiket ölçümü anlamsız kılar.
- `data/README.md` dosyasına kaynaklar ve lisanslar eklenir (ilk 50 satır `deney_2` lisanslarını taşır).

- [ ] **Adım 2: Melik etiketleri kontrol eder**

Set kod yazılmadan önce kullanıcıya gösterilir; onay gelmeden Adım 3'e geçilmez.

- [ ] **Adım 3: Başarısız testi yaz**

```python
def test_evaluate_counts():
    rows = [{"text": "pay $5 to Bob", "exact": ["$5"]}, {"text": "id 77 ok", "exact": []}]
    r = evaluate(rows)
    assert r["labeled_chars"] == 2 and r["missed_chars"] == 0 and r["extra_chars"] == 2
```

- [ ] **Adım 4: Çalıştır, başarısız olduğunu gör**

Çalıştır: `uv run --python 3.12 --extra dev pytest tests/recovery/test_eval_exact.py -v`. Beklenen: FAIL, `ModuleNotFoundError`.

- [ ] **Adım 5: `evaluate` ve komut satırını yaz**

Ölçüm karakter düzeyindedir: etiketli karakterlerden kurallarca kapsanmayanlar kaçırılmış, kapsanıp etiketlenmeyenler gereksiz sayılır. Kaçırılan her örnek `missed_examples` içinde metin parçasıyla döner. Komut satırı oranları ve kaçırılan örnekleri yazdırır.

- [ ] **Adım 6: Testleri ve ölçümü çalıştır**

Çalıştır: `uv run --python 3.12 --extra dev --with "tokenizers<1" pytest -v` (hepsi geçer), sonra `uv run --python 3.12 python -m cart.recovery.eval_exact data/exact_etiketli.jsonl`.
Beklenen: kaçırılan karakter oranı yazdırılır. Sıfır değilse kaçırılan örnekler kullanıcıya gösterilir; kural değişikliği kullanıcının onayıyla yapılır ve Görev 1'e test olarak eklenir.

- [ ] **Adım 7: Sonucu belgelere yaz ve commit**

`GOREV_DAGILIMI.md` B3 bölümüne ölçüm sonucu (kaçırılan ve gereksiz oranları) tek satır; `IS_PLANI.md` içinde B3 ✅ ve günlüğe bir satır.

```bash
git add data/exact_etiketli.jsonl data/README.md src/cart/recovery/eval_exact.py tests/recovery/test_eval_exact.py docs/GOREV_DAGILIMI.md docs/IS_PLANI.md
git commit -m "feat(recovery): measure exact detection on a hand-labelled set"
```
