# Deney 5: Ana deney, 1. kısım (görülmemiş mesajlar, varsayımsal kanallar)

20 Aralık 2026, Melik. Tasarım: [GOREV_DAGILIMI.md](../GOREV_DAGILIMI.md), "Ana deney, 1. kısım". Sionna kayıplarıyla 2. kısım ayrı bir deney olacak (DENEY_6).

## 1. Kısa sonuç

- **Uzun mesajlarda CART + FEC, aynı sayıda yedek gönderen FEC'ten anlamlı ölçüde hızlı.** %10 kayıpta `cart-fec` ortalama 498 ms, `rs-full` 547 ms. Aynı mesajlar üzerinden eşli fark −49 ± 12 ms. %20 kayıpta fark −158 ± 29 ms. Yeniden istemeden biten mesaj oranı %10 kayıpta %95,1 ve %87,5.
- **Yedek ne kadar çoksa model o kadar az kazandırıyor.** 2 yedekte (`cart-fec-2` ve `rs-2`) fark %10 kayıpta −11 ± 6 ms, %20'de −97 ± 19 ms. CART kadar çerçeve kullanan FEC'te (`rs-equal`) kazanç yalnızca %20'de: −16 ± 9 ms; düşük kayıpta ve RTT 300'de ise hash bedeli kadar (+3-4 ms) geride.
- **Kısa mesajlarda kazanç küçük.** Bu, B2'nin konuşmalarıdır. %20 kayıpta −23 ± 14 ms, %10 kayıp ve RTT 900'de −8 ± 7 ms; düşük kayıpta mesaj hash'inin bedeli +2 ms; burst 3'te `cart-fec-equal`, `rs-equal`'dan 17 ± 9 ms yavaş. Bu, DENEY_4'ün 5. bölümüyle uyumlu.
- **Art arda kayıpta kazanç azalıyor.** Uzun mesajlarda burst 3'te −22 ± 12 ms. Burst 6'da fark yok.
- Bu deneyin ayarları önceden sabitlendi; sonuca bakılarak hiçbir ayar değiştirilmedi. Mesajların hiçbiri ayar aşamasında görülmedi.

## 2. Ne yapıldı?

**Mesajlar:**

| Grup | Kaynak | Mesaj | Uzunluk |
|---|---|---|---|
| Kısa | B2 `final`: CAMEL konuşmaları (40) ve uydu IoT konuşmaları (13), 12'şer mesaj | 636 | ortanca 37-55 kelime |
| Uzun | `data/b2/uzun_final.jsonl`: CAMEL, OASST ve Bitext'ten 150'şer mesaj; deney 2'nin kuralları, yeni ve hiç kullanılmamış | 450 | ortanca 122-153 kelime |

**Model ve hat:**
- Model: ModernBERT large ve Alperen'in `ParityRecoverer`'ı. CART'ta `recover`, CART + FEC'te `solve` kullanılıyor.
- Hat: simüle edilmiş uydu hattı, 85 B çerçeve, 26 kbps.

**Yöntemler:**
- `cart`: digest'li ilk sürüm.
- Üç CART + FEC yöntemi ve aynı yedek sayılı rakipleri:
  - `cart-fec` ile `rs-full`: yaklaşık 1 yedek.
  - `cart-fec-2` ile `rs-2`: 2 yedek.
  - `cart-fec-equal` ile `rs-equal`: CART kadar çerçeve.
- `tcp-full`: dolu çerçeveli, yalnızca yeniden isteme.

**Kanallar ve tekrar:**
- RTT 600 ms'de kayıpsız, %2, %5, %10 ve %20 bağımsız kayıp, ayrıca %10 kayıpta ortalama burst 3 ve 6. %10 bağımsız kayıp ayrıca RTT 300 ve 900 ms'de de koşuldu.
- Her ayar 3 seed ile koşuldu (0, 1, 2).

**Koşu ve hesap:**
- Colab T4'te 234.576 satır üretildi, 932 saniye sürdü.
- **Eşli fark:** aynı mesaj ve aynı seed için iki yöntemin süre farkı alındı ve ortalaması hesaplandı. %95 aralık 1,96 × standart sapma / √n. Hiçbir ayarda teslim edilmeyen mesaj olmadı, yani hiçbir çift düşmedi.

## 3. Uzun mesajlar

Ortalama tamamlanma süresi (ms) ve yeniden istemeden biten mesaj oranı. Bunlar simülasyon sonuçlarıdır: kanal varsayım, yalnızca modelin süresi T4'te ölçüldü. RTT 600 ms:

| Kanal | `cart` | `cart-fec` | `rs-full` | `cart-fec-2` | `rs-2` | `cart-fec-equal` | `rs-equal` | `tcp-full` |
|---|---|---|---|---|---|---|---|---|
| kayıpsız | 518 | 436 | 433 | 436 | 433 | 436 | 433 | 433 |
| %2 | 531 | 441 | 440 | 439 | 436 | 439 | 436 | 499 |
| %5 | 562 | 458 | 469 | 444 | 443 | 444 | 441 | 608 |
| %10 | 632 | **498** (%95,1) | 547 (%87,5) | **462** (%99,1) | 473 (%96,7) | 457 (%99,5) | 455 (%99,3) | 779 (%58,1) |
| %20 | 869 | **691** (%82,1) | 850 (%64,4) | **535** (%95,8) | 631 (%83,3) | **492** (%98,3) | 509 (%95,3) | 1227 (%32,7) |
| %10, burst 3 | 631 | **569** | 591 | **533** | 549 | 503 | 505 | 657 |
| %10, burst 6 | 654 | 597 | 592 | 571 | 572 | 547 | 542 | 623 |

Eşli fark (CART + FEC eksi aynı yedek sayılı rakip, ms, %95 aralık; 1.350 çift). **Kalın:** aralık sıfırı içermiyor (her iki yönde).

| Kanal | `cart-fec` − `rs-full` | `cart-fec-2` − `rs-2` | `cart-fec-equal` − `rs-equal` |
|---|---|---|---|
| kayıpsız | **+2,9 ± 0,4** | **+2,9 ± 0,4** | **+2,9 ± 0,4** |
| %2 | +0,2 ± 2,1 | **+2,9 ± 0,4** | **+2,9 ± 0,4** |
| %5 | **−11,9 ± 6,6** | **+1,6 ± 1,5** | **+2,8 ± 1,5** |
| %10 | **−49,1 ± 11,9** | **−11,3 ± 6,2** | +2,0 ± 4,0 |
| %20 | **−158,4 ± 28,6** | **−96,6 ± 19,0** | **−16,3 ± 9,1** |
| %10, burst 3 | **−21,8 ± 12,2** | **−15,9 ± 10,0** | −2,3 ± 8,8 |
| %10, burst 6 | +5,0 ± 16,6 | −0,3 ± 11,3 | +4,6 ± 10,6 |
| %10, RTT 300 | **−18,0 ± 6,3** | −3,8 ± 3,3 | **+3,8 ± 3,0** |
| %10, RTT 900 | **−75,5 ± 18,2** | **−21,1 ± 11,0** | +1,8 ± 5,3 |

