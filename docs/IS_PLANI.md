# CART: İş Planı

Projenin nerede olduğunu ve işlerin sırasını gösteren tek yer burasıdır. İşlerin ayrıntısı ve "bitti sayılır" koşulları [GOREV_DAGILIMI.md](GOREV_DAGILIMI.md) dosyasında, tasarım gerekçeleri [KARARLAR.md](KARARLAR.md) dosyasındadır.

**Roller:** A (protokol ve ağ) Alperen, B (kurtarma ve veri) Melik.

## Nasıl kullanılır?

- Herkes kendi listesini yukarıdan aşağıya yapar. Sıradaki iş bir şey bekliyorsa bir sonrakine geçer.
- Başlayınca durumu 🔄, "bitti sayılır" koşulu sağlanınca ✅ yap ve günlüğe tek satır ekle.
- Bir karar değişirse önce `KARARLAR.md` güncellenir.

Durumlar: ⬜ başlamadı · 🔄 sürüyor · ✅ bitti · ⛔ bekliyor

## Başlamadan önce (birlikte)

| Sıra | İş | Durum |
|---|---|---|
| 1 | Rolleri paylaşmak | ✅ |
| 2 | `recover` arayüzü | ✅ |
| 3 | Paket içeriği: token numarası | ✅ |
| 4 | Teslim ve bonus koşullarını öğrenmek (`KARARLAR.md` 14. bölüm) | ✅ |

## Alperen (A)

| Sıra | İş | Ne gerekir? | Durum |
|---|---|---|---|
| 1 | Kod iskeleti: klasörler, testler, bağımlılıklar | | ✅ |
| 2 | A1. Simülatör | Kod iskeleti | ✅ |
| 3 | A2. Packetizer ve paket formatı | Kod iskeleti | ✅ |
| 4 | A3. Gönderici ve alıcı mantığı (sahte `recover` ile) | A1, A2 | ✅ |
| 5 | A5. Ölçüm kaydı | A3 | ✅ |
| 6 | A4. Rakipler: TCP tarzı, FEC, tek büyük paket | A3 | ✅ |
| 7 | A6. Sionna kayıp listeleri (30 puanın parçası) | A1 | ⬜ |
| 8 | A7. CART + FEC | A4 | ⬜ |

## Melik (B)

| Sıra | İş | Ne gerekir? | Durum |
|---|---|---|---|
| 1 | B1c. Daha büyük paketlerin ölçümü: 8, 16, 24 token | | ✅ |
| 2 | B3. Exact alan tespiti | | ✅ |
| 3 | B4. LM modülü | | ✅ |
| 4 | B5. Aday arama ve digest kontrolü | B4 | ✅ |
| 5 | B2. Mesaj veri seti | B3 | ✅ |
| 6 | B8. UDP sürücüsü ve demo | A3 | ⬜ |
| 7 | B7. Analiz ve grafik kodu | A5 | 🔄 |

### Melik'in işleri için notlar

Alperen'in bitirdiği işlerden çıkan ve bu işleri etkileyen bilgiler. İş bitince notu silinir.

| İş | Not |
|---|---|
| B7 | Başlayabilir. Veri her mesaja bir satırlık CSV; sütunların anlamı `src/cart/sim/experiment.py` içindeki `Record` sınıfında. Örnek dosya: `python -m cart.sim.experiment ornek.csv`. `recovery` sütunu `fake` ile başlayan satırlar sonuç sayılmaz. |
| B7 | Yöntem adları (`method` sütunu): `cart`, `tcp-small`, `tcp-full`, `one-packet`, `xor-small`, `xor-full`, `rs-small`, `rs-full`, `rs-equal`. Anlamları `src/cart/baselines/methods.py` içinde. |
| B4, B5 | Sahte LM ile ilk karşılaştırmada CART, dolu çerçeveli FEC'ten yavaş çıktı; model kusursuz olsa da `rs-equal` önde (`KARARLAR.md` 7. bölüm). LM, FEC'in üstüne de konabilir (A7); `recover` arayüzü değişmez. |
| B8 | Başlayabilir. Protokolün tamamı `src/cart/core/endpoint.py` içindeki `Endpoint` sınıfında. UDP sürücüsünün yapacakları `core/events.py` içinde yazılı, örnek sürücü `src/cart/sim/session.py`. |

## Buluşma noktaları (birlikte)

| Sıra | İş | Ne gerekir? | Durum |
|---|---|---|---|
| 1 | **Sunumun hikâyesi:** problem, fikir, gelecek vizyonu ve slayt sırası | | ⬜ |
| 2 | **Entegrasyon:** sahte `recover` yerine gerçeği takılır, CART uçtan uca çalışır | A3, B5 | ⬜ |
| 3 | **Ana deneyler:** CART, rakipler ve CART + FEC; sonuç grafikleri | Entegrasyon, A4-A7, B2, B7 | ⬜ |
| 4 | **Rapor:** Overleaf'te, IEEE LaTeX formatında | Ana deneyler | ⬜ |
| 5 | **Sunumun son hali ve prova** (25 dakika, demo dahil) | Ana deneyler, B8 | ⬜ |
| 6 | **MS Teams'e yükleme:** sunum, belgeler, kod | Hepsi | ⬜ |

**Zaman kalırsa:** B6 confidence eşiği, uyarlamalı akış.

## Biten işler

- Proposal ve tasarım kararları
- B1. Ön deney: model, paket boyutu, geçmiş (Melik)
- B1b. İkinci deney: çoklu kayıp, burst, gönderme sırası, token dağıtımı (Alperen)

## Açık sorular

