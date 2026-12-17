# CART: Tasarım Kararları

CSE 476/575, Fall 2026. Ekip: Yusuf Alperen Çelik, Melik Ahmet Caymazoğlu.

Son güncelleme: 17 Aralık 2026. Görev dağılımı ayrı dosyada: [GOREV_DAGILIMI.md](GOREV_DAGILIMI.md).

**Sayılar hakkında:** Bu belgedeki oranlar ve süreler ölçüm değil, varsayımlarla yapılmış hesaplardır. Ön deneyden sonra gerçek değerlerle güncellenmeli, o zamana kadar rapora girmemeli.

## 1. Özet

| # | Konu | Karar | Opsiyonel ek | Durum |
|---|---|---|---|---|
| 1 | Kurtarma akışı | Sıralı: önce LM, olmazsa NACK | Uyarlamalı akış | Kesin |
| 2 | Digest | Paket başına bir kısa hash | Kelime veya grup başına hash | Kesin |
| 3 | Çalışma ortamı | Ortak çekirdek; önce simülasyon, sonra UDP | | Kesin |
| 4 | LM tipi | Ana aday masked LM | | Ön deneyle kesinleşecek |
| 5 | Baseline | TCP tarzı, FEC, tek büyük paket | CART + FEC | Kesin |
| 6 | Link senaryosu | Ana: uydu IoT. Karşı örnek: genel kablosuz | | Kesin |

### Kullanılan terimler
- **`p`**: kaybolan bir paketin LM ile tamamen kurtarılma ihtimali.
- **`T_LM`**: LM'in kurtarma denemesinin süresi.
- **`k`**: bir mesajda aynı anda kaybolan paket sayısı.

## 2. Çıkış noktası: proposal ne diyor?

- Paket kaybolunca alıcıdaki yerel LM, gelen kelimelerden ve konuşma geçmişinden eksik metni tahmin eder.
- Tahmin, göndericinin yolladığı kısa digest ile eşleşirse kabul edilir; eşleşmezse paket yeniden istenir.
- ID, tarih ve tutar gibi alanlar hiçbir zaman tahmin edilmez.
- Sistem, simüle edilmiş kayıplı kablosuz kanalda TCP tarzı retransmission ile karşılaştırılır. İki agent'lı küçük bir demo hedeflenir.
- CART'ın hangi koşulda faydalı olduğu, hangisinde olmadığı gösterilir.

## 3. Karar 1: kurtarma akışı

**Karar:** Sıralı akış. Alıcı boşluğu görünce önce LM'i dener. Alan exact ise, confidence düşükse veya digest tutmazsa NACK gönderir.

| Seçenek | Artı | Eksi |
|---|---|---|
| **A. Sıralı (seçilen)** | Proposal ile birebir aynı, en basit, retransmission sayısını azaltır | LM başarısız olursa `T_LM` boşa gider; kısa RTT'de baseline'dan yavaş kalabilir |
| B. Paralel | Gecikme pratikte baseline'dan kötü olmaz | Retransmission azalmaz, proposal'ın ana fikriyle çelişir |
| C. Uyarlamalı | Kısa RTT'de zarar etmez, uzun RTT'de kazanır | Başarı ihtimalinin kalibrasyonu zor, ek deney ister |

Örnek: tek kayıp, `p = 0.3`, `T_LM = 40 ms`.

| | RTT 50 ms | RTT 600 ms | Retransmission azalması |
|---|---|---|---|
| Baseline | 50 ms | 600 ms | yok |
| A | 75 ms | 460 ms | %30 |
| B | 47 ms | 432 ms | yok |
| C | 50 ms | 460 ms | uzun RTT'de %30 |

**Neden A?** En uygulanabilir olan o ve proposal'ı doğrudan karşılıyor. C, A'nın üstüne eklenebilir.

