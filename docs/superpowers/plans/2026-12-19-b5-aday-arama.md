# B5 Aday Arama ve Digest Kontrolü: Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Amaç:** Gerçek `recover`: B4'ün adaylarından her blok için kombinasyonları olasılık sırasıyla deneyip digest ile doğrulayan, kurtarılanı yerine koyup modeli yeniden çalıştıran `LMRecoverer`. İş, Colab'da gerçek akış ve yanlış kabul ölçülünce biter.

**Mimari:** İki parça:
- `search` tek bir bloğun aramasını yapar (heap ile en olasıdan başlayarak).
- `LMRecoverer.recover` turları yönetir, süreyi `elapsed_ms` model süresi + deneme × `try_ms` olarak biriktirir.

Testler sahte bir LM ile, torch olmadan koşar. Ölçüm betiği `eval_recover.py`, Alperen'in `Layout` sınıfıyla gerçek paket düzenini kurar.

**Teknoloji:** Python 3.12, `heapq`, `pytest`; Colab T4 (Task 3).

**Tasarım:** [GOREV_DAGILIMI.md](../../GOREV_DAGILIMI.md), B5 bölümü ("Tasarım (19 Aralık 2026, Melik)"). B4: `src/cart/recovery/lm.py` (`MaskedLM.predict -> Prediction(candidates, elapsed_ms)`).

## Genel kısıtlar

- `max_tries=3000` blok başına ve tur başına; `max_passes=4`.
- Bir turda hiçbir blok bulunamazsa durulur.
- Digest kontrolü: `interface.packet_digest(block, ids)`. Ölçüm için `digest_bytes` (varsayılan 4) ile ilk k byte karşılaştırılır.
- Süre: model süresi `Prediction.elapsed_ms`'ten, arama süresi `deneme × try_ms`.
  - `try_ms` Task 3'te ölçülene kadar `0.0137` (deney 2: 41 ms / 3.000).
  - Birikimli: bulunan blok, bulunduğu anın süresini alır; bulunamayan blok çağrının toplam süresini alır.
- Confidence: `exp(kabul edilen kombinasyonun log olasılık toplamı)`; bulunamazsa 0.
- `src/cart/interface.py`, `fakes.py`, `core/`, `sim/` değiştirilmez.
- Komutlar:
  - `uv run --extra dev pytest tests/recovery -v`
  - Bütün testler: `uv run --extra dev pytest`
- Kod İngilizce, belgeler Türkçe.

## Dikkat edilecekler

1. **Doğru token aday listesinde yoksa:** arama sınırda durmalı ve `None` dönmeli; sonsuz döngü ya da hata olmamalı. (Task 1, `test_truth_not_in_candidates`)
2. **Kombinasyon sayısı `max_tries`'tan azsa** (ör. 1 yer, 2 aday): bütün kombinasyonlar denenip durulmalı; deneme sayısı kombinasyon sayısı olmalı. (Task 1, `test_small_space_exhausted`)
3. **`missing` boş ya da bütün bloklar digest'siz:** model çalışmamalı. Digest'siz blok `Result(None, 0.0, 0.0)` almalı. (Task 2, `test_no_digest_no_model`)
4. **Aynı token iki yerde aday olunca** heap aynı kombinasyonu iki kez denememeli; deneme sayısı şişmemeli. (Task 1, `test_no_duplicate_tries`)
5. **Bloklar yazılan sırayla değil, blok numarası sırasıyla aranmalı:** `elapsed_ms` tekrarlanabilir olsun. (Task 2, `test_elapsed_is_cumulative`)

---

### Task 1: Tek bloğun araması

**Dosyalar:**
- Oluştur: `src/cart/recovery/recoverer.py`
- Test: `tests/recovery/test_search.py`

**Arayüzler:**
- Kullanır: `cart.interface.packet_digest`.
- Üretir:
  ```python
  @dataclass(frozen=True)
  class Found:
      tokens: list[int] | None   # None if not found within max_tries
      tries: int                 # combinations whose digest was computed
      logprob: float             # of the accepted combination; -inf if not found

  def search(candidates: Sequence[dict[int, float]], block: int, digest: bytes,
             max_tries: int, digest_bytes: int = 4) -> Found
  ```
  - Best-first: her yerin adayları log olasılığa göre azalan sıralanır.
  - Heap'te `(-toplam, indeksler)` tutulur, başlangıç sıfır indeks.
  - Bir kombinasyon çekilince bir yerin indeksi bir artırılarak komşular eklenir; `seen` kümesiyle tekrar engellenir.
  - Her çekilen kombinasyon bir deneme sayılır.

