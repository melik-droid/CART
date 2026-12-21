# Deney 6: Ana deney, 2. kısım (görülmemiş mesajlar, Sionna uydu kayıpları)

21 Aralık 2026, Melik. Tasarım sonuçlar görülmeden sabitlendi: [GOREV_DAGILIMI.md](../GOREV_DAGILIMI.md), "Ana deney, 2. kısım". 1. kısım: [DENEY_5.md](DENEY_5.md). Kayıp listeleri: [DENEY_7.md](DENEY_7.md).

## 1. Kısa sonuç

- **Uzun mesajlarda CART + FEC, aynı yedekli FEC'i 14 listenin 9'unda anlamlı ölçüde geçti,** hiçbirinde anlamlı ölçüde geride kalmadı (`cart-fec` ve `rs-full`, yaklaşık 1 yedek). En büyük kazanç şehirde: −4 dB'de 1.972 ms yerine 1.622 ms (eşli fark −351 ms), 0 dB'de 912 ms yerine 837 ms (−75 ms).
- **Bekleyen mesaj 14 listenin hepsinde azaldı.** Şehirde 0 dB'de %21,4 yerine %9,9.
- **Kısa mesajlarda süre kazancı yok.** Hiçbir listede anlamlı kazanç çıkmadı, üçünde 4-44 ms geride. Bekleyen mesaj burada da biraz azalıyor.
- **Bir yedek paket daha göndermek, modelden geri kalmıyor.** Modelsiz 2 yedek (`rs-2`), 1 yedekli CART + FEC'ten 8 listede anlamlı ölçüde hızlı, diğer 6'sında fark belirsiz.
- **Çok zayıf sinyalde model yetmiyor.** Açık arazide −6 ve −8 dB'de süre farkı belirsiz ve mesajların %15'i ve %43'ü hiç ulaşmıyor.

## 2. Ne yapıldı?

- **Aynı kalanlar (DENEY_5):** mesajlar (450 uzun, 636 kısa), 8 yöntem, 3 seed, model (ModernBERT large, Tesla T4).
- **Kanallar:** `robust` hattın (10 kbps, her çerçeve 4 kez) 12 listesinin tamamı ve iyi sinyal örneği olarak `fast` hattın (26 kbps) 2 listesi. RTT 600 ms.
- **Koşu:** 364.896 satır. Colab oturumu ilk 6 listeden sonra kapandı; kalan 8 liste aynı gün, aynı tür GPU'da (T4) yeni bir oturumda koştu. Yarım kalan liste baştan koşuldu. Liste başına süreler: `deney_6/sonuc_1.txt`.
- **Eşli fark:** aynı mesaj ve seed için iki yöntemin süre farkı. Negatif: CART + FEC hızlı. İki taraftan biri teslim edemediyse çift süreye girmez; teslim oranı ayrıca verilir.
- **%95 aralık:** listedeki 80 kullanıcı yeniden örneklenerek hesaplandı (cluster bootstrap), çünkü aynı kullanıcıya düşen denemeler aynı sinyal kötüleşmesini paylaşıyor.
- **"Bekleyen":** alıcı yeniden istemeden ya da gönderici cevap yoklamadan tamamlanmayan mesaj.

## 3. Uzun mesajlar

![Sinyal seviyesine göre süre ve bekleyen mesaj](deney_6/sinyal_sonuc.png)

Ortalama süre (ms, yalnızca teslim edilenler). Son iki sütun `rs-full` → `cart-fec`:

| Liste | Kayıp | `tcp-full` | `cart` | `rs-full` | `cart-fec` | `rs-2` | `cart-fec-2` | Bekleyen | Ulaşmayan |
|---|---|---|---|---|---|---|---|---|---|
| `robust`, açık arazi, 3 km/sa, −8 dB | %61,8 | 4878 | 4462 | 4761 | 4394 | 4414 | 4537 | %75,4 → %69,0 | %44,81 → %42,74 |
| `robust`, açık arazi, 3 km/sa, −6 dB | %43,1 | 3799 | 3611 | 3347 | 3402 | 3122 | 3188 | %59,0 → %49,6 | %15,63 → %15,19 |
| `robust`, açık arazi, 3 km/sa, −4 dB | %27,5 | 2222 | 2140 | 2026 | 1845 | 1910 | 1739 | %40,4 → %32,5 | %1,48 → %1,85 |
| `robust`, açık arazi, 3 km/sa, −2 dB | %16,1 | 1239 | 1335 | 1189 | 1091 | 1077 | 1000 | %26,2 → %17,8 | %0,00 → %0,07 |
| `robust`, açık arazi, 3 km/sa, 0 dB | %9,2 | 935 | 1062 | 860 | 844 | 812 | 800 | %16,2 → %10,4 | %0,00 → %0,00 |
| `robust`, açık arazi, 3 km/sa, +2 dB | %5,4 | 801 | 958 | 755 | 745 | 729 | 719 | %9,2 → %5,5 | %0,00 → %0,00 |
| `robust`, şehir, 3 km/sa, −4 dB | %32,1 | 2375 | 1879 | 1972 | 1622 | 1613 | 1390 | %55,2 → %36,5 | %0,15 → %0,07 |
| `robust`, şehir, 3 km/sa, −2 dB | %21,3 | 1523 | 1313 | 1211 | 1055 | 1038 | 906 | %36,3 → %19,9 | %0,00 → %0,00 |
| `robust`, şehir, 3 km/sa, 0 dB | %13,7 | 1112 | 1084 | 912 | 837 | 804 | 766 | %21,4 → %9,9 | %0,00 → %0,00 |
| `robust`, şehir, 3 km/sa, +2 dB | %8,2 | 923 | 969 | 766 | 732 | 712 | 706 | %11,3 → %4,4 | %0,00 → %0,00 |
| `robust`, şehir, 3 km/sa, +4 dB | %4,9 | 796 | 917 | 704 | 694 | 679 | 681 | %5,7 → %1,9 | %0,00 → %0,00 |
| `robust`, şehir, 3 km/sa, +6 dB | %2,9 | 737 | 895 | 674 | 673 | 661 | 667 | %2,6 → %0,7 | %0,00 → %0,00 |
| `fast`, açık arazi, 3 km/sa, +10 dB | %8,8 | 641 | 663 | 606 | 596 | 577 | 574 | %13,0 → %10,1 | %0,00 → %0,00 |
| `fast`, açık arazi, 50 km/sa, +10 dB | %6,5 | 634 | 587 | 524 | 494 | 475 | 463 | %9,3 → %4,3 | %0,00 → %0,00 |

Eşli fark (ms, %95 aralık). **Kalın:** aralık sıfırı içermiyor, her iki yönde.

| Liste | `cart-fec` − `rs-full` | `cart-fec-2` − `rs-2` | `cart-fec-equal` − `rs-equal` |
|---|---|---|---|
| `robust`, açık arazi, 3 km/sa, −8 dB | −357 [−1060, +487] | +96 [−495, +795] | −309 [−709, +190] |
| `robust`, açık arazi, 3 km/sa, −6 dB | +40 [−325, +497] | +6 [−257, +340] | −10 [−210, +224] |
| `robust`, açık arazi, 3 km/sa, −4 dB | **−130 [−268, −12]** | **−186 [−358, −38]** | +48 [−68, +180] |
| `robust`, açık arazi, 3 km/sa, −2 dB | **−98 [−185, −7]** | **−76 [−132, −29]** | +27 [−44, +140] |
| `robust`, açık arazi, 3 km/sa, 0 dB | −16 [−36, +5] | −12 [−33, +6] | +8 [−2, +20] |
| `robust`, açık arazi, 3 km/sa, +2 dB | **−10 [−19, −1]** | **−11 [−22, −1]** | +2 [−4, +6] |
| `robust`, şehir, 3 km/sa, −4 dB | **−351 [−436, −269]** | **−225 [−329, −88]** | **−120 [−179, −56]** |
| `robust`, şehir, 3 km/sa, −2 dB | **−156 [−195, −119]** | **−132 [−171, −97]** | **−37 [−58, −18]** |
| `robust`, şehir, 3 km/sa, 0 dB | **−75 [−96, −56]** | **−39 [−57, −19]** | −4 [−12, +4] |
| `robust`, şehir, 3 km/sa, +2 dB | **−35 [−46, −23]** | −5 [−13, +2] | **+6 [+1, +11]** |
| `robust`, şehir, 3 km/sa, +4 dB | **−11 [−18, −4]** | +2 [−2, +6] | **+7 [+6, +9]** |
| `robust`, şehir, 3 km/sa, +6 dB | −1 [−6, +4] | **+6 [+4, +8]** | **+6 [+4, +8]** |
| `fast`, açık arazi, 3 km/sa, +10 dB | −11 [−25, +3] | −2 [−13, +9] | +1 [−8, +10] |
| `fast`, açık arazi, 50 km/sa, +10 dB | **−30 [−42, −17]** | **−13 [−20, −6]** | 0 [−4, +2] |

