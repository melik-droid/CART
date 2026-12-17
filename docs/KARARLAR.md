# CART: Tasarım Kararları

CSE 476/575, Fall 2026. Ekip: Yusuf Alperen Çelik, Melik Ahmet Caymazoğlu.

Son güncelleme: 17 Aralık 2026. Görev dağılımı ayrı dosyada: [GOREV_DAGILIMI.md](GOREV_DAGILIMI.md).

**Sayılar hakkında:** Kurtarma oranları ve model süreleri ön deneyde ölçüldü ([ON_DENEY.md](ON_DENEY.md)). Mesaj tamamlanma oranları ve gecikmeler bu ölçümlerden yapılan **hesaplardır**, simülasyonla doğrulanmadan rapora girmemeli.

## 1. Özet

| # | Konu | Karar | Opsiyonel ek |
|---|---|---|---|
| 1 | Kurtarma akışı | Sıralı: önce LM, olmazsa NACK | Uyarlamalı akış |
| 2 | Digest | Paket başına bir kısa hash, uzak bir pakette taşınır | Kelime veya grup başına hash |
| 3 | Çalışma ortamı | Ortak çekirdek; önce simülasyon, sonra UDP | |
| 4 | LM | ModernBERT large, 8 kelimelik paket, 10 mesaja kadar geçmiş (başlangıç ayarları) | |
| 5 | Baseline | TCP tarzı, FEC (XOR ve Reed-Solomon), tek büyük paket | |
| 6 | Link senaryosu | Ana: uydu IoT. Karşı örnek: genel kablosuz | |
| 7 | Paketleme | Kelime yerine token dağıtılır, paketler karışık sırayla gönderilir | |
| 8 | Kayıp kaynağı | Sionna kayıp listesini önceden üretir | |
| 9 | İlk ek hedef | CART + FEC, özellikle konuşmanın ilk mesajlarında | |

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

Karar verilirken kullanılan örnek (varsayım, ölçüm değil): tek kayıp, `p = 0.3`, `T_LM = 40 ms`.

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
- Mesaj son eksik parçayla tamamlandığı için birden fazla kayıpta hepsi kurtarılmalıdır. Kayıplar bağımsızsa koşul kabaca `T_LM < p^k × RTT` olur. `p = 0.3` ve `k = 3` için ihtimal %2.7, `p = 0.95` için %86'dır.

## 4. Karar 2: digest

**Karar:** Varsayılan olarak paket başına bir kısa digest. Bir digest'in kaç kelimeyi kapsadığı kodda parametre olur.

Karar verilirken kullanılan örnek (varsayım): pakette 8 kelime (yaklaşık 48 B), doğru kelime %85 ihtimalle LM'in ilk 5 adayında. Ön deneyde ModernBERT large için bu oran yaklaşık %95 çıktı.

| Seçenek | Hash boyutu | Metne ek yük | Paketin tamamı kurtulur |
|---|---|---|---|
| **Paket başına (seçilen)** | 4 B | ~%8 | ~%27 |
| Kelime başına | 8 × 2 B | ~%33 | ~%27 |
| Grup başına (4 kelime) | 2 × 3 B | ~%13 | ~%27 |

**Neden paket başına?** En az ek yük onda ve proposal'daki tarife en yakın olan o. Kelime başına hash'in %33'lük ek yüküyle 3 pakete 1 parity konabilir; bu da FEC'e karşı zayıf kalır.

**Nasıl çalışır?** Digest yalnızca doğrulama için kullanılmaz. LM her boşluk için birkaç aday verir, kombinasyonlar olasılık sırasıyla denenir, digest'i tutturan kabul edilir. Deneme sayısına üst sınır konur; ön deneyde 100.000 kullanıldı.

**Sonuçları:**
- Doğru kelimelerden biri bile aday listesinde yoksa paketin tamamı NACK'e gider.
- 100.000 deneme ve 4 B hash ile yanlış kabul ihtimali en kötü durumda yaklaşık %0.002'dir. Sıfır olmadığı için mesajın tamamına ayrıca uzun bir hash eklenmesi önerildi.
- Bir paketin digest'i ve "exact" bilgisi hemen yanındaki pakette değil, uzak bir pakette taşınır. Aksi halde burst ikisini birden götürür.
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