- [ ] **Step 1: Write the failing tests**

  ```python
  def d(block, ids): return packet_digest(block, ids)
  C = [{5: -0.1, 6: -2.0}, {7: -0.2, 8: -0.3}]

  def test_finds_best_first():
      f = search(C, 3, d(3, [5, 7]), 3000)
      assert f.tokens == [5, 7] and f.tries == 1 and math.isclose(f.logprob, -0.3)

  def test_finds_lower_ranked():
      f = search(C, 3, d(3, [5, 8]), 3000)
      assert f.tokens == [5, 8] and f.tries == 2

  def test_small_space_exhausted():
      f = search(C, 3, d(3, [9, 9]), 3000)
      assert f.tokens is None and f.tries == 4 and f.logprob == float("-inf")

  def test_truth_not_in_candidates():
      many = [{i: -i * 0.01 for i in range(100)} for _ in range(8)]
      f = search(many, 0, d(0, [999] * 8), 3000)
      assert f.tokens is None and f.tries == 3000

  def test_no_duplicate_tries():
      seen = []
      # monkeypatch packet_digest in recoverer to record each tried combination
      ...
      search([{1: -0.1, 2: -0.2}] * 3, 0, b"\0\0\0\0", 3000)
      assert len(seen) == len(set(map(tuple, seen))) == 8

  def test_truncated_digest_compares_prefix():
      full = d(3, [5, 8])
      f = search(C, 3, full[:1] + b"\xff\xff\xff", 3000, digest_bytes=1)
      assert f.tokens is not None and f.tries <= 2   # first byte match is enough
  ```

- [ ] **Step 2: Run them to verify they fail**

  Run: `uv run --extra dev pytest tests/recovery/test_search.py -v`

  Expected: FAIL (no module `cart.recovery.recoverer`).

- [ ] **Step 3: Implement `Found` and `search` in `src/cart/recovery/recoverer.py`**

  Call `packet_digest` through the module (`from .. import interface`; `interface.packet_digest`) so the test can monkeypatch it.

- [ ] **Step 4: Run the tests to verify they pass**

  Run: `uv run --extra dev pytest tests/recovery/test_search.py -v`

  Expected: 6 passed.

- [ ] **Step 5: Commit**

  ```bash
  git add src/cart/recovery/recoverer.py tests/recovery/test_search.py
  git commit -m "feat(recovery): best-first candidate search checked against block digests"
  ```

---

### Task 2: `LMRecoverer.recover` ve simülatöre bağlama

**Dosyalar:**
- Değiştir: `src/cart/recovery/recoverer.py`
- Test: `tests/recovery/test_recoverer.py`

**Arayüzler:**
- Kullanır: Task 1'in `search`, `Found`; B4'ün `Prediction`; `cart.interface.Result`; `cart.sim.experiment.Recovery`.
- Üretir:
  ```python
  TRY_MS = 0.0137  # one digest try; replaced by the Colab measurement in Task 3

  class LMRecoverer:                      # implements interface.Recoverer
      def __init__(self, lm, max_tries: int = 3000, max_passes: int = 4,
                   try_ms: float = TRY_MS, digest_bytes: int = 4) -> None
      # lm: anything with predict(tokens, positions, history) -> Prediction
      def recover(self, tokens, missing, history, digests) -> dict[int, Result]
      last: dict[int, list[Found]]       # per block, one Found per pass it was searched in (for eval)

  def lm_recovery(lm, name: str = "modernbert-large") -> Recovery
  # Recovery(name, make) where make(tokens, seed) returns LMRecoverer(lm)
  ```
- Tur akışı:
  1. Yerleri doldurulmuş `tokens` kopyası tutulur.
  2. Her turda, digest'i olan ve bulunamamış blokların bütün yerleri `positions` olur (sıralı).
  3. `predict` çağrılır; saat `+= elapsed_ms`.
  4. Bloklar numara sırasıyla aranır. Her aramadan sonra saat `+= tries × try_ms`. Bulunan blok o anki saati alır ve yerine konur.
  5. Turda hiç bulunan yoksa ya da tur sınırına gelindiyse durulur.
  6. Bulunamayanlar en sondaki saati alır.

