# CART: İş Planı

Projenin nerede olduğunu ve işlerin sırasını gösteren tek yer burasıdır. İşlerin ayrıntısı ve "bitti sayılır" koşulları [GOREV_DAGILIMI.md](GOREV_DAGILIMI.md) dosyasında, tasarım gerekçeleri [KARARLAR.md](KARARLAR.md) dosyasındadır.

**Roller:** A (protokol ve ağ) Alperen, B (kurtarma ve veri) Melik.

## Nasıl kullanılır?

- Herkes kendi listesini yukarıdan aşağıya yapar. Sıradaki iş bir şey bekliyorsa bir sonrakine geçer.
- Başlayınca durumu 🔄, "bitti sayılır" koşulu sağlanınca ✅ yap ve günlüğe tek satır ekle.
- Bir karar değişirse önce `KARARLAR.md` güncellenir.

Durumlar: ⬜ başlamadı · 🔄 sürüyor · ✅ bitti · ⛔ bekliyor

## Alperen (A)

| Sıra | İş | Ne gerekir? | Durum |
|---|---|---|---|
| 1 | A8. Sionna listelerinin kanal adı: grafik kodu `sionna` ile başlayan adları tanıyor, listeler `robust_` ve `fast_` ile başlıyor | | ✅ |
| 2 | A9. Rapor iskeleti (IEEE LaTeX) ve A'nın rapor bölümleri | | ✅ |
| 3 | A10. Kısa literatür taraması: tahmini FEC ile birleştiren çalışmalar; 85 B'nin 3GPP metninden kontrolü | | ✅ |
| 4 | A11. Slaytların ilk taslağı ([sunum/](../sunum/)) | Sunumun hikâyesi | ✅ |

## Melik (B)

| Sıra | İş | Ne gerekir? | Durum |
|---|---|---|---|
| 1 | B9. Ana deney, 2. kısım: Sionna kayıplarıyla ([DENEY_6](deneyler/DENEY_6.md)) | A8 | ✅ |
| 2 | B10. B'nin rapor bölümleri. LM ve veri seti bölümleri hemen yazılabilir, sonuçlar B9'u bekler | A9 (iskelet), B9 (sonuçlar) | ✅ |
| 3 | B11. Demonun sunum bilgisayarında denenmesi ve yedek ekran kaydı | | ✅ |

### Melik'in işleri için notlar

Alperen'in bitirdiği işlerden çıkan ve bu işleri etkileyen bilgiler. İş bitince notu silinir.

| İş | Not |
|---|---|
| Sunum | Slaytların güncel sürümü: `sunum/CART_Sunum_v2.pptx` (17 slayt), konuşmacı notları `sunum/KONUSMACI_NOTLARI.md`. v2'de iki yeni slayt var: 6 (kelimeleri neden farklı paketlere dağıtıyoruz) ve 15 (nerede işe yarayabilir). Notlarda 10-14. slaytlar (ilk deney, demo, test düzeni, sonuçlar, sınırlar) Melik'e, kalanı Alperen'e yazıldı. Yer açmak için Melik'in 10. slaytı 3:00'dan 2:35'e indi, demo 4:00 kaldı. Hikâye ve bölüşüm Melik'in onayını bekliyor. Yedek demo kaydı sunum günü 11. slayt için elde olmalı. Alperen'in Mac'inde `.venv` içinde torch yok, demo orada açılacaksa `.[lm]` kurulmalı. |
| B4, B5 | `MaskedLM.predict` veya `LMRecoverer.__init__` değişirse `tests/test_hybrid.py` koşulmalı: CART + FEC ikisini de kullanıyor. |

## Buluşma noktaları (birlikte)