**Sonuçları:**
- "LM mi, NACK mi?" kararı tek fonksiyonda tutulur. C ileride bu fonksiyonu değiştirerek eklenir.
- Tek kayıpta kazanç koşulu kabaca `T_LM < p × RTT`.
- Mesaj son eksik parçayla tamamlandığı için birden fazla kayıpta hepsi kurtarılmalıdır. Kayıplar bağımsızsa koşul kabaca `T_LM < p^k × RTT` olur. `p = 0.3` ve `k = 3` için ihtimal %2.7'dir.

## 4. Karar 2: digest

**Karar:** Varsayılan olarak paket başına bir kısa digest. Bir digest'in kaç kelimeyi kapsadığı kodda parametre olur.

Örnek: pakette 8 kelime (yaklaşık 48 B), doğru kelime %85 ihtimalle LM'in ilk 5 adayında.

| Seçenek | Hash boyutu | Metne ek yük | Paketin tamamı kurtulur |
|---|---|---|---|
| **Paket başına (seçilen)** | 4 B | ~%8 | ~%27 |
| Kelime başına | 8 × 2 B | ~%33 | ~%27 |
| Grup başına (4 kelime) | 2 × 3 B | ~%13 | ~%27 |

**Neden paket başına?** En az ek yük onda ve proposal'daki tarife en yakın olan o. Kelime başına hash'in %33'lük ek yüküyle 3 pakete 1 parity konabilir; bu da FEC'e karşı zayıf kalır.

**Nasıl çalışır?** Digest yalnızca doğrulama için kullanılmaz. LM her boşluk için birkaç aday verir, kombinasyonlar olasılık sırasıyla denenir, digest'i tutturan kabul edilir. 8 kelime ve 5 adayda en fazla 5⁸ ≈ 390 bin kombinasyon vardır; deneme sayısına üst sınır konur.

**Sonuçları:**
- Doğru kelimelerden biri bile aday listesinde yoksa paketin tamamı NACK'e gider.
- 390 bin deneme ve 4 B hash ile yanlış kabul ihtimali en kötü durumda yaklaşık %0.01'dir. Sıfır olmadığı için mesajın tamamına ayrıca uzun bir hash eklenmesi önerildi.
- Digest her pakette gider, tasarruf ise yalnızca kayıp olduğunda oluşur. %10 kayıp ve %30 kurtarmada tasarruf trafiğin yaklaşık %3'ü, digest yükü (40 B header'lı 88 B pakette) yaklaşık %4.5'tir. Bu yüzden "daha az retransmission" denebilir; "daha az bant genişliği" ancak ölçüm gösterirse söylenebilir.

## 5. Karar 3: simülasyon ve UDP

**Karar:** Protokol mantığı ağdan habersiz tek bir çekirdek olarak yazılır. Önce simülatör, sonra gerçek UDP sürücüsü yapılır. Deney sonuçları simülasyondan, demo UDP'den gelir.

| Seçenek | Artı | Eksi |
|---|---|---|
| Sadece simülasyon | Hızlı, tekrarlanabilir, `T_LM` parametre olabilir | Demo zayıf kalır |
| Sadece UDP | Gerçek prototip | Deneyler gerçek zamanlı akar, ölçüme gürültü karışır |
| **Ortak çekirdek (seçilen)** | İkisinin artılarını birleştirir, çekirdek ağsız test edilir | Çekirdekte `sleep`, socket ve sistem saati kullanmama disiplini ister |

ns-3 elendi: C++ ve LM entegrasyonu bu kapsam için ağır.

**Sonuçları:**
- Takvim sıkışırsa UDP kesilebilir, deney sonuçları yine tam kalır.
- TCP tarzı baseline işletim sisteminin TCP'si değildir, aynı çekirdek üzerine yazılır. Böylece fark yalnızca kurtarma yönteminden gelir. Raporda açıkça belirtilmeli.

## 6. Karar 4: LM tipi

**Karar:** Ana aday masked LM (RoBERTa, ModernBERT). Kesin seçim ön deneyden sonra yapılacak. Ön deney kabul edildi ama ertelendi; henüz hiçbir şey indirilmedi veya ölçülmedi.

