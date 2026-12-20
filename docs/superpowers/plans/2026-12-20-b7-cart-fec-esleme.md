# B7 Ek: CART + FEC Eşleştirmesi ve Gerçek Modelli Veri: Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Amaç:**
- Grafiklerde ana yöntemi `cart-fec` yapmak.
- İki eşleştirme grafiği eklemek: grafik 8 ve 9.
- 9 grafiğin hepsini gerçek modelle üretecek CSV'yi Colab'da hazırlamak.

**Mimari:** Üç parça:
- `stats.py`'ye `pair_gain` eklenir.
- `figures.py`'ye `--main` seçeneği ile grafik 8 ve 9 eklenir.
- Yeni `colab_data.py`, gerçek model ile `parity_recovery` kullanarak 9 yöntemi B2 `tune` mesajlarında koşar ve CSV yazar.

**Tasarım:** [GOREV_DAGILIMI.md](../../GOREV_DAGILIMI.md), B7 "Ek: CART + FEC eşleştirmesi".

## Genel kısıtlar

- Eşleşmeler: `PAIRS = (("cart-fec", "rs-full"), ("cart-fec-2", "rs-2"), ("cart-fec-equal", "rs-equal"))`.
- Ana yöntem:
  - `--main`, varsayılan `cart-fec`; veride yoksa `cart`.
  - Kalın siyah çizgi ana yöntemde olur.
  - Grafik 6 ve 7 ana yöntemle çizilir.
- Colab verisi:
  - Yalnızca `tune` mesajları.
  - Yöntemler: `CART`, `CART_FEC`, `CART_FEC_2`, `CART_FEC_EQUAL`, `RS_FULL`, `RS_2`, `RS_EQUAL`, `TCP_FULL`.
  - Model: `parity_recovery(MaskedLM(cache_path=...))`.
  - Kanallar: `none`; iid 0.02, 0.05, 0.1, 0.2; burst3-0.1; burst6-0.1. Bunların hepsi RTT 600'de; iid-0.1 ayrıca RTT 300 ve 900'de.
  - Tohum: 0.
- `core/`, `sim/`, `baselines/`, `interface.py` değiştirilmez.

## Dikkat edilecekler

1. **Veride bir eşleşmenin bir yarısı yoksa** o panel boş kalmalı ve nedeni yazılmalı; program çökmemeli. (Task 1, `test_pairs_with_missing_half`)
2. **Ana yöntem veride yoksa** `cart`'a dönülmeli. İkisi de yoksa grafik 6 ve 7 atlanmalı. (Task 1, `test_main_falls_back_to_cart`)
3. **Colab koşusu sahte LM satırı üretmemeli.** `recovery` sütunu `modernbert-large` olmalı. (Task 2, `test_colab_records_use_given_recovery`)

---

### Task 1: Ana yöntem ve eşleştirme grafikleri

**Dosyalar:** `src/cart/analysis/stats.py`, `src/cart/analysis/figures.py`, `tests/analysis/test_analysis_stats.py`, `tests/analysis/test_analysis_figures.py`

**Arayüzler:**
```python
# stats.py
def pair_gain(records, method: str, rival: str, **fixed) -> dict[tuple[float, float], float]
# (loss_rate, burst) -> mean(method) - mean(rival); only cells with both
# figures.py
PAIRS: tuple[tuple[str, str], ...]
def pick_main(records, wanted: str = "cart-fec") -> str | None
make_all(records, out_dir, methods=None, fake=False, loss=0.1, main="cart-fec")
# CLI: --main
```