| Sıra | İş | Ne gerekir? | Durum |
|---|---|---|---|
| 1 | **Sunumun hikâyesi:** problem, fikir, gelecek vizyonu ve slayt sırası. Notlar: [SUNUM.md](SUNUM.md). Alperen'in seçtiği sırayla ilk sürüm yapıldı (A11), Melik'in onayı bekleniyor | | 🔄 |
| 2 | **Ana deneyler:** 1. kısım bitti ([DENEY_5.md](deneyler/DENEY_5.md)), 2. kısım bitti ([DENEY_6.md](deneyler/DENEY_6.md)) | B9 | ✅ |
| 3 | **Rapor:** özet, giriş, sonuç ve son okuma birlikte; Overleaf'te, IEEE LaTeX formatında. "First" / "novel" denmez ([KARARLAR.md](KARARLAR.md) 13. bölüm). Bitince son hali `report/` içine alınır | A9, A10, B10 | ⬜ |
| 4 | **Sunumun son hali ve prova** (25 dakika, demo dahil). `SUNUM.md` içindeki ön sayılar ana deneylerinkiyle değiştirilir | A11, B9, B11 | ⬜ |
| 5 | **MS Teams'e yükleme:** sunum, belgeler, kod | Hepsi | ⬜ |

**Zaman kalırsa:** B6 confidence eşiği, uyarlamalı akış.

## Biten işler

- **Birlikte:** proposal, tasarım kararları, roller, `recover` arayüzü, paket içeriği, teslim ve bonus koşulları, entegrasyon (gerçek LM ile uçtan uca).
- **Alperen:** kod iskeleti, A1 simülatör, A2 paket formatı, A3 gönderici ve alıcı, A4 rakipler, A5 ölçüm kaydı, A6 Sionna kayıp listeleri, A7 CART + FEC, B1b ikinci deney.
- **Melik:** B1 ön deney, B1c paket boyutu, B2 veri seti, B3 exact alanlar, B4 LM modülü, B5 aday arama, B7 grafik kodu, B8 ve B8b demo, ana deneyin 1. kısmı.

## Açık sorular

Cevaplanınca buradan silinir; sonuç bir kararsa `KARARLAR.md` dosyasına yazılır.

- **Göndericinin 200 ms'lik LM payı gerekli mi?** (`Timing.recover_ms`, Alperen'in kodu) CART + FEC'te gönderici cevabı 200 ms daha uzun bekliyor; bütün mesaj ya da cevap kaybolunca bu, kısa mesajdaki kazancı siliyor gibi görünüyor ([DENEY_6.md](deneyler/DENEY_6.md) 5. bölüm). Değiştirilirse yeni mesajlarla yeni deney gerekir; teslimden önce yalnızca raporda sınır olarak yazıldı.
- **`data/b2/iot.jsonl` hangi lisansla paylaşılacak?** Depoda lisans dosyası yok ([data/README.md](../data/README.md)). Alperen ve Melik birlikte karar verecek.

## Günlük

En yeni kayıt en üstte.