- **Kazanç RTT ile büyüyor.** `cart-fec`'in kazancı RTT 300 ms'de −18 ms, 600 ms'de −49 ms, 900 ms'de −76 ms. Bu, kurulumdan neredeyse doğrudan çıkar: model süresi sabit (cache'ten), yeniden istemenin bedeli RTT ile orantılı. Bağımsız bir bulgu değil, kurulumun tutarlı çalıştığının işareti.
- **Model nadiren çağrılıyor ve çağrıldığında başarılı.** %10 kayıpta `cart-fec`'in 1.350 koşusunun 111'inde model çağrıldı (yedeğin yetmediği durumlar). Bu koşularda denenen 234 bloğun 231'i tamamlandı. Çağrı başına ortalama süre 131 ms (T4).
- **Kayıpsız ve %2'de +3 ms.** Bu, mesaj hash'inin taşıdığı fazladan baytın çerçeve süresi.

## 4. Kısa mesajlar (B2 `final`)

Eşli fark, ms (1.908 çift; kalın: aralık sıfırı içermiyor):

| Kanal | `cart-fec` − `rs-full` | `cart-fec-2` − `rs-2` | `cart-fec-equal` − `rs-equal` |
|---|---|---|---|
| kayıpsız | **+2,0 ± 0,3** | **+2,0 ± 0,3** | **+2,0 ± 0,3** |
| %2 | **+2,1 ± 0,3** | **+2,1 ± 0,3** | **+2,1 ± 0,3** |
| %5 | +1,2 ± 1,5 | **+2,1 ± 0,3** | **+2,2 ± 1,0** |
| %10 | −1,5 ± 5,1 | −0,8 ± 4,4 | **+4,4 ± 3,8** |
| %20 | **−22,5 ± 14,4** | **−16,3 ± 8,8** | +2,6 ± 9,5 |
| %10, burst 3 | +1,4 ± 14,9 | −0,7 ± 8,6 | **+16,9 ± 9,3** |
| %10, burst 6 | +5,7 ± 12,4 | +1,0 ± 11,4 | +9,4 ± 11,4 |
| %10, RTT 300 | −0,1 ± 2,7 | +0,9 ± 2,6 | +1,3 ± 2,1 |
| %10, RTT 900 | **−7,9 ± 6,7** | −0,3 ± 4,9 | +0,9 ± 5,0 |

- Kısa mesajda veri paketi az (2-3), bu yüzden yedeğin yetmediği durum çok seyrek. %10 kayıpta model 1.908 koşunun yalnızca 26'sında çağrıldı.
- **Geçmişin etkisi (ölçüm, `cart-fec`, bütün kanallar):** CAMEL konuşmalarında 1 mesajlık geçmişle model çağrılarında blokların %67'si kurtarıldı (24 blok, yalnızca 5 farklı mesajdan), 3 ve daha fazla mesajlık geçmişle %100. Geçmiş uzunluğu konuşmadaki sırayla karışıyor (1 mesajlık geçmiş her zaman konuşmanın 2. mesajı). Yalnızca eğilim olarak okunmalı. IoT'de belirgin bir eğilim yok (%79-100).

## 5. Nerede işe yarıyor, nerede yaramıyor?

- **İşe yarıyor:** uzun mesaj, %5 ve üstü kayıp, yedek sayısı kısıtlı (1-2), RTT uzun. Proje, uydu IoT senaryosu için tam olarak bunu öngörüyordu.
- **Yaramıyor:**
  - **Kısa mesaj.** Kazanç yalnızca %20 kayıpta (−23 ms) ve RTT 900'de (−8 ms); burst 3'te `cart-fec-equal` 17 ms geride.
  - **Düşük kayıp.** Fark yok, üstüne +2-3 ms hash bedeli var.
  - **Bol yedek (`rs-equal`).** Yalnızca %20 kayıpta 16 ms kazanç var.
  - **Uzun burst (6).** Fark yok.
- **İlk CART (`cart`) her kanalda CART + FEC'ten yavaş.** %10 kayıpta uzun mesajlarda 632 ms, `cart-fec`'te 498 ms. Bu, ana yöntem kararını destekliyor (`KARARLAR.md` 11. bölüm).

## 6. Sınırlar

- **Kanallar varsayım.** Kayıp oranları ve burst modeli (Gilbert-Elliott) varsayımdır. Gerçekçi kayıplarla sonuç DENEY_6'da (Sionna) gelecek.
- **Tek model, tek makine.** Model süresi T4'te ölçülüp cache'lendi. Demo Mac'inde model yaklaşık 7 kat yavaş (B8). Bu, kazancı RTT'ye göre küçültür ama ortadan kaldırmaz.
- **Çerçeve boyutu tek.** Yalnızca 85 B çerçeve ve 26 kbps denendi. 125 B ve 317 B çerçevelerde (`KARARLAR.md` 8. bölüm) mesaj daha az pakete bölünür ve kazanç küçülebilir.
- **Uzun mesajlarda geçmiş sabit.** Uzun mesajların geçmiş uzunluğu kaynağa göre sabit: CAMEL'de 10, OASST'de neredeyse hep 3 (150'nin 147'si), Bitext'te 1. Bu yüzden `uzun/7_recovery_vs_history.png` geçmişin etkisini göstermez. Geçmişin etkisi için 4. bölüme bakılmalı.
- **Seed sayısı.** 3 seed kullanıldı. Aralıklar mesaj ve seed çiftleri üzerinden hesaplandı; aynı mesajın 3 koşusu bağımsız sayıldı. İncelemede önce seed'ler mesaj başına ortalanıp aralık yeniden hesaplandı: %10'da ±11,9 yerine ±12,3, %20'de ±28,6 yerine ±27,7, RTT 900'de ±18,2 yerine ±19,3; hiçbir sonuç yön değiştirmedi (yalnızca uzun mesajlarda %5 `cart-fec-2` +1,6 sıfıra değdi).
- **Çoklu karşılaştırma.** Her grupta 27 aralık var; %95'te bunların 1-2'si şans eseri sıfırı dışarıda bırakabilir. Aralığın yarısına yakın kalan sonuçlar (ör. +1,6 ± 1,5, +3,8 ± 3,0, −7,9 ± 6,7, +16,9 ± 9,3) zayıf sayılmalı. Ana sonuçlar (uzun mesajda %10 ve %20 kayıp, RTT eğilimi) bundan etkilenmez.

## 7. Dosyalar

- **Kod:**
  - `deney_5/1_ana_deney.py`: Colab'da koşulan betik. Çıktısı `satirlar.csv.gz`, her (mesaj, yöntem, kanal, seed) bir satır. Süre `sonuc_1.txt`'de.
  - `deney_5/2_ozet.py`: tablolar. Çıktısı `sonuc_2.txt`.
- **Grafikler:** `deney_5/kisa/` ve `deney_5/uzun/`, B7'nin 9 grafiği. Komut: `python -m cart.analysis.figures satirlar.csv cikti/ --source agent,free,support` (kısa grup için `--source camel,iot`).
- **Uzun mesajlar:** `data/b2/uzun_final.jsonl`, seçim kodu `cart.recovery.long_messages`.