- [ ] **Step 1: Failing tests**

  ```python
  def test_pair_gain():
      rs = [rec("cart-fec", 0.1, 0, 500), rec("rs-full", 0.1, 0, 540), rec("rs-full", 0.05, 0, 400)]
      assert pair_gain(rs, "cart-fec", "rs-full") == {(0.1, 0.0): -40.0}

  def test_main_falls_back_to_cart():
      assert pick_main([rec("cart")]) == "cart" and pick_main([rec("cart-fec"), rec("cart")]) == "cart-fec"
      assert pick_main([rec("rs-full")]) is None

  def test_pairs_with_missing_half(tmp_path):
      # records with cart-fec and rs-full only (loss 0, .05, .1); make_all writes 8 and 9; their result is None
      # (written) with only the first panel filled; with only rs-full present, 8 and 9 are skipped with a reason
  ```

  Ayrıca mevcut `test_make_all_writes_files`, `cart-fec` ile `rs-full` satırları eklenmiş veriyle 9 grafiğin hepsini bekleyecek şekilde güncellenir.

- [ ] **Step 2: Run to fail**

  Run: `uv run --extra dev --with matplotlib pytest tests/analysis -q`

- [ ] **Step 3: Implement**

- [ ] **Step 4: Run all tests**

  Run, and check that the figure tests are skipped when matplotlib is missing:
  - `uv run --extra dev --with matplotlib pytest`
  - `uv run --extra dev pytest`

- [ ] **Step 5: Commit**

  `feat(analysis): cart-fec as the main method and paired figures`

---

### Task 2: Colab verisi, grafikler ve belgeler

**Dosyalar:**
- Oluştur: `src/cart/analysis/colab_data.py`, `tests/analysis/test_analysis_colab.py`
- Değiştir: GOREV B7 (Ek'e "Sonuç"), IS_PLANI (B7 notunun silinmesi, günlük)

**Arayüzler:**
```python
METHODS: list[Method]; CHANNELS: list[Channel]; EXTRA_RTTS = (300.0, 900.0)
def records(messages, recovery: Recovery, seeds=(0,)) -> Iterator[Record]
def main(out_csv, cache_path, limit=None)   # loads MaskedLM, parity_recovery, tune messages
```

- [ ] **Step 1: Failing test** (torch yok; sahte bir `Recovery` ile)

  ```python
  def test_colab_records_use_given_recovery():
      # recovery = parity_recovery(FakeLM)? -> no: use cart.sim.experiment.Recovery("modernbert-large", make)
      # where make returns a stub with recover() and solve() that return all-None Results
      rs = list(records(load_messages(DATA, "tune")[:2], stub_recovery))
      assert {r.recovery for r in rs} == {"modernbert-large"}
      assert {r.method for r in rs} >= {"cart-fec", "rs-full", "cart-fec-equal", "rs-equal", "tcp-full"}
      assert {r.rtt_ms for r in rs} == {300.0, 600.0, 900.0}
  ```

- [ ] **Step 2: Run to fail, implement, run all tests, commit**

  Commit: `feat(analysis): real-model data for the figures on Colab`

- [ ] **Step 3: Colab T4**

  1. Upload a tar with `src`, `tests`, `pyproject.toml` and `data/b2`.
  2. `pip install -e '.[dev,lm]'`.
  3. `python -m cart.analysis.colab_data /content/b7.csv /content/lm.sqlite`.
  4. Download the CSV (gzip it first).
  5. Stop the session.

  Before the full run, run with `--limit 20` and time it; if the full run would take more than 60 minutes, use a limit and record it.

- [ ] **Step 4: Figures locally**

  ```
  uv run --extra dev --with matplotlib python -m cart.analysis.figures b7.csv.gz <scratch>/fig
  ```

  `read_csv` does not read gzip, so unpack into scratch first.

  Look at all 9 PNGs. Check that the 10% loss numbers have the same order as DENEY_4: `cart-fec` < `rs-full` < `cart`. If not, report it.

- [ ] **Step 5: Store and document**

  - Save the CSV as `data/b7/onsonuc_tune.csv.gz` (it is not a new experiment report, so not under `docs/deneyler/`) and add a line to `data/README.md`.
  - Write the figures to scratch, not to the repo.
  - GOREV B7 Ek "Sonuç": the command, the duration, the 10% ordering and the note "ön sonuç".
  - IS_PLANI: remove the B7 note row, add a log line.

  Commit: `data: preliminary real-model B7 data on the tune split`