| Tarih | Kim | Ne oldu? |
|---|---|---|
| 21 Aralık 2026 | Melik | Demonun kayıt sürümü yayında: https://cart.melik.dev (`GOREV_DAGILIMI.md` B11). |
| 21 Aralık 2026 | Melik | Demo sayfası yenilendi: Türkçe, sunumun tarzında, sade konuşma, mesaj başına 8 açıklamalı adım; teknik ayrıntı `/details` sayfasında (`GOREV_DAGILIMI.md` B11). Yedek kayıt eski ekranla çekilmişti, yeniden çekilmeli. |
| 21 Aralık 2026 | Alperen | Sunumun ikinci sürümü (`CART_Sunum_v2`, 17 slayt): interleaving ve kullanım senaryoları eklendi, süre 25 dakika. Interleaving için tek mesajlık ek ölçüm: aynı 2 paket kaybolunca modelin ilk tahmini dağıtılmış halde 52/69, sıralı halde 11/72 doğru (`sunum/kaynak/dagitim.txt`; gösterim, rapora girmez). |
| 21 Aralık 2026 | Alperen | A11 bitti: 15 slaytlık Türkçe sunum, PDF ve konuşmacı notları `sunum/` içinde. Sonuç sayıları DENEY_5 ve DENEY_6'dan; 3, 5, 7 ve 8. slaytlardaki örnek `sunum/kaynak/ornek.py` ile gerçek modelden üretildi. |
| 21 Aralık 2026 | Alperen | Birleşmeden kalanlar temizlendi: 85 B açık sorusu (A10'da cevaplandı) ve biten B9, B10 notları silindi. |
| 21 Aralık 2026 | Melik | B11 bitti: demo tek komutla açılıyor (`python -m cart.udp.demo`), Melik'in Mac'inde iki tam prova sorunsuz, yedek ekran kaydı hazır (depoda değil, Melik'te). İki sorun bulunup düzeltildi (`GOREV_DAGILIMI.md` B11). |
| 21 Aralık 2026 | Melik | B10 bitti: B'nin rapor bölümleri Overleaf'te (`recovery.tex`, `results.tex`, `evaluation.tex` içinde "Messages" ve "Method"); sayılar DENEY_5 ve DENEY_6'dan. `refs.bib`'e üç veri seti, `figures/`'a `satellite_results.pdf` eklendi. Giriş, özet ve sonuç birlikte yazılacak. Alperen'e: yöntem tablosu (Table IV) sütundan taşıyor, Overleaf'teki `make_figures.py` depodakinden eski. |
| 21 Aralık 2026 | Melik | B9 bitti ([DENEY_6](deneyler/DENEY_6.md)): 14 Sionna listesi, 364.896 satır, gerçek model. Uzun mesajda `cart-fec`, `rs-full`'ü 9 listede anlamlı geçti (şehir 0 dB: 837 ve 912 ms), bekleyen mesaj 14'ünde de az. Kısa mesajda süre kazancı yok; bir yedek daha göndermek en az model kadar iyi. |
| 21 Aralık 2026 | Alperen | A10 bitti: "Related Work" bölümü yazıldı, 85 B (680 bit) TS 36.306 ve TS 36.213'ten doğrulandı ([KARARLAR.md](KARARLAR.md) 8. ve 13. bölüm). "İlk biziz" denmeyecek: tahmini kontrol edip emin değilse yeniden isteyen işler fiziksel katmanda var; bizim katkımız bunu transport katmanında, digest ve NACK ile birleştirmek. |
| 20 Aralık 2026 | Alperen | A9 bitti: `report/` içinde IEEE iskeleti, protokol, paket formatı, Sionna ve rakipler bölümleri, iki şekil. Overleaf'te derleniyor; metin bundan sonra yalnızca Overleaf'te değiştirilir, bitince son hali `report/` içine alınır. Bölümlerdeki ölçümlerin kaynağı DENEY_7. Literatür notu (A10): SyncSC, FEC'in üstüne BERT ile metin tamamlama koyuyor; CART + FEC'e en yakın çalışma. |
| 20 Aralık 2026 | Alperen | A8 bitti: `load_trace` kanalları `sionna-` önekiyle adlandırıyor, grafik kodu onları bağımsız kayıpla karıştırmıyor. B9 başlayabilir. |
| 20 Aralık 2026 | Alperen | Karar: ana deneyin 2. kısmı 10 kbps hattıyla yapılır, 26 kbps iyi sinyal örneği olur (`KARARLAR.md` 8. bölüm). Kalan işler bölüşüldü: A8-A11 ve B9-B11. |
| 20 Aralık 2026 | Alperen | A6 bitti: Sionna 2 ve OpenNTN ile 29 uydu kayıp listesi (`data/sionna/`), simülatör `load_trace` ile okuyor ([DENEY_7.md](deneyler/DENEY_7.md)). Kayıplar art arda geliyor; 26 kbps GEO sinyal seviyesinde çalışmıyor. |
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