- [ ] **Step 1: Write the failing tests**

  `FakeLM(truth, hidden_first)`: candidates per position = `{truth[p]: -0.1, 999: -0.5}`. On the first call, positions in `hidden_first` get `{999: -0.1, 998: -0.2}`. `elapsed_ms = 10.0` per call. It also counts calls.

  ```python
  truth = [11, 12, 13, 14]
  missing = {0: [0, 2], 1: [1, 3]}
  dig = {b: packet_digest(b, [truth[p] for p in ps]) for b, ps in missing.items()}

  def test_recovers_all_in_one_pass():
      lm = FakeLM(truth, set())
      r = LMRecoverer(lm, try_ms=1.0).recover([None] * 4, missing, [], dig)
      assert r[0].tokens == [11, 13] and r[1].tokens == [12, 14] and lm.calls == 1

  def test_second_pass_after_fill():
      lm = FakeLM(truth, {1, 3})
      r = LMRecoverer(lm, try_ms=1.0).recover([None] * 4, missing, [], dig)
      assert r[1].tokens == [12, 14] and lm.calls == 2

  def test_elapsed_is_cumulative():
      lm = FakeLM(truth, set())
      r = LMRecoverer(lm, try_ms=1.0).recover([None] * 4, missing, [], dig)
      assert r[0].elapsed_ms == 10.0 + 1.0 and r[1].elapsed_ms == 10.0 + 2.0

  def test_no_digest_no_model():
      lm = FakeLM(truth, set())
      r = LMRecoverer(lm).recover([None] * 4, missing, [], {})
      assert r == {0: Result(None, 0.0, 0.0), 1: Result(None, 0.0, 0.0)} and lm.calls == 0

  def test_unrecoverable_gets_total_time_and_zero_confidence():
      lm = FakeLM(truth, {1, 3, 0, 2})          # hidden only on call 1; nothing found, so stop
      r = LMRecoverer(lm, try_ms=1.0).recover([None] * 4, missing, [], dig)
      assert r[0].tokens is None and r[0].confidence == 0.0 and lm.calls == 1
      assert r[0].elapsed_ms == r[1].elapsed_ms == 10.0 + 8 * 1.0   # 4 tries per block

  def test_confidence_is_probability_of_accepted():
      r = LMRecoverer(FakeLM(truth, set())).recover([None] * 4, missing, [], dig)
      assert math.isclose(r[0].confidence, math.exp(-0.2))

  def test_lm_recovery_makes_recoverer():
      rec = lm_recovery(FakeLM(truth, set()))
      assert isinstance(rec.make([1, 2], 0), LMRecoverer) and rec.name == "modernbert-large"
  ```

- [ ] **Step 2: Run them to verify they fail**

  Run: `uv run --extra dev pytest tests/recovery/test_recoverer.py -v`

  Expected: FAIL (`ImportError: LMRecoverer`).

- [ ] **Step 3: Implement `TRY_MS`, `LMRecoverer`, `lm_recovery`**

- [ ] **Step 4: Run all tests**

  Run: `uv run --extra dev pytest`

  Expected: all pass.

- [ ] **Step 5: Commit**

  ```bash
  git add src/cart/recovery/recoverer.py tests/recovery/test_recoverer.py
  git commit -m "feat(recovery): LMRecoverer with multi-pass search and cumulative timing"
  ```

---

### Task 3: Colab ölçümleri ve belgeler

**Dosyalar:**
- Oluştur: `src/cart/recovery/eval_recover.py`
- Test: `tests/recovery/test_eval_recover.py`
- Değiştir:
  - `src/cart/recovery/recoverer.py` (`TRY_MS` ölçülen değer ve makine yorumu)
  - `docs/GOREV_DAGILIMI.md` (B5 "Ölçüm" maddesi)
  - `docs/KARARLAR.md`: 9. bölümdeki "İki paket birden kaybolduğunda kurtarma henüz ölçülmedi" cümlesi ölçülen değerle değişir. 15. bölümün 3. maddesi silinir ve B5'e bağlantı verilir.
  - `docs/IS_PLANI.md`: B5 ✅. "Melik'in işleri için notlar" tablosundaki B4/B5 ve B5 satırları silinir; B7 ve B8 satırları kalır. Günlüğe bir satır eklenir.

