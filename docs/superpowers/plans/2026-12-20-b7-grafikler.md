# B7 Analiz ve Grafikler: Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Amaç:** Deney koşucusunun CSV'sinden 7 grafiği tek komutla üreten kod, ve onu denemek için sahte LM'li deneme verisi.

**Mimari:** Üç parça:
- `stats.py` grupları ve sayıları hesaplar; matplotlib kullanmaz.
- `figures.py` bu sayıları çizer ve komut satırını sağlar.
- `demo_data.py` sahte LM ile CART ve rakipleri birkaç kanal ve RTT'de koşup CSV yazar.

**Teknoloji:** Python 3.12, `statistics`, `matplotlib` (yalnızca `uv run --with matplotlib`), `pytest`.

**Tasarım:** [GOREV_DAGILIMI.md](../../GOREV_DAGILIMI.md), B7 bölümü ("Tasarım (20 Aralık 2026, Melik)").

## Genel kısıtlar

- Girdi: `cart.sim.experiment.read_csv(path) -> list[Record]`. Sütun anlamları `Record`'da.
- Sahte LM satırları (`recovery.startswith("fake")`) varsayılan olarak atılır. `allow_fake=True` ile alınır; o zaman grafik başlıklarına "SAHTE LM" eklenir.
- Süre:
  - Yalnızca teslim edilen mesajların `time_ms` değerleri kullanılır.
  - Ortalama ve yarı genişlik `1.96 * stdev / sqrt(n)` (n < 2 ise yarı genişlik 0).
  - Teslim oranı ayrıca verilir.
- Toplam maliyet: çerçeve = `data_frames + control_frames`, byte = `data_bytes + control_bytes`.
- Kanal ayırt edici sütunları: `loss_rate`, `burst`, `rtt_ms`, `rate_bps`, `frame_bytes`.
- Varsayılanlar:
  - sabit kayıp 0.1;
  - CDF koşulları: (0.1, burst 0) ve (0.1, burst 3);
  - RTT grafiği kayıp 0.1, burst 0;
  - rakip kümesi: `cart` dışındaki bütün yöntemler.
- Çıktı: her grafik `<cikti>/<ad>.pdf` ve `<ad>.png`. Adlar: `1_time_vs_loss`, `2_time_vs_burst`, `3_time_vs_rtt`, `4_cost_vs_loss`, `5_cdf`, `6_gain_map`, `7_recovery_vs_history`.
- `pyproject.toml`, `interface.py`, `core/`, `sim/`, `baselines/` değiştirilmez.
- Komut: `uv run --extra dev pytest`. Kod İngilizce, belgeler Türkçe.

## Dikkat edilecekler

1. **Hiç teslim edilmemiş grup** (bütün `delivered` False): ortalama NaN olmalı, çizimde nokta atlanmalı. Program çökmemeli. (Task 1, `test_group_with_no_delivery`)
2. **CSV'de yalnızca sahte satırlar var ve `allow_fake` kapalı:** boş veriyle sessizce boş grafik üretmek yerine açık bir hata verilmeli. (Task 1, `test_only_fake_rows_raises`)
3. **Bir grafik için gereken koşul CSV'de yoksa** (ör. tek RTT): o grafik atlanmalı ve nedeni yazılmalı; diğerleri üretilmeli. (Task 2, `test_missing_axis_skips_figure`)
4. **Kazanç haritasında CART ya da hiçbir rakip olmayan hücre** boş kalmalı, sıfır sayılmamalı. (Task 1, `test_gain_map_needs_both`)
5. **Ortalama, Alperen'in `summary()` fonksiyonuyla aynı veride aynı çıkmalı**, iki kod farklı sayı vermemeli. (Task 1, `test_mean_matches_experiment_summary`)

---

### Task 1: İstatistik

**Dosyalar:**
- Oluştur: `src/cart/analysis/__init__.py`, `src/cart/analysis/stats.py`
- Test: `tests/analysis/test_stats.py` (+ `tests/analysis/__init__.py` yoksa gerekmez; tests klasörünün düzenine uy)

**Arayüzler:**
- Üretir:
  ```python
  @dataclass(frozen=True)
  class Point:
      x: float
      mean: float        # nan if nothing delivered
      half: float        # 95% CI half width
      n: int             # messages in the group
      delivered: float   # share delivered

  def load(path, allow_fake: bool = False) -> list[Record]          # ValueError if nothing left
  def is_fake(records) -> bool
  def mean_ci(values: Sequence[float]) -> tuple[float, float]
  def select(records, **fixed) -> list[Record]                      # field == value for each given field
  def time_by(records, x: str, **fixed) -> dict[str, list[Point]]   # per method, sorted by x
  def cost_by(records, x: str, what: str, **fixed) -> dict[str, list[Point]]  # what: "frames" | "bytes"
  def cdf(records, **fixed) -> dict[str, tuple[list[float], float, float]]
  # per method: sorted delivered times, share not waited, share delivered
  def gain_map(records, cart: str = "cart", rivals: Sequence[str] | None = None,
               **fixed) -> dict[tuple[float, float], float]
  # (loss_rate, burst) -> cart mean - best rival mean; only cells with both
  def recovery_by_history(records, method: str = "cart") -> dict[str, list[Point]]
  # per source; x = history; mean = blocks_recovered / blocks_tried over the group (blocks_tried > 0)
  ```