| Seçenek | Artı | Eksi |
|---|---|---|
| **Masked LM (ana aday)** | Boşluğun iki yanını görür; adayları ve confidence'ı tek geçişte verir | Çok token'lı kelimeler sorun; klasik modellerde bağlam 512 token |
| Küçük generative LM (Qwen 0.5B sınıfı) | "Alıcı zaten bir LM" fikrine en yakın, uzun geçmiş alır | Token token üretir, çok aday çıkarmak pahalı |
| T5 tipi | Dağınık ve değişken uzunluktaki boşluklar için eğitilmiş | Çıktıyı token token üretir, aday için beam search ister |

**Neden masked LM?** Aday listesi ve digest aramasıyla en doğal uyan o. En hızlısı olması da bekleniyor, ama bu ölçülmedi.

**Ön deney:**
- Her tipten bir model, aynı İngilizce agent mesajları, rastgele silinmiş kelimeler.
- Ölçülecekler: ilk 1 ve ilk 5 isabeti, paketin tamamını kurtarma oranı (`p`), süre (`T_LM`).
- Kod geçicidir, projeye girmez. Sonuç yön gösterir, rapora girmez.

**Açık nokta:** Kelime yerine token interleave etmek çok token'lı kelime sorununu çözer, ama iki ucun aynı tokenizer'ı kullanmasını gerektirir. Henüz karar verilmedi.

## 7. Karar 5: baseline'lar

**Karar:** CART üç yöntemle karşılaştırılır:
1. **TCP tarzı:** CART ile aynı küçük paketler, yalnızca retransmission.
2. **FEC:** XOR parity, CART'ın digest'iyle aynı byte bütçesi.
3. **Tek büyük paket:** mesaj bölünmeden gönderilir.

CART + FEC opsiyoneldir: LM bazı paketleri, parity kalan birini kurtarır.

**Neden yalnızca TCP tarzı değil?** "Neden FEC kullanmadınız?" ve "Mesajı neden böldünüz?" soruları cevapsız kalırdı.

RTT beklemeden tamamlanan mesaj oranı: 1.2 KB mesaj, 40 B header'lı 25 küçük paket, 1 parity paketi, bağımsız kayıp, `p = 0.27`, kayıp ihtimali paket boyutundan bağımsız.

| Paket kaybı | TCP tarzı | CART | FEC | Tek büyük paket |
|---|---|---|---|---|
| %1 | %78 | %83 | %97 | %99 |
| %5 | %28 | %40 | %62 | %95 |
| %10 | %7 | %15 | %25 | %90 |

**Sonucu:** Bu varsayımlarda CART, aynı paketleri kullanan TCP tarzını geçiyor ama FEC'in ve tek büyük paketin gerisinde kalıyor. Büyük çerçeveli linklerde mesajı bölmek avantaj değil; 6. karar bu bulgudan çıktı.

## 8. Karar 6: link senaryosu

**Karar:** Ana senaryo uydu IoT: GEO, küçük çerçeve, yaklaşık 600 ms RTT. Karşı örnek genel kablosuz (Wi-Fi, LTE). LPWAN (LoRaWAN) kapsam dışı.

| Seçenek | Değerlendirme |
|---|---|
| **Uydu IoT (ana)** | `T_LM` için en geniş süre burada; çerçeve küçük olduğu için mesaj zaten parçalanır |
| **Genel kablosuz (karşı örnek)** | RTT kısa, çerçeve büyük; CART'ın kaybetmesi beklenir |
| LPWAN (elendi) | Veri hızı çok düşük, her digest byte'ı süreye yansır; LM çalıştıran agent senaryosu zorlama |

RTT beklemeden tamamlanan mesaj oranı: 85 B çerçeve, 8 B header, 1.2 KB mesaj, pakette yaklaşık 12 kelime, `p ≈ 0.14`.

| Çerçeve kaybı | Tek büyük paket | TCP tarzı | CART | FEC |
|---|---|---|---|---|
| %1 | %86 | %85 | %86 | %99 |
| %5 | %46 | %44 | %47 | %79 |
| %10 | %21 | %19 | %22 | %48 |

