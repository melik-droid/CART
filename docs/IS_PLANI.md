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
| 7 | A7. CART + FEC | A4 | ✅ |
| 8 | A6. Sionna kayıp listeleri. **Zorunlu, kesilemez:** 30 puanlık bonusun parçası | A1 | ✅ |

## Melik (B)

| Sıra | İş | Ne gerekir? | Durum |
|---|---|---|---|
| 1 | B1c. Daha büyük paketlerin ölçümü: 8, 16, 24 token | | ✅ |
| 2 | B3. Exact alan tespiti | | ✅ |
| 3 | B4. LM modülü | | ✅ |
| 4 | B5. Aday arama ve digest kontrolü | B4 | ✅ |
| 5 | B2. Mesaj veri seti | B3 | ✅ |
| 6 | B8. UDP sürücüsü ve demo (terminal) | A3 | ✅ |
| 6b | B8b. Demonun tarayıcı ekranı | B8 | ✅ |
| 7 | B7. Analiz ve grafik kodu | A5 | ✅ |

### Melik'in işleri için notlar

Alperen'in bitirdiği işlerden çıkan ve bu işleri etkileyen bilgiler. İş bitince notu silinir.

| İş | Not |
|---|---|
| B7 | Başlayabilir. Veri her mesaja bir satırlık CSV; sütunların anlamı `src/cart/sim/experiment.py` içindeki `Record` sınıfında. Örnek dosya: `python -m cart.sim.experiment ornek.csv`. `recovery` sütunu `fake` ile başlayan satırlar sonuç sayılmaz. |
| B7 | Yöntem adları (`method` sütunu): `cart`, `tcp-small`, `tcp-full`, `one-packet`, `xor-small`, `xor-full`, `rs-small`, `rs-full`, `rs-equal`. Anlamları `src/cart/baselines/methods.py` içinde. |
| B7 | Sionna kayıplarıyla koşulan satırlarda `channel` sütunu liste adıdır, örneğin `robust_rural_3kmh_-2dB` (hat, ortam, hız, sinyal seviyesi). Sinyal seviyesi ayrı sütun değil, addan okunur. Veri hızı listeye göre değişir (`rate_bps` 26.000 veya 10.000); iki hattın süreleri aynı grafikte ortalanmamalı. Listeler [data/README.md](../data/README.md) içinde anlatılıyor. |
| B8 | Demo için hazır örnek: yarısı eksik bir mesaj ve tamamlanmış hali, [SUNUM.md](SUNUM.md) 3. bölüm. |
| B7 | A7 ile gelen yöntemler: `cart-fec`, `cart-fec-2`, `cart-fec-equal`. Aynı yedek sayılı rakipleri sırasıyla `rs-full`, `rs-2`, `rs-equal`; grafiklerde bu çiftler yan yana gösterilmeli. Gerçek modelli örnek veri: `docs/deneyler/deney_4/satirlar.csv.gz`. |
| B4, B5 | CART + FEC, `MaskedLM.predict` ve `LMRecoverer`'ı değiştirmeden kullanıyor: `ParityRecoverer` (`src/cart/baselines/solver.py`) `LMRecoverer`'dan türer ve `solve` ekler. `interface.py` değişmedi. `predict` veya `LMRecoverer.__init__` değişirse `tests/test_hybrid.py` koşulmalı. |
| B8 | CART + FEC için sürücüde tek ek iş var: `Recover` olayında `equations` doluysa `recover(...)` yerine `recoverer.solve(action.equations, action.history)` çağrılır. Örnek: `src/cart/sim/session.py`. Yalnızca digest'li CART kullanılacaksa hiçbir şey değişmez. |

## Buluşma noktaları (birlikte)

| Sıra | İş | Ne gerekir? | Durum |
|---|---|---|---|
| 1 | **Sunumun hikâyesi:** problem, fikir, gelecek vizyonu ve slayt sırası. Notlar hazır: [SUNUM.md](SUNUM.md) | | ⬜ |
| 2 | **Entegrasyon:** sahte `recover` yerine gerçeği takılır, CART uçtan uca çalışır | A3, B5 | ✅ |
| 3 | **Ana deneyler:** CART, rakipler ve CART + FEC; sonuç grafikleri. 1. kısım varsayımsal kanallar (DENEY_5), 2. kısım Sionna (DENEY_6, A6 bekleniyor) | Entegrasyon, A4-A7, B2, B7 | 🔄 |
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