- [ ] **Step 1: Write the failing tests**

  Testler `Record`'ları bir yardımcı ile kurar (`rec(method="cart", loss_rate=0.1, burst=0, time_ms=500, delivered=True, ...)`). Diğer alanlar makul varsayılanlar alır.

  ```python
  def test_mean_ci():
      m, h = mean_ci([1.0, 2.0, 3.0]); assert m == 2.0 and math.isclose(h, 1.96 * 1.0 / math.sqrt(3))
      assert mean_ci([5.0]) == (5.0, 0.0) and math.isnan(mean_ci([])[0])

  def test_time_by_groups_and_sorts():
      rs = [rec(loss_rate=0.1, time_ms=600), rec(loss_rate=0.02, time_ms=400), rec(loss_rate=0.1, time_ms=800)]
      (p1, p2) = time_by(rs, "loss_rate", burst=0)["cart"]
      assert (p1.x, p1.mean, p1.n) == (0.02, 400, 1) and (p2.x, p2.mean, p2.n) == (0.1, 700, 2)

  def test_group_with_no_delivery():
      (p,) = time_by([rec(delivered=False, time_ms=math.nan)], "loss_rate")["cart"]
      assert math.isnan(p.mean) and p.delivered == 0.0

  def test_only_fake_rows_raises(tmp_path):  # write_csv with recovery="fake-0.9-40ms"
      with pytest.raises(ValueError): load(path)
      assert len(load(path, allow_fake=True)) == 2

  def test_gain_map_needs_both():
      rs = [rec("cart", 0.1, 0, 600), rec("rs-full", 0.1, 0, 500), rec("cart", 0.05, 0, 400)]
      assert gain_map(rs) == {(0.1, 0.0): 100.0}

  def test_cdf_shares():
      rs = [rec(time_ms=300, waited=False), rec(time_ms=900, waited=True), rec(delivered=False, time_ms=math.nan, waited=True)]
      times, not_waited, delivered = cdf(rs)["cart"]
      assert times == [300, 900] and math.isclose(not_waited, 1 / 3) and math.isclose(delivered, 2 / 3)

  def test_recovery_by_history():
      rs = [rec(history=0, source="iot", blocks_tried=4, blocks_recovered=2), rec(history=0, source="iot", blocks_tried=0, blocks_recovered=0),
            rec(history=3, source="iot", blocks_tried=2, blocks_recovered=2)]
      pts = recovery_by_history(rs)["iot"]
      assert [(p.x, p.mean) for p in pts] == [(0, 0.5), (3, 1.0)]

  def test_mean_matches_experiment_summary():
      # small fake run of cart.sim.experiment.run (FakeTokenizer, fake_recovery) over 2 channels;
      # time_by means equal summary() mean_ms per channel
  ```

- [ ] **Step 2: Run them to verify they fail**

  Run: `uv run --extra dev pytest tests/analysis -v`

  Expected: FAIL (no module).

- [ ] **Step 3: Implement `stats.py`**

- [ ] **Step 4: Run the tests**

  Expected: all pass.

- [ ] **Step 5: Commit**

  ```bash
  git commit -m "feat(analysis): group experiment records into plot-ready statistics"
  ```

---

### Task 2: Grafikler ve komut

**Dosyalar:**
- Oluştur: `src/cart/analysis/figures.py`
- Test: `tests/analysis/test_figures.py`

**Arayüzler:**
- Kullanır: Task 1'in hepsi.
- Üretir:
  ```python
  FIGURES: list[tuple[str, Callable]]   # (name, draw(records, out_dir, methods, fake) -> str | None)
  # draw returns None when written, or the reason it was skipped
  def make_all(records, out_dir, methods: Sequence[str] | None = None,
               fake: bool = False) -> dict[str, str | None]
  def main(argv: Sequence[str] | None = None) -> None
  # args: csv out_dir [--methods a,b,c] [--allow-fake] [--loss 0.1]
  ```
- Görünüm:
  - Her yöntemin sabit bir rengi olur (`cart` her zaman en belirgin renk, kalın çizgi).
  - x ekseni kayıp için yüzde, RTT için ms.
  - Hata çubukları yarı genişlikle çizilir.
  - CDF'de x = ms, y = tamamlanan mesaj oranı, dikey çizgi 600 ms; lejantta "beklemeden: %..".
  - Kazanç haritası: diverging renk (yeşil negatif = CART hızlı), hücre içinde ms değeri.
  - Grafik 7: x = geçmiş mesaj sayısı, y = kurtarılan blok oranı.
  - Başlıkta, `fake` ise "SAHTE LM".
- Atlama kuralları:
  - Grafik 1 ve 4: burst=0'da en az 2 kayıp değeri gerekir.
  - Grafik 2: sabit kayıpta en az 2 burst değeri.
  - Grafik 3: en az 2 RTT.
  - Grafik 5: koşul satırları.
  - Grafik 6: en az 1 hücre.
  - Grafik 7: `blocks_tried > 0` olan CART satırları.

