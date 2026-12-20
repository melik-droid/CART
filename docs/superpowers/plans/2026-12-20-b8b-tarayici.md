# B8b Demonun Tarayıcı Ekranı: Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Amaç:** Terminal demosunun olaylarını, sunumda projeksiyona yansıtılacak bir tarayıcı sayfasında göstermek. Sayfada şunlar olacak:
- seçilmiş kayıp;
- "Sonraki mesaj" düğmesi;
- boşluklu metin ve tamamlanmış hali;
- modelin ilk tahmini ve yedeğin düzeltmesi.

**Mimari:** Üç parça:
- `events.py`: olay biçimi (JSON) ve UDP üzerinden gönderen `Reporter`.
- `proxy.py`: seçilmiş kayıp kipi ve kontrol komutları.
- `web.py`: olayları toplayan, SSE ile sayfaya iten ve düğme komutlarını agent'lara ve proxy'ye ileten süreç, ve tek dosyalık sayfa (`web_page.html`).

Agent'lara `--viewer` ve `--step` eklenir.

**Teknoloji:** Python standart kütüphanesi (`http.server`, `socketserver`, `json`, `socket`, `threading`), düz HTML, CSS ve JS.

**Tasarım:** [GOREV_DAGILIMI.md](../../GOREV_DAGILIMI.md), "B8b. Demonun tarayıcı ekranı".

## Genel kısıtlar

- Portlar:
  - web HTTP 8080;
  - web olay alıcısı UDP 9100;
  - kontrol portları: A 9101, B 9103, proxy 9102.
  - Hepsi komuttan değiştirilebilir, adres `127.0.0.1`.
- Olay: tek satırlık JSON. Her olayda `{"src": "A"|"B"|"proxy", "type": ..., "t": ms}` bulunur. Türler:
  - `packet`: `dir` ("A→B"/"B→A"), `msg`, `pkt`, `kind` ("data"/"control"), `parity_packets`, `dropped`, `retry` (aynı paket daha önce görüldü mü).
  - `sent`: `msg`, `text`, `index` (konuşmadaki sıra).
  - `recover`: `msg`, `segments` (token metinleri; eksikse `null`), `final` (doldurulmuş token metinleri), `guess` (konum → modelin ilk tahmini, yalnızca finalden farklıysa), `ms`.
  - `deliver`: `msg`, `text`, `segments`, `recovered` (konumlar), `ms`, `requests`, `requested_packets`.
  - `acked`, `failed`: `msg`.
  - `mode`: proxy'den, `loss` ("selected"/"random").
- Komut (web → agent ve proxy, UDP JSON):
  - `{"cmd": "next"}`: her iki agent'a gider; sırası gelen agent bir mesaj gönderir.
  - `{"cmd": "loss", "mode": "selected"|"random"}`: yalnızca proxy'ye gider.
- Seçilmiş kayıp:
  - Data paketlerinde `(dir, message_no, packet_no)` ilk kez görülüyorsa ve `packet_no` `--drop` kümesindeyse (varsayılan {1, 2}) paket düşürülür.
  - Kontrol paketleri ve yeniden gönderimler (ikinci görülüş) geçer.
  - Proxy yedek paketleri ayırt edemez, çünkü mesajın veri paketi sayısını bilmez. Bu yüzden `packet` olayına başlıktaki `parity_packets` değerini yazar (`kind` yalnızca "data" ya da "control" olur). Sayfa bir mesajın en büyük paket numarasını gördükçe son `parity_packets` paketi "yedek" olarak boyar.