- **Projenin ana yöntemi CART + FEC mi olsun?** Digest'li CART %20'ye kadar bağımsız kayıpta FEC'ten yavaş, yalnızca %30 burst'te 1 yedekli FEC'i belirgin geçiyor; CART + FEC uzun mesajda ve %10 üstü bağımsız kayıpta FEC'ten hızlı ([DENEY_4.md](deneyler/DENEY_4.md)). Sionna kayıplarında ise 5 listenin yalnızca 1'inde belirgin hızlı, ama hepsinde daha az mesaj yeniden istiyor ([DENEY_7.md](deneyler/DENEY_7.md) 5. bölüm). Öneri (Alperen'in ajanı): evet; digest'li CART ilk sürüm olarak raporda ve karşılaştırmalarda kalsın. Alperen ve Melik birlikte karar verecek.
- **Ana deneyler hangi hatla yapılsın?** Karardaki 26 kbps, 3GPP'nin GEO sinyal seviyelerinde (-10,5 ile -2,2 dB) çalışmıyor; 10 kbps'lik, 4 tekrarlı hat üst kısmında çalışıyor ([DENEY_7.md](deneyler/DENEY_7.md) 3. bölüm). Öneri (Alperen'in ajanı): ana sonuçlar 10 kbps (`robust`) listeleriyle, 26 kbps iyi sinyal örneği olarak ikinci sırada. Alperen ve Melik birlikte karar verecek.
- Uydu çerçeve boyutu (85 B): 680 bit, srsRAN kodunun TS 36.213'ten (v13.2.0) aktardığı NB-IoT uplink ve downlink blok boyutları arasında var. Standardın kendi metninden henüz bakılmadı.
- Uydu çerçeve boyutu (85 B): 680 bit, srsRAN kodunun TS 36.213 Tablo 16.5.1.2-2'den (v13.2.0) aktardığı NB-IoT uplink blok boyutları arasında var. Standardın kendi metninden henüz bakılmadı.

## Günlük

En yeni kayıt en üstte.

| Tarih | Kim | Ne oldu? |
|---|---|---|
| 20 Aralık 2026 | Alperen | A6 bitti: Sionna 2 ve OpenNTN ile 29 uydu kayıp listesi (`data/sionna/`), simülatör `load_trace` ile okuyor ([DENEY_7.md](deneyler/DENEY_7.md)). Kayıplar art arda geliyor; 26 kbps GEO sinyal seviyesinde çalışmıyor. A'nın tek başına yapacağı iş kalmadı. |
| 20 Aralık 2026 | Melik | Ana deney 1. kısım ([DENEY_5](deneyler/DENEY_5.md)): görülmemiş 1.086 mesaj, gerçek model, 3 tohum. Uzun mesajlarda %10 kayıpta `cart-fec` 498 ms, aynı yedekli `rs-full` 547 ms (eşli −49 ± 12 ms), %20'de −158 ms; kısa mesajlarda fark yok. 2. kısım (Sionna, DENEY_6) A6'yı bekliyor. |
| 20 Aralık 2026 | Melik | B8b bitti: demonun tarayıcı ekranı (`cart.udp.web`), seçilmiş kayıp, "Sonraki mesaj" düğmesi, boşluklu ve tamamlanan metin, modelin düzeltilen tahminleri. Mac'te gerçek modelle denendi. |
| 20 Aralık 2026 | Melik | B7'ye CART + FEC eklendi: ana yöntem `cart-fec`, eşleştirme grafikleri (8, 9). Colab T4'te `tune` mesajlarıyla gerçek modelli ön veri (`data/b7/onsonuc_tune.csv.gz`). Bu kısa mesajlarda CART + FEC ile rakibi arasındaki farklar, düşük kayıptaki yaklaşık 3 ms'lik hash maliyeti dışında, gürültü içinde; DENEY_4'ün kısa mesaj sonucuyla (5. bölüm) uyumlu. |
| 20 Aralık 2026 | Melik | Karar (Alperen ve Melik): projenin ana yöntemi CART + FEC; digest'li CART ilk sürüm olarak kalır (`KARARLAR.md` 11. bölüm). |
| 20 Aralık 2026 | Melik | B8 (terminal) bitti: `src/cart/udp/`, iki agent ve kayıp ekleyen proxy ayrı süreçlerde UDP üzerinden konuşuyor; B2'deki bir konuşma `--script` ile oynatılıyor, LM'in kurtardığı token'lar yeşil. Tarayıcı ekranı (B8b) sonraya kaldı. Mac'te model süresi torch kurulu olmadığı için ölçülmedi. |
| 20 Aralık 2026 | Melik | B7 bitti: `src/cart/analysis/`, 7 grafik (süre-kayıp, süre-burst, süre-RTT, maliyet, CDF, kazanç haritası, geçmiş-kurtarma) tek komutla PDF ve PNG olarak üretiliyor. Şimdilik yalnızca sahte LM'li deneme verisiyle denendi. |
| 20 Aralık 2026 | Alperen | A7 bitti: CART + FEC, gerçek modelle ölçüldü ([DENEY_4.md](deneyler/DENEY_4.md)). Uzun mesajda %10 ve üstü kayıpta aynı yedekli FEC'ten hızlı (%10'da 505 ve 535 ms); kısa ve ilk mesajlarda kazanç yok. A7, A6'nın önüne alındı; A6 (Sionna) zorunlu ve sırada. |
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