- **Şehirde kazanç daha tutarlı.** Orada kayıplar daha dağınık (ortalama art arda kayıp 1,2-2,5 çerçeve), açık arazide 2,2-9,5. Bu, DENEY_5'teki burst eğilimiyle uyumlu; nedeni ayrıca ölçülmedi.
- **Yedek arttıkça modele daha az iş kalıyor.** 2 yedekte 7 listede kazanç var, şehirde +6 dB'de 6 ms kayıp. CART kadar çerçeve kullanan FEC'e karşı kazanç yalnızca şehirde −4 ve −2 dB'de; 3 listede 6-7 ms geride.
- **3GPP'nin GEO sinyal aralığında** (−10,5 ile −2,2 dB) 4 liste var: açık arazi −8, −6, −4 dB ve şehir −4 dB. Anlamlı kazanç −4 dB'lik ikisinde (−130 ve −351 ms).
- **İlk CART (`cart`),** `cart-fec`'ten 12 listede anlamlı ölçüde yavaş (68-266 ms). Açık arazide −6 ve −8 dB'de fark belirsiz.
- **Model:** şehirde 0 dB'de 1.350 denemenin 172'sinde çalıştı, kayıp 386 paketin 370'ini kurtardı, çağrı başına ortalama 176 ms. Hiçbir denemede mesaj hash'i uyuşmazlığı çıkmadı.

## 4. Kısa mesajlar (B2 `final`)

| Liste | `cart-fec` − `rs-full` | `cart-fec-2` − `rs-2` | `cart-fec-equal` − `rs-equal` |
|---|---|---|---|
| `robust`, açık arazi, 3 km/sa, −8 dB | +492 [−32, +1054] | +436 [−201, +1105] | **+594 [+76, +1154]** |
| `robust`, açık arazi, 3 km/sa, −6 dB | +127 [−250, +494] | +13 [−289, +323] | +82 [−343, +494] |
| `robust`, açık arazi, 3 km/sa, −4 dB | −24 [−209, +158] | −185 [−486, +65] | −77 [−316, +133] |
| `robust`, açık arazi, 3 km/sa, −2 dB | +89 [−15, +244] | +19 [−38, +71] | +67 [−6, +157] |
| `robust`, açık arazi, 3 km/sa, 0 dB | **+44 [+12, +86]** | +1 [−36, +26] | +26 [−14, +74] |
| `robust`, açık arazi, 3 km/sa, +2 dB | +5 [−2, +13] | **+8 [+1, +15]** | **+9 [+4, +15]** |
| `robust`, şehir, 3 km/sa, −4 dB | −2 [−94, +93] | +18 [−102, +135] | +17 [−84, +131] |
| `robust`, şehir, 3 km/sa, −2 dB | +6 [−36, +60] | +29 [−6, +78] | +30 [−8, +79] |
| `robust`, şehir, 3 km/sa, 0 dB | −8 [−25, +8] | +4 [−7, +16] | **+15 [+2, +28]** |
| `robust`, şehir, 3 km/sa, +2 dB | +3 [−3, +10] | +2 [−1, +5] | **+8 [+4, +14]** |
| `robust`, şehir, 3 km/sa, +4 dB | **+4 [+1, +8]** | **+5 [+3, +6]** | **+7 [+5, +10]** |
| `robust`, şehir, 3 km/sa, +6 dB | **+6 [+3, +9]** | **+5 [+4, +6]** | **+7 [+5, +10]** |
| `fast`, açık arazi, 3 km/sa, +10 dB | +10 [−6, +27] | +8 [−2, +20] | **+14 [+3, +27]** |
| `fast`, açık arazi, 50 km/sa, +10 dB | +1 [−2, +4] | 0 [−2, +1] | **+4 [+2, +7]** |