**Arayüzler:**
- Kullanır: `LMRecoverer`, `MaskedLM`, `ModernBertTokenizer`, `cart.core.packetizer.Layout`, `PacketConfig`.
- Üretir:
  ```python
  def lost_blocks(layout: Layout, lost_packets: list[int]) -> tuple[list[int], set[int]]
  # (blocks carried by the lost text packets, sorted;
  #  those of them whose digest was also in a lost packet)
  def expected_false_accepts(wrong_tries: Sequence[int], digest_bytes: int) -> float
  # sum of 1 - (1 - 2**(-8*digest_bytes)) ** n
  def measure_try_ms(n: int = 30000) -> float   # packet_digest calls only, ms per try
  def main(items_path: str, cache_path: str) -> None
  ```
- `main`:
  - Her `items.json` mesajı için:
    1. `tokenize_message(text)` çağrılır; exact olmayan yerler metin token'larıdır.
    2. `Layout(len(text), PacketConfig())` kurulur.
    3. Tohum `zlib.crc32(f"B5|{k}")` ile `k` farklı metin paketi kaybedilir (k = 1, 2; 2 için en az 2 paket gerekir).
    4. `recover` çağrılır; `hist` geçmiş olarak verilir.
  - Raporlanan:
    - kurtarılan blok oranı (digest'i olan bloklar içinde);
    - digest'i de kaybolan blok oranı;
    - bütün blokları kurtarılan mesaj oranı;
    - medyan ve en büyük `elapsed_ms`;
    - 4 byte'ta yanlış kabul sayısı (beklenen 0).
  - Yanlış kabul ölçümü: aynı kayıplarla `digest_bytes=1` ve `2`. Ölçülen yanlış kabul (bulunan ≠ gerçek) ile `expected_false_accepts` karşılaştırılır.
    - `wrong_tries`: her aramada gerçeğe kadar denenen yanlış kombinasyon. Kabul edilen gerçekse `tries - 1`, değilse `tries`.
    - Yanlış kabul edilen blok için beklenen hesap yaklaşık kalır; bu not çıktıya yazılır.
  - En başta `measure_try_ms()` yazılır.

- [ ] **Step 1: Write the failing tests**

  ```python
  def test_lost_blocks_and_digest_loss():
      lay = Layout(80, PacketConfig())            # 10 blocks, 4 packets
      blocks, no_digest = lost_blocks(lay, [0])
      assert blocks == sorted(lay.packets[0])
      carrier = [p for p in range(len(lay.packets)) if set(lay.digests_in(p)) & set(blocks)]
      _, nd2 = lost_blocks(lay, [0, carrier[0]])
      assert nd2 >= set(blocks) & set(lay.digests_in(carrier[0])) and no_digest == set()

  def test_expected_false_accepts():
      assert math.isclose(expected_false_accepts([256], 1), 1 - (255 / 256) ** 256)
      assert expected_false_accepts([], 2) == 0
  ```

- [ ] **Step 2: Run them to verify they fail**

  Run: `uv run --extra dev pytest tests/recovery/test_eval_recover.py -v`

  Expected: FAIL (no module).

- [ ] **Step 3: Implement `eval_recover.py`**

- [ ] **Step 4: Run all tests**

  Run: `uv run --extra dev pytest`

  Expected: all pass.

- [ ] **Step 5: Commit**

  ```bash
  git add src/cart/recovery/eval_recover.py tests/recovery/test_eval_recover.py
  git commit -m "feat(recovery): measure recover on the real packet layout and false accepts"
  ```

- [ ] **Step 6: Run on Colab T4**

  Same way as B4:
  1. Upload the code and `data/deney_2/items.json` as a tar.
  2. `pip install -e '.[dev,lm]'`.
  3. `python -m cart.recovery.eval_recover data/deney_2/items.json /content/lm.sqlite`.
  4. Stop the session.

  Expected:
  - k=1 block rate close to experiment 3's burst-3 value (0.96). This is not a pass/fail limit; the layout and tokenizer now differ.
  - 4-byte false accepts: 0.
  - Measured false accepts for 1 and 2 bytes within a reasonable distance of the expected count (roughly ±3 standard deviations, Poisson).

  If the false-accept measurement disagrees with the formula, stop and report to the user.

- [ ] **Step 7: Write the results, set `TRY_MS`, commit**

  - Write `measure_try_ms` into `TRY_MS`, with the comment `# measured on Colab T4 CPU, 19 Dec 2026`.
  - Update the docs as listed under Files.

  ```bash
  git add src/cart/recovery/recoverer.py docs/GOREV_DAGILIMI.md docs/KARARLAR.md docs/IS_PLANI.md
  git commit -m "docs: B5 measured on Colab: 3- and 6-block recovery, false accepts"
  ```