- [ ] **Step 1: Write the failing tests**

  ```python
  plt = pytest.importorskip("matplotlib")

  def test_make_all_writes_files(tmp_path):
      rs = synthetic records: methods cart and rs-full; loss 0, 0.05, 0.1 at burst 0; burst 3 at 0.1;
           rtt 300 and 600; history 0..3, source camel and iot, blocks_tried 3
      result = make_all(rs, tmp_path)
      assert all(v is None for v in result.values()), result
      for name, _ in FIGURES:
          assert (tmp_path / f"{name}.pdf").exists() and (tmp_path / f"{name}.png").exists()

  def test_missing_axis_skips_figure(tmp_path):
      rs = same records but only rtt 600
      result = make_all(rs, tmp_path)
      assert result["3_time_vs_rtt"] and result["1_time_vs_loss"] is None
  ```

- [ ] **Step 2: Run them to verify they fail**

  Run: `uv run --extra dev --with matplotlib pytest tests/analysis -v`

  Expected: FAIL (no module).

- [ ] **Step 3: Implement `figures.py`**

  Use the `Agg` backend.

- [ ] **Step 4: Run the tests with and without matplotlib**

  Run:
  - `uv run --extra dev --with matplotlib pytest tests/analysis`
  - `uv run --extra dev pytest`

  Expected:
  - all pass;
  - without matplotlib, `test_figures` skipped.

- [ ] **Step 5: Commit**

  ```bash
  git commit -m "feat(analysis): draw the seven B7 figures from one command"
  ```

---

### Task 3: Deneme verisi, uçtan uca deneme ve belgeler

**Dosyalar:**
- Oluştur: `src/cart/analysis/demo_data.py`
- Test: `tests/analysis/test_demo_data.py`
- Değiştir:
  - `docs/GOREV_DAGILIMI.md`: B7'ye "Sonuç" maddesi.
  - `docs/IS_PLANI.md`: B7 ✅; "notlar" tablosundaki iki B7 satırı silinir; günlük.

**Arayüzler:**
- Kullanır:
  - `cart.recovery.dataset.load_messages`;
  - `cart.sim.experiment` (`run`, `Channel`, `CART`, `SATELLITE`, `fake_recovery`, `write_csv`);
  - `cart.baselines.methods.RIVALS`;
  - `cart.fakes.FakeTokenizer`.
- Üretir:
  ```python
  CHANNELS: list[Channel]   # none; iid 0.02, 0.05, 0.1; burst 3 and 6 at 0.1
  RTTS = (300.0, 600.0, 900.0)
  def demo_records(messages, rtts=RTTS, channels=CHANNELS, seeds=(0,)) -> Iterator[Record]
  # every channel at RTT 600; only iid-0.1 at the other RTTs (to keep it small)
  def main(out_csv: str, limit: int | None = None) -> None
  # B2 "tune" messages, first `limit`; fake_recovery(0.97, 40)
  ```

- [ ] **Step 1: Write the failing test**

  ```python
  def test_demo_records_cover_axes():
      msgs = load_messages("data/b2/conversations.jsonl", "tune")[:3]
      rs = list(demo_records(msgs))
      assert {r.method for r in rs} >= {"cart", "rs-equal", "tcp-full"}
      assert {r.rtt_ms for r in rs} == {300.0, 600.0, 900.0}
      assert {r.burst for r in rs if r.loss_rate == 0.1} >= {0.0, 3.0, 6.0}
      assert all(r.recovery.startswith("fake") for r in rs)
  ```

- [ ] **Step 2: Run it to verify it fails**

  Expected: FAIL (no module).

- [ ] **Step 3: Implement `demo_data.py`**

- [ ] **Step 4: Run all tests**

  Run: `uv run --extra dev pytest`

  Expected: all pass.

- [ ] **Step 5: Commit**

  ```bash
  git commit -m "feat(analysis): fake-LM demo data across channels and RTTs"
  ```

- [ ] **Step 6: End-to-end run**

  Write outputs to the scratch folder, not to the repo:
  ```bash
  uv run --extra dev python -m cart.analysis.demo_data <scratch>/demo.csv --limit 120
  uv run --extra dev --with matplotlib python -m cart.analysis.figures <scratch>/demo.csv <scratch>/fig --allow-fake
  ```

  Expected:
  - 7 figures, 14 files.
  - Without `--allow-fake`, a clear error.
  - Look at the PNGs and check that they read correctly.
  - Compare the cart/rs-equal/tcp-full ordering at 10% loss with Alperen's table in KARARLAR (same fake model, different messages): same order expected; report if not.

- [ ] **Step 7: Docs and commit**

  - Add to the B7 section of GOREV: "Sonuç (tarih)" with the commands, the fact that only fake data exists so far, and the ordering check.
  - IS_PLANI: B7 ✅, remove the two B7 note rows, add a log line.

  ```bash
  git commit -m "docs: B7 figures reproducible from one command"
  ```