## 6. Karar 4: LM ve başlangıç ayarları

**Karar:** Masked LM olarak **ModernBERT large**. Başlangıç ayarı pakette 8 kelime (yaklaşık 10 token) ve **en fazla** 10 önceki mesaj. Üçü de kodda parametredir.

| Model türü | Ön deney sonucu (8 kelimelik paket, ilk 5 aday) |
|---|---|
| **Masked: ModernBERT large (seçilen)** | Paketlerin %65'i, 37 ms. Aday taramasıyla %94 |
| Span doldurma: T5 v1.1 base | %1, 1605 ms |
| Generative: Qwen2.5 1.5B | %1, 1094 ms |

**Neden 8 kelime?** 12 kelimede kurtarma %94'ten %83'e düşüyor. 4 kelimede %98 ama iki kat paket, header ve digest gerekiyor. Deneylerde 4-12 arası denenir.

**Neden geçmiş?** Kısa mesajlarda, 8 kelimelik pakette:

| Önceki mesaj | Kurtarma | Süre |
|---|---|---|
| 0 | %44 | 25 ms |
| 1 | %66 | 40 ms |
| 3 | %82 | 59 ms |
| 10 | %95 | 116 ms |

**Konuşmanın başı:** 10 bir şart değil, üst sınırdır. Model elinde kaç mesaj varsa onu kullanır. Bu yüzden CART ilk mesajlarda daha zayıf başlar; doğruluk etkilenmez, yalnızca daha çok retransmission olur. İki önlem:
1. İlk mesajlarda CART + FEC (9. karar). Kaç mesaj süreceği deneyle belirlenir, başlangıç önerisi 3.
2. Alıcı agent'ın görev tanımını ve bildiği isimleri modele geçmiş gibi vermek. Ek byte gerektirmez.

İkisi de henüz denenmedi. "Konuşma ilerledikçe kurtarma oranı" raporda ayrı bir grafik olur.

**Sonuçları:**
- Geçmişe yalnızca tamamlanmış ve doğrulanmış mesajlar girer.
- Süreler T4 GPU'da ölçüldü. RoBERTa base aynı makinenin işlemcisinde yaklaşık 340 ms sürdü; alıcıda GPU veya benzeri bir hızlandırıcı gerekir.
- Raporda "alıcının kendi LM'i tahmin ediyor" yerine "alıcının yanında küçük bir boşluk doldurma modeli çalışıyor" denmeli.

## 7. Karar 5: baseline'lar

**Karar:** CART üç yöntemle karşılaştırılır:
1. **TCP tarzı:** CART ile aynı küçük paketler, yalnızca retransmission.
2. **FEC:** CART'ın digest'iyle aynı byte bütçesi. XOR parity ve daha güçlü bir tür olan Reed-Solomon.
3. **Tek büyük paket:** mesaj bölünmeden gönderilir.

**Neden yalnızca TCP tarzı değil?** "Neden FEC kullanmadınız?" ve "Mesajı neden böldünüz?" soruları cevapsız kalırdı.

**FEC bütçesi:** 25 paketlik mesajda digest'ler 100 B tutar, bir yedek paket yaklaşık 56 B'dir. Adil bütçe yaklaşık **2 yedek pakettir**.

**FEC'in sınırı:** XOR'da bir grupta tek kayıp kesin kurtarılır, iki kayıpta retransmission gerekir. Reed-Solomon, 2 yedekle herhangi 2 kaybı kurtarır.

### Hesaplanan karşılaştırma

Varsayımlar: 8 kelimelik 25 paket, bağımsız kayıp, RTT 600 ms, retransmission kaybolmuyor, hash tarama ve paket gönderme süresi yok, exact paket yok. FEC sütunu iki gruba birer XOR yedeğidir; Reed-Solomon biraz daha iyi olur. CART oranları tek paket kaybıyla ve kısa mesajlarla ölçüldü, bu yüzden özellikle %5 ve %10 satırları **iyimser olabilir**.

Retransmission beklemeden tamamlanan mesajlar:

| Kayıp | TCP tarzı | FEC, 2 yedek | CART, geçmişsiz | CART, 3 mesaj | CART, 10 mesaj |
|---|---|---|---|---|---|
| %1 | %78 | %98 | %87 | %96 | %99 |
| %2 | %60 | %94 | %76 | %92 | %98 |
| %5 | %28 | %73 | %49 | %80 | %94 |
| %10 | %7 | %36 | %24 | %64 | %89 |

Ortalama tamamlanma süresi:

| Kayıp | TCP tarzı | FEC, 2 yedek | CART, 10 mesaj | Hızlı olan |
|---|---|---|---|---|
| %1 | 433 ms | 310 ms | 332 ms | FEC |
| %2 | 538 ms | 334 ms | 360 ms | FEC |
| %5 | 734 ms | 461 ms | 418 ms | CART |
| %10 | 857 ms | 682 ms | 473 ms | CART |

**Sonucu:** Geçmişsiz CART, FEC'e kaybediyor. 10 mesaj geçmişle az kayıpta FEC, çok kayıpta CART daha hızlı görünüyor. Bu, simülasyonda sınanacak ana hipotezdir.

## 8. Karar 6: link senaryosu

**Karar:** Ana senaryo uydu IoT: GEO, küçük çerçeve, yaklaşık 600 ms RTT. Karşı örnek genel kablosuz (Wi-Fi, LTE). LPWAN (LoRaWAN) kapsam dışı.

| Seçenek | Değerlendirme |
|---|---|
| **Uydu IoT (ana)** | `T_LM` için en geniş süre burada; çerçeve küçük olduğu için mesaj zaten parçalanır |
| **Genel kablosuz (karşı örnek)** | RTT kısa (örneğin 50 ms), LM süresi bundan uzun; CART'ın kaybetmesi beklenir |
| LPWAN (elendi) | Veri hızı çok düşük, her digest byte'ı süreye yansır; LM çalıştıran agent senaryosu zorlama |

**Sonuçları:**
- Büyük çerçeveli linkte tek büyük paket çok avantajlıdır: %5 kayıpta mesajların %95'i ilk seferde gider. 85 B çerçevede aynı mesaj yaklaşık 15 parçaya bölünür ve bu oran %46'ya iner.
- Çerçeve boyutu, RTT, kayıp ve burst simülatörde parametredir; ikinci senaryo az iş ekler.
- %10 kayıp yüksek bir orandır, zorlama testi olarak görülmeli. Uyduda hangi oranın gerçekçi olduğu Sionna ile belirlenir.

**Doğrulanacak:** 85 B çerçeve boyutu varsayımdır, 3GPP standardından kontrol edilmeli. 3GPP'nin uydu IoT için HARQ feedback'in kapatılmasını tartıştığı görüldü; nihai durum da kontrol edilmeli.

## 9. Karar 7: paketleme

**Karar:**
- **Kelime yerine token dağıtılır** (interleaving). Alıcı eksik yerlerin sayısını ve konumunu kesin bilir; masked LM'e kaç maske konacağı sorunu ek byte olmadan çözülür. Bedeli: iki taraf aynı tokenizer'ı kullanmalı.
- **Paketler karışık sırayla gönderilir** (1, 6, 2, 7, 3, 8...). Böylece burst'te art arda kaybolan paketler mesajda yan yana duran token'ları taşımaz. Ek byte gerekmez.
- **Digest ve "exact" bilgisi uzak bir pakette taşınır.**

Ön deneyde kelimeler dağıtıldı ve token sayısı modele verildi; token dağıtımının kendisi henüz denenmedi. Dağıtılmamış hal ile karşılaştırma sıradaki testtedir.

## 10. Karar 8: Sionna

**Karar:** Sionna, protokolden ayrı bir ön adım olarak çalışır. Uydu kanalında hangi çerçevenin kaybolduğunu zaman sırasıyla dosyaya yazar; simülatör bu listeyi okur. Tekrar gönderilen paket de gönderildiği andaki satıra bakar.