Cevaplanınca buradan silinir; sonuç bir kararsa `KARARLAR.md` dosyasına yazılır.

- **CART, FEC'in üstüne mi kurulsun?** Şu anki haliyle FEC'ten yavaş (`KARARLAR.md` 7. bölüm). Öneri: A7 öne alınsın; ilk kayıpları FEC, kalanını LM kurtarsın.
- Uydu çerçeve boyutunun (85 B) 3GPP standardından doğrulanması.

## Günlük

En yeni kayıt en üstte.

| Tarih | Kim | Ne oldu? |
|---|---|---|
| 19 Aralık 2026 | Alperen | A4 bitti: 8 rakip `src/cart/baselines/` içinde. Sahte LM ile ilk karşılaştırma: CART %5 ve üstü kayıpta TCP tarzından hızlı, FEC'ten yavaş. |
| 19 Aralık 2026 | Melik | B2 bitti: `data/b2/conversations.jsonl`, 80 konuşma × 12 mesaj (CAMEL'den 60, elle yazılmış 20 JSON'lu uydu IoT), `tune` ve `final` bölümleri. Yükleyici: `cart.recovery.dataset.load_messages`. CAMEL mesajlarının %18'i tek pakete sığıyor. |
| 19 Aralık 2026 | Melik | B5 bitti: gerçek `recover` (`LMRecoverer`, `src/cart/recovery/recoverer.py`), simülatöre `lm_recovery(lm)` ile bağlanır. Colab T4: 1 paket kaybında blokların %96,7'si, 2 pakette %94,5'i kurtarıldı; 2 pakette blokların %20'sinin digest'i de kayboluyor. 4 byte'ta yanlış kabul yok, kısaltılmış digest'le formül doğrulandı. |
| 19 Aralık 2026 | Melik | B4 bitti: `MaskedLM.predict` (`src/cart/recovery/lm.py`), ölçülen süre sonuçla birlikte SQLite cache'e yazılır. Colab T4'te deney 3 tekrarlandı: tek kayıpta %96,4 (önce %96,9), art arda 3 kayıpta %96,1 (önce %96,2), model 27-28 ms. |
| 19 Aralık 2026 | Melik | A2'deki yeni paket formatı (pakette 3 blok, exact paketler iki kez) onaylandı. B4 tasarımı `GOREV_DAGILIMI.md` B4 bölümünde; plan `docs/superpowers/plans/2026-12-19-b4-lm-modulu.md`. |
| 19 Aralık 2026 | Alperen | A5 bitti: `src/cart/sim/experiment.py` her mesaj için CSV'ye bir satır yazar. B7 başlayabilir; sahte LM'li örnek dosya: `python -m cart.sim.experiment ornek.csv`. |
| 19 Aralık 2026 | Alperen | A3 bitti: gönderici, alıcı ve ikisini birleştiren `Endpoint` (`src/cart/core/`), simülatör sürücüsü (`src/cart/sim/session.py`). B8 aynı `Endpoint`'i kullanır; sürücünün yapacakları `core/events.py` içinde yazılı. Karar: `elapsed_ms`, `recover` çağrısının başından o sonuca kadar geçen süredir (`GOREV_DAGILIMI.md`, Arayüz). |
| 19 Aralık 2026 | Alperen | A2 bitti (`src/cart/core/`). Kararlar: pakette 3 blok, exact paketler iki kez, ana hız 26 kbps, sunum Türkçe, kalan her şey İngilizce. `recover` arayüzü değişmedi; "paket numarası" artık blok numarası. |
| 19 Aralık 2026 | Alperen | A1 simülatörü bitti (`src/cart/sim/`). Küçük paketlerin düşük veri hızında çok süre tuttuğu görüldü, iki açık soru eklendi. |
| 19 Aralık 2026 | Melik | B3 bitti: `ModernBertTokenizer` (`tokenize_message`, `decode`) ve exact kuralları `src/cart/recovery/` içinde. 100 mesajlık elle etiketlenmiş sette exact karakterlerin %0,4'ü kaçırıldı (yalnızca rakamsız ID). Arayüz bölümü `tokenize_message` ve `decode` ile güncellendi. |
| 18 Aralık 2026 | Alperen | Kod iskeleti kuruldu: `src/cart/`, testler, arayüz (`interface.py`) ve sahte tokenizer ile `recover` (`fakes.py`). |
| 18 Aralık 2026 | Melik | Üçüncü deney (paket boyu ve geçmiş) ölçüldü: [DENEY_3.md](deneyler/DENEY_3.md). 8 token'lık paket seçildi. |
| 17 Aralık 2026 | Alperen, Melik | Pakete metin yerine token numarası konmasına karar verildi, paket formatının ilk hali yazıldı. |
| 17 Aralık 2026 | Alperen | Teslim ve bonus koşulları netleşti: asıl iş 25 dakikalık konsept sunumu, Sionna ve implementasyon 30, IEEE LaTeX formatında rapor 20 puan. Konferansa katılınmayacak. |
| 17 Aralık 2026 | Alperen, Melik | Roller paylaşıldı (A Alperen, B Melik). Dolu çerçeveli rakip ve CART + FEC ana plana alındı, `recover` arayüzü onaylandı. |
| 17 Aralık 2026 | Alperen | UDP ve demonun B rolüne geçmesi onaylandı. Bu plan oluşturuldu. |
| 17 Aralık 2026 | Alperen | İkinci deney bitti, kararlar güncellendi: [DENEY_2.md](deneyler/DENEY_2.md) |
| 17 Aralık 2026 | Melik | Ön deney bitti, ModernBERT large seçildi: [DENEY_1.md](deneyler/DENEY_1.md) |
