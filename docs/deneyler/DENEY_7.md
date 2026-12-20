# Deney 7: Sionna ile Uydu Kayıp Listeleri

Tarih: 20 Aralık 2026. Yapan: Alperen (A6).

**Amaç:** Kayıp oranlarını elle seçmek yerine bir uydu kanalı simülasyonundan almak ve simülatöre vermek.

## 1. Kısa sonuç

- 29 kayıp listesi üretildi, her biri 40.000 çerçeve. Simülatör her listede Sionna'nın saydığı kadar çerçeve kaybediyor.
- **Kayıplar art arda geliyor.** Yürüyen bir kullanıcıda açık arazide, %5 ile %28 kayıpta ortalama 2-7 çerçeve üst üste kayboluyor. Bağımsız kayıp varsayımı bu kanala uymuyor.
- **Varsaydığımız 26 kbps, 3GPP'nin GEO sinyal seviyelerinde çalışmıyor.** Aynı çerçeveyi 4 kez gönderen 10 kbps'lik hat bu aralığın üst kısmında çalışıyor, orada kayıp %16 ile %43 arası.
- **CART + FEC, aynı yedekli FEC'i 5 listenin 1'inde belirgin geçti** (şehir, %14 kayıp: 850 ve 914 ms). Diğer dördünde ortalama süre farkı belirsiz. Yeniden istemek zorunda kalan mesaj beşinde de daha az.

## 2. Nasıl üretildi?

Her çerçeve gerçekten gönderilip çözülüyor: 680 rastgele bit (85 B), NB-IoT downlink'in kodlaması ve modülasyonuyla (CRC24A, 1/3 oranlı konvolüsyon kodu, QPSK, 12 subcarrier) Sionna 2.2.1'den geçiyor. Kanal, OpenNTN 2.2.0'ın 3GPP TR 38.811 modeli: uydu 35.786 km'de, 40° yükseklik açısı, 2 GHz. Çözülen çerçevenin CRC'si tutmazsa çerçeve kayıptır.

| Hat | Veri hızı | Çerçeve nasıl gönderiliyor? | Çerçeve aralığı |
|---|---|---|---|
| `fast` | 26 kbps | 4 ms, tek sefer | 26,15 ms |
| `robust` | 10 kbps | 10 ms'lik blok 4 kez, toplam 40 ms | 68 ms |

Üç ortam var: açık arazide yürüyen (3 km/sa), açık arazide araçta (50 km/sa), şehirde uyduyu doğrudan görmeyen yürüyen. Her listede 80 ayrı kullanıcı, kullanıcı başına art arda 500 çerçeve var.

**Sinyal seviyesi (SNR):** bir gönderimde sinyalin gürültüye oranı, dB. Her 10 dB on kat demektir.

## 3. Sinyal seviyesine göre kayıp

![Sinyal seviyesine göre kayıp](deney_7/kayip_sinyal.png)

Gri alan, 3GPP'nin NB-IoT uydu raporundaki GEO downlink değerleri: -10,5 ile -2,2 dB (TR 36.763 V17.0.0, 6.2.2.1; merkez hüzmenin kenarı, 3 dB gölgelenme payı dahil).

- Sönümleme olmadan kayıp 2-3 dB içinde %100'den %1'e iniyor. Sönümlemede ise 10 dB'lik bir aralığa yayılıyor.
- `fast` hat sönümleme olmadan bile 1 dB'de çerçevelerin %99,8'ini kaybediyor; GEO değerleri bunun altında.
- `robust` hat açık arazide -2 dB'de %16, -4 dB'de %28, -6 dB'de %43 kaybediyor. Daha çok tekrar kaybı azaltır ama hattı daha da yavaşlatır. Yani kayıp oranı yalnızca kanalın değil, tekrar sayısı seçiminin de sonucu.

## 4. Kayıplar nasıl dağılıyor?

| Liste | Kayıp | Ortalama art arda kayıp | Bağımsız olsaydı | Kullanıcıların kaybı, en iyi %10 / ortanca / en kötü %10 |
|---|---|---|---|---|
| `fast_rural_3kmh_+10dB` | %8,8 | 4,65 | 1,10 | %0 / %6 / %20 |
| `fast_rural_50kmh_+10dB` | %6,5 | 1,24 | 1,07 | %0 / %5 / %16 |
| `robust_rural_3kmh_-4dB` | %27,5 | 4,68 | 1,38 | %1 / %28 / %54 |
| `robust_rural_3kmh_-2dB` | %16,1 | 3,44 | 1,19 | %0 / %17 / %31 |
| `robust_urban-nlos_3kmh_+0dB` | %13,7 | 1,67 | 1,16 | %10 / %14 / %17 |

Yavaş hareket edende sinyal birkaç çerçeve boyunca kötü kalıyor. Araçta çabuk değiştiği için kayıplar tek tek geliyor. Hepsi: `deney_7/sonuc_2.txt`.

## 5. Yöntemlere ilk bakış

İkinci deneyin 450 uzun mesajı, gerçek model (M1 Pro). Ortalama süre (ms), parantezde yeniden isteyip bekleyen mesaj oranı:

| Liste | İlk CART | TCP tarzı | FEC, ~1 yedek | CART + FEC, ~1 yedek | FEC, 2 yedek | CART + FEC, 2 yedek |
|---|---|---|---|---|---|---|
| `robust`, açık arazi, %27,5 | 1.892 (%32) | 2.363 (%45) | 2.112 (%37) | 1.804 (%31) | 1.798 (%32) | 1.643 (%25) |
| `robust`, açık arazi, %16,1 | 1.191 (%14) | 1.143 (%28) | 1.024 (%23) | 1.034 (%17) | 939 (%18) | 925 (%12) |
| `robust`, şehir, %13,7 | 1.107 (%14) | 1.087 (%43) | 914 (%21) | **850** (%11) | 825 (%12) | **749** (%3) |
| `fast`, yürüyen, %8,8 | 668 (%9) | 619 (%14) | 599 (%12) | 617 (%8) | 566 (%8) | 554 (%7) |
| `fast`, araç, %6,5 | 606 (%7) | 604 (%20) | 482 (%6) | 483 (%4) | 456 (%3) | 456 (%1) |

Kalın: aynı yedekli FEC'ten farkı belirgin.

| Liste | CART + FEC eksi FEC, ~1 yedek | 2 yedek |
|---|---|---|
| `robust`, açık arazi, %27,5 | -190 [-494, +43] | -80 [-244, +93] |
| `robust`, açık arazi, %16,1 | -17 [-91, +60] | -24 [-87, +40] |
| `robust`, şehir, %13,7 | **-64 [-98, -31]** | **-76 [-113, -45]** |
| `fast`, yürüyen, %8,8 | +17 [-10, +56] | -12 [-34, +8] |
| `fast`, araç, %6,5 | +1 [-9, +13] | -1 [-7, +5] |

- **Neden Deney 4'teki kadar iyi değil?** Olası açıklama: kayıplar üst üste gelince mesaj ya hiç kayıp görmüyor ya da paketlerinin çoğunu kaybediyor. İlkinde modele iş düşmüyor, ikincisinde tahmin edilecek pay çok büyük. Model, bir iki fazla kayıpta işe yarıyor. Bu açıklama ayrıca ölçülmedi.
- CART + FEC dört listede ilk CART'tan belirgin hızlı (51-257 ms); %27,5 kayıpta fark belirsiz.
- %27,5 kayıpta bazı mesajlar hiç ulaşmadı (6-12 tane, CART + FEC'te 12, FEC'te 8). Ortalamaya girmiyorlar; bu satıra dikkatli bakılmalı.

## 6. Doğrulama

- Viterbi çözücü: bilinen 1/2 oranlı K=7 kodda bit hata oranı, 3 dB'de 3,5 × 10⁻⁴; birleşim sınırıyla uyumlu.
- `robust` hat çerçeveye 10 kat enerji harcıyor, yani beklenen fark 10 dB. Ölçülen: %10 kayıp noktaları arasında yaklaşık 10,4 dB.
- `tests/test_satellite.py`: her liste baştan sona dolu çerçevelerle simülatörden geçirildi, kayıp sayısı birebir aynı.

## 7. Sınırlar

- Alıcı kanalı kusursuz biliyor, kontrol kanalı hiç hata yapmıyor, girişim yok. Gerçek kayıp daha yüksek olur.
- Gölgelenme ayrıca eklenmedi; sinyal seviyesi onun yerine değiştirildi.
- Cevap yönü (ACK, NACK) aynı listenin başka bir yerini kullanıyor; uplink ayrıca simüle edilmedi.
- 680 bit için 4 ve 10 subframe, srsRAN kodunun TS 36.213 v13.2.0'dan aktardığı downlink tablosundan; standardın kendi metnine bakılmadı. Hat hızlarının kontrol mesajları ve boşluklar dahil bu çerçeve aralıklarına denk geldiği varsayım.
- OpenNTN düz dünya geometrisi kullanıyor (uzaklık 55.673 km çıkıyor). Yol kaybı kapalı olduğu için sonuca etkisi yok.
- 5. bölüm ilk bakıştır: tek kanal çekilişi, yöntem ayarları aynı mesajlarla seçildi. Final raporuna ana deneylerin sayıları girer.

## 8. Dosyalar ve tekrar üretme

Üretici `src/cart/sim/sionna_traces.py`, okuyucu `src/cart/sim/satellite.py`, listeler `data/sionna/`. Colab gerekmedi; M1 Pro'da yaklaşık 15 dakika sürdü.

```bash
python3.12 -m venv sionna-env && sionna-env/bin/pip install "sionna-no-rt>=2.0.1,<3" matplotlib
sionna-env/bin/pip install --no-deps openntn
PYTHONPATH=src sionna-env/bin/python -m cart.sim.sionna_traces data/sionna > docs/deneyler/deney_7/sonuc_1.csv
```

`deney_7/sonuc_1.csv` (sinyal seviyesi ve kayıp), `deney_7/2_listeler.py` (grafik ve 4. bölüm, çıktısı `sonuc_2.txt`), `deney_7/3_yontemler.py` (5. bölüm, çıktısı `sonuc_3.txt`).