**Sonuçları:**
- Tek büyük paketin avantajı kapanıyor, çünkü büyük paket linkte parçalanıyor ve bir parçanın kaybı tümünü bozuyor.
- CART bu varsayımlarda öne geçmiyor, TCP tarzı ve tek büyük paketle başa baş kalıyor.
- %5 kayıpta FEC'e yetişmek için `p ≈ 0.72`, yani kelime başına yaklaşık %97 isabet gerekiyor. **Projenin en büyük riski bu; ön deney bu yüzden ilk iş.**
- Çerçeve boyutu, RTT, kayıp ve burst simülatörde parametredir; ikinci senaryo az iş ekler.

**Doğrulanacak:** 85 B çerçeve boyutu varsayımdır, 3GPP standardından kontrol edilmeli. 3GPP'nin uydu IoT için HARQ feedback'in kapatılmasını tartıştığı görüldü; nihai durum da kontrol edilmeli.

## 9. Tasarımda ele alınacak noktalar

Bunlar inceleme sırasında çıkan ve önerilen noktalardır, henüz ayrı ayrı onaylanmadı:

- **Digest'in yeri:** Figure 1'de digest komşu pakette taşınıyor. Burst ikisini birden götürebilir; digest daha uzaktaki bir pakete konmalı.
- **Exact bilgisi:** Alıcı, kaybolan paketin exact olup olmadığını bilemez. Bu bilgi de başka bir pakette taşınmalı.
- **Son paketin kaybı:** Sequence boşluğu oluşmaz. Header'da toplam paket sayısı ve alıcıda timer gerekir.
- **Mesajın tamamının veya NACK'in kaybı:** Göndericide de timer gerekir. Figure 1'de bu yok.
- **Mesaj hash'i:** Yanlış kabulü yakalamak için mesajın tamamına uzun bir hash eklenmeli.

## 10. Benzer çalışmalar (kısa tarama)

- [Reparo](https://arxiv.org/abs/2305.14135): video konferansta kaybı üretken modelle tamamlar, retransmission kullanmaz.
- [SoundSpring](https://arxiv.org/abs/2501.12696): ses paketlerindeki kaybı masked language modeling ile tamamlar.
- [SyncSC](https://arxiv.org/html/2408.04535v1): metin paketi kaybında BERT kullanır. CART'a en yakın bulunan çalışma.

Taramada, tahmini digest ile doğrulayıp tutmazsa NACK'e dönen bir sistem bulunamadı. Tarama kısa olduğu için "ilk biziz" iddiası daha geniş bir literatür taraması gerektirir.

## 11. Bonus hedefleri

| Bonus | Puan | Durum |
|---|---|---|
| Projede [NVIDIA Sionna](https://developer.nvidia.com/sionna) kullanmak | 30 | Hedefleniyor, kullanım şekline karar verilmedi |
| Final raporunu Overleaf'te bilimsel konferans makalesine çevirmek | 20 | Hedefleniyor |

Sionna puanının tam koşulu hocadan teyit edilmeli: hangi kullanım yeterli sayılıyor?

**Sionna için öneri (onay bekliyor):** Sionna, uydu linkinde hangi çerçevenin kaybolduğunu önceden üretir ve dosyaya yazar. Protokol simülatörü bu kayıp izlerini okur. Uydu kanalı için [OpenNTN](https://github.com/ant-uni-bremen/OpenNTN) eklentisi kullanılabilir: 3GPP TR 38.811 uydu kanal modellerini içerir, GEO yüksekliğini destekler.

**Makale için öneri (onay bekliyor):** Rapor baştan konferans makalesi düzeninde yazılır, böylece sonradan çevirme işi kalmaz.

## 12. Açık kalanlar

- Sionna'nın projeye nasıl bağlanacağı ve bonus koşulları.
- Ön deney sonucu: model, `p`, `T_LM` ve paketteki kelime sayısı.
- Kelime mi, token mı interleave edilecek?
- Mesajların dili (öneri: İngilizce) ve veri kaynağı.
- Teslim tarihi ve istenenler (kod, rapor, sunum, canlı demo, ara teslim).
- Kim hangi rolü alıyor?