- `--step` açıksa agent sırası geldiğinde `next` komutunu bekler. Kapalıysa eskisi gibi akar.
- Modelin ilk tahmini:
  - `Recover`'da `equations` varsa, `solve`'dan sonra `recoverer.lm.predict(action.tokens, positions, action.history)` çağrılır (B4 cache'inden gelir). Her konumun en olası token'ı alınır.
  - `guess` = son token'dan farklı olan konumlar.
  - Model yoksa ya da yöntem `cart` ise `guess` boş kalır.
- `core/`, `sim/`, `baselines/`, `interface.py`, `recovery/` değiştirilmez.
- Komut: `uv run --extra dev pytest`. Kod İngilizce, sayfa metinleri Türkçe.

## Dikkat edilecekler

1. **Web süreci kapalıyken agent'lar çalışmaya devam etmeli.** Olay gönderimi hata vermemeli; UDP gönderilir ve unutulur. (Task 1, `test_reporter_without_listener`)
2. **Seçilmiş kipte yeniden gönderilen paket ikinci kez düşürülmemeli.** Yoksa mesaj hiç tamamlanmaz. (Task 1, `test_selected_drop_only_first_sight`)
3. **Sayfa sonradan açılırsa** o ana kadarki olaylar da gelmeli. Sunucu olayları saklar ve yeni bağlanana baştan yollar. (Task 2, `test_late_subscriber_gets_history`)
4. **`--step` açıkken iki agent da aynı `next` komutunu alır:** yalnızca sırası gelen göndermeli. (Task 3, `test_step_mode_sends_one_message_per_next`)
5. **Metinde HTML karakterleri** (`<`, `&`, `"`): sayfa metni `textContent` ile basmalı, `innerHTML` ile değil. (Task 2, sayfa kodunda; incelemede kontrol)

---

### Task 1: Olaylar ve seçilmiş kayıp

**Dosyalar:**
- Oluştur: `src/cart/udp/events.py`
- Değiştir: `src/cart/udp/proxy.py`
- Test: `tests/udp/test_udp_events.py`

**Arayüzler:**
```python
# events.py
class Reporter:
    def __init__(self, src: str, viewer: tuple[str, int] | None) -> None   # None: does nothing
    def emit(self, type: str, **fields) -> None    # adds src and t (monotonic ms), sends one datagram, never raises

class SelectedLoss:      # proxy.py
    def __init__(self, drop: set[int]) -> None
    def decide(self, direction: str, data: bytes) -> bool     # True: drop
    # data packets only (decode; ControlPacket or malformed -> False); first sight of (dir, msg, pkt) only
```
- `Proxy` alır: `selected: SelectedLoss | None`, `mode` ("selected"/"random"), `reporter`, `control: socket | None`.
  - `step` kontrol socket'ini de dinler: `{"cmd": "loss", ...}` kipi değiştirir ve `mode` olayı yayar.
  - Seçilmiş kipte karar `SelectedLoss` ile verilir; düşen paket yine bir çerçeve tutar (`Channel.admit` çağrılır, sonuç yok sayılır).
  - Her paket için `packet` olayı yayılır.

- [ ] **Step 1: Failing tests**

  ```python
  def test_reporter_without_listener():
      Reporter("A", ("127.0.0.1", free_port())).emit("sent", msg=0)   # no error
      Reporter("A", None).emit("sent", msg=0)

  def test_reporter_sends_json(): # bind a socket, emit, recv, json.loads -> src, type, t, msg

  def test_selected_drop_only_first_sight():
      # build real data packets with cart-fec endpoint (tokenizer) sending TEXT;
      # sel = SelectedLoss({1, 2}); first pass: packets 1 and 2 dropped, 0 and 3 not;
      # second pass of the same packets: none dropped; a control packet (ACK bytes) never dropped
  ```

- [ ] **Step 2: Run to fail → Step 3: implement → Step 4: `uv run --extra dev pytest tests/udp` → Step 5: commit**

  Commit: `feat(udp): demo events and selected loss in the proxy`

---

### Task 2: Web süreci ve sayfa

**Dosyalar:**
- Oluştur: `src/cart/udp/web.py`, `src/cart/udp/web_page.html`
- Test: `tests/udp/test_udp_web.py`

**Arayüzler:**
```python
class Hub:                       # pure, thread-safe event store
    def add(self, event: dict) -> None
    def since(self, index: int) -> list[dict]
    def wait(self, index: int, timeout: float) -> list[dict]   # blocks until new events
class WebServer:
    def __init__(self, http_port, event_port, controls: dict[str, tuple[str, int]]) -> None
    # controls: {"A": addr, "B": addr, "proxy": addr}
    def start(self) -> None      # threads: UDP receiver into Hub, ThreadingHTTPServer
    def stop(self) -> None
# HTTP: GET / -> page; GET /events -> text/event-stream, all events from 0 then new ones;
#       POST /control (JSON {"cmd": ...}) -> forwarded: "next" to A and B, "loss" to proxy
def main(argv=None)   # python -m cart.udp.web [--http 8080 --events 9100 --a 9101 --b 9103 --proxy 9102]
```
- Sayfa (`web_page.html`, tek dosya, vanilla JS):
  - Taslaktaki yerleşim.
  - `EventSource("/events")`.
  - Mesaj başına durum: paket şeridi `packet` olaylarından kurulur. Gelen metin `recover.segments`'ten (eksik → "___"), tamamlanan metin `deliver.segments`'ten gelir; `recovered` konumları yeşil. Etiketler: `guess` her biri için "model X dedi → yedek Y", "hash tuttu", süre.
  - Sayaç: yedek (`recover` olmadan teslim edilip kayıp paketi olan mesaj), model (`recover`), yeniden isteme (`requests > 0`).
  - Düğmeler `fetch("/control", {method: "POST"})`.
  - Metinler `textContent` ile basılır.

- [ ] **Step 1: Failing tests**

  ```python
  def test_hub_since_and_wait():  # add 2, since(0)==2 events, wait(2, 0.1)==[] , thread adds -> wait returns it
  def test_late_subscriber_gets_history():
      # start WebServer on free ports; send 3 event datagrams; then open GET /events (urllib, read with timeout)
      # first 3 "data:" lines parse to the 3 events
  def test_control_is_forwarded():
      # bind fake A, B, proxy sockets; POST {"cmd":"next"} -> A and B get it; POST {"cmd":"loss","mode":"random"} -> only proxy
  def test_page_served():  # GET / contains "Sonraki mesaj" and "EventSource"
  ```

- [ ] **Step 2–5:** fail → implement → `uv run --extra dev pytest tests/udp` → commit

  Commit: `feat(udp): browser view of the demo with server-sent events`

---

### Task 3: Agent'ları bağlamak, uçtan uca ve belgeler

**Dosyalar:**
- Değiştir: `src/cart/udp/agent.py`, `src/cart/udp/host.py` (olay kancası: `Recover` sonrası `recover` olayı)
- Test: `tests/udp/test_udp_step.py`
- Belgeler: GOREV B8b "Sonuç", IS_PLANI (B8b ✅, günlük), README (demo komutları)

**Arayüzler:**
- Agent: `--viewer 9100`, `--control PORT` (A 9101, B 9103), `--step`.
  - `play` şunları yayar: `sent`, `deliver`, `acked`, `failed`.
  - Host `Recover`'dan sonra `recover` olayını yayar. Bunun için `UdpHost`'a `on_recover(action, results)` kancası eklenir; agent bu kancada `guess`'i hesaplar.
- `--step`: `play` döngüsünde sıra bendeyse ve gönderme koşulu sağlanmışsa, `next` komutu gelene kadar beklenir (kontrol socket'i `step` içinde okunur). İlk mesaj da `next` bekler.

- [ ] **Step 1: Failing test**

  ```python
  def test_step_mode_sends_one_message_per_next():
      # in-process: proxy (no loss), two hosts, play() of each in threads with step=True and control sockets;
      # send {"cmd":"next"} to both 3 times with pauses; after each, exactly one more "sent" in total
  ```

- [ ] **Step 2–4:** fail → implement → all tests

  Commit: `feat(udp): agents report to the browser view and wait for the presenter`

- [ ] **Step 5: Manual run**

  Open these processes, logs in scratch:
  - `web`;
  - `proxy --mode selected`;
  - agent B and agent A with `--lm real --cache <scratch>/demo.sqlite --script iot-00 --step --viewer 9100`.

  Then:
  1. Open the page in the browser (claude-in-chrome if available, otherwise ask the user).
  2. Press "Sonraki mesaj" a few times.
  3. Take a screenshot.

  Expected: gaps, completed text, at least one "model X → yedek Y" or a "yedek tamamladı" message, counter moving.

  Stop only the processes started here.

- [ ] **Step 6: Docs and commit**

  - GOREV B8b "Sonuç": the commands and what was seen.
  - IS_PLANI: B8b ✅ and a log line.
  - README: the browser demo commands.

  Commit: `docs: B8b browser view of the demo`