**Neden ayrı adım?** Kanal, protokolün ne yaptığına göre değişmez; sonuç bozulmaz. Bütün yöntemler aynı kayıpları görür, deneyler hızlı koşar ve protokol kodu Sionna'yı beklemez.

**Araçlar:** Sionna 2 ve uydu kanal modelleri için [OpenNTN](https://github.com/ant-uni-bremen/OpenNTN) eklentisi (3GPP TR 38.811, GEO yüksekliğini destekler). Mac'te denenmedi; sorun çıkarsa Colab kullanılır.

**Koşulları:**
- Çerçeve boyutu ve modülasyon sabit kalır; değişirse yeni liste üretilir.
- Listeler yeterince uzun olmalı ve farklı sinyal seviyeleri için ayrı üretilmeli.
- GEO kanalında kayıplar burst'lü çıkmayabilir. Burst deneyleri için elle ayarlanan kayıp modeli korunur.

## 11. Karar 9: CART + FEC

**Karar:** Temel CART çalıştıktan sonraki **ilk ek hedef**. Uyarlamalı akıştan önce gelir.

**Nasıl?** Tek kaybı yedek paket anında kurtarır, fazlası kalırsa LM devreye girer. Öncelikli kullanım yeri, geçmişin henüz birikmediği ilk mesajlardır. Gönderici kaçıncı mesajda olduğunu bildiği için ek sinyal gerekmez.

**Bedeli:** digest'e ek olarak yedek paket de gönderilir; karşılaştırmada toplam byte mutlaka verilmeli.

## 12. Tasarımda ele alınacak noktalar

Proposal'daki Figure 1'de bulunmayan, çözülmesi gereken durumlar (öneri):

- **Son paketin kaybı:** Sequence boşluğu oluşmaz. Header'da toplam paket sayısı ve alıcıda timer gerekir.
- **Mesajın tamamının veya NACK'in kaybı:** Göndericide de timer gerekir.
- **Mesaj hash'i:** Yanlış kabulü yakalamak için mesajın tamamına uzun bir hash eklenmeli.

## 13. Benzer çalışmalar (kısa tarama)

- [Reparo](https://arxiv.org/abs/2305.14135): video konferansta kaybı üretken modelle tamamlar, retransmission kullanmaz.
- [SoundSpring](https://arxiv.org/abs/2501.12696): ses paketlerindeki kaybı masked language modeling ile tamamlar.
- [SyncSC](https://arxiv.org/html/2408.04535v1): metin paketi kaybında BERT kullanır. CART'a en yakın bulunan çalışma.

Taramada, tahmini digest ile doğrulayıp tutmazsa NACK'e dönen bir sistem bulunamadı. Tarama kısa olduğu için "ilk biziz" iddiası daha geniş bir literatür taraması gerektirir.

## 14. Bonus hedefleri

| Bonus | Puan | Durum |
|---|---|---|
| Projede [NVIDIA Sionna](https://developer.nvidia.com/sionna) kullanmak | 30 | Hedefleniyor, kullanım şekli belli (8. karar) |
| Final raporunu Overleaf'te bilimsel konferans makalesine çevirmek | 20 | Hedefleniyor |

**Hocadan teyit edilecekler:** Kayıpları Sionna ile üretmek 30 puan için yeterli mi? Makalede istenen şablon ve sayfa sınırı var mı?

**Makale için öneri (onay bekliyor):** Rapor baştan Overleaf'te, İngilizce ve IEEE konferans şablonuyla yazılır, böylece sonradan çevirme işi kalmaz.

## 15. Sıradaki test

Ön deneyin en büyük boşluğu: her denemede tek paket kayboldu. Sıradaki testte ölçülecekler:
1. Aynı anda birden fazla paket kaybı.
2. Burst, normal ve karışık gönderme sırasıyla.
3. Dağıtılmış ve dağıtılmamış hal.
4. Hash tarama süresi.

## 16. Açık kalanlar

- Teslim tarihi ve istenenler (kod, rapor, sunum, canlı demo, ara teslim).
- Kim hangi rolü alıyor?
- Bonus koşulları (hocadan teyit).
- Mesajların dili (öneri: İngilizce) ve gerçek veri kaynağı.
- Uydu çerçeve boyutu.