Bekleyen mesaj 14 listenin hepsinde azaldı (`cart-fec` ve `rs-full`, 0,2-4,4 puan), ama bu süreye yansımadı.

## 5. Kısa mesajda kazanç neden süreye yansımıyor?

Bu bölüm sonuçlar görüldükten sonra yapılan bir ayrıştırmadır (`deney_6/3_fark_nereden.py`, `sonuc_3.txt`).

- **Model çalıştığında kazandırıyor.** Modelin çalıştığı çiftlerde CART + FEC her listede ortalama 300 ms'den fazla önde. Kısa mesajda bu çiftler az: listeye göre 5-117 tane, denemelerin en fazla yaklaşık %6'sı.
- **Kayıp, göndericinin cevap alamadığı çiftlerden geliyor.** Örnek: açık arazi, −2 dB, kısa mesaj. Ortalama fark +89 ms; bunun +103 ms'si bu gruptan, −19 ms'si modelin çalıştığı gruptan, +5 ms'si kalanlardan.
- **Olası neden:** CART + FEC'te gönderici, alıcıdaki modele zaman tanımak için cevabı 200 ms daha uzun bekliyor (`Timing.recover_ms`) ve bu süre her denemede ikiye katlanıyor. Rakiplerde bu pay yok. Bütün mesaj ya da cevap kaybolursa bu bekleme boşa gidiyor. Kod bunu açıklıyor, ama 200 ms'yi değiştirip ölçmedik: bu deneyin sonuçlarına bakılarak ayar değiştirilmez.

## 6. Sınırlar

- **Teslim edilmeyenler:** açık arazide −6 ve −8 dB'de süre yalnızca ulaşan mesajları anlatır; aralıklar da çok geniş.
- **Çoklu karşılaştırma:** iki mesaj grubunda toplam 84 fark var; bunların yaklaşık 4'ü şans eseri sıfırı dışarıda bırakabilir. Sınıra yakın sonuçlar zayıf sayılmalı (ör. açık arazi +2 dB: −10 [−19, −1]; −2 dB: −98 [−185, −7]).
- **Listeler bağımsız değil:** bir denemenin listedeki başlangıç yeri bütün listelerde aynı. "14'ün 9'u" 14 ayrı deney gibi okunmamalı.
- **80 kullanıcı:** gruplama yalnızca veri yönündeki başlangıç yerine göre yapıldı; cevap yönü listenin başka yerini kullanıyor.
- **Modelin süresi T4'te ölçüldü.** Yavaş bir makinede kazanç küçülür.
- Kanal simülasyonunun sınırları: DENEY_7, 7. bölüm.

## 7. Dosyalar

- `deney_6/1_ana_deney.py`: Colab'da koşulan betik. Çıktısı `satirlar.csv.gz`, süreler `sonuc_1.txt`.
- `deney_6/2_ozet.py`: bütün tablolar, `sonuc_2.txt`. `deney_6/3_fark_nereden.py`: 5. bölüm, `sonuc_3.txt`.
- Grafik: `python -m cart.analysis.sionna docs/deneyler/deney_6/satirlar.csv.gz docs/deneyler/deney_6/sinyal_sonuc.png --source agent,free,support`. Rapor için `--lang en` ve `.pdf`.
