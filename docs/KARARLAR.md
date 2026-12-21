# CART: Tasarım Kararları

CSE 476/575, Fall 2026. Ekip: Yusuf Alperen Çelik, Melik Ahmet Caymazoğlu.

Son güncelleme: 20 Aralık 2026. Görev dağılımı: [GOREV_DAGILIMI.md](GOREV_DAGILIMI.md). İlerleme takibi: [IS_PLANI.md](IS_PLANI.md).

**Sayılar hakkında:** Kurtarma oranları ve model süreleri iki ön deneyde ölçüldü ([DENEY_1.md](deneyler/DENEY_1.md), [DENEY_2.md](deneyler/DENEY_2.md)). Mesaj tamamlanma oranları ve gecikmeler bu ölçümlerden yapılan **hesaplardır**, simülasyonla doğrulanmadan rapora girmemeli.

## 1. Özet

| # | Konu | Karar | Opsiyonel ek |
|---|---|---|---|
| 1 | Kurtarma akışı | Sıralı: önce LM, olmazsa NACK | Uyarlamalı akış |
| 2 | Digest | Paket başına bir kısa hash, uzak bir pakette taşınır | Kelime veya grup başına hash |
| 3 | Çalışma ortamı | Ortak çekirdek; önce simülasyon, sonra UDP | |
| 4 | LM | ModernBERT large, 8 token'lık paket, yaklaşık 250 token geçmiş, en fazla 3.000 hash denemesi (başlangıç ayarları) | |
| 5 | Baseline | TCP tarzı ve FEC (XOR ve Reed-Solomon), hem küçük paketle hem dolu çerçeveyle; tek büyük paket | |
| 6 | Link senaryosu | Ana: uydu IoT. Karşı örnek: genel kablosuz | |
| 7 | Paketleme | Kelime yerine token dağıtılır, pakete token numarası (2 B) konur; 8 token'lık bloklar geniş adımlı sırayla, pakete 3 blok olacak şekilde gönderilir; exact paketler iki kez gider | |
| 8 | Kayıp kaynağı | Sionna kayıp listesini önceden üretir | |
| 9 | CART + FEC | **Projenin ana yöntemi (20 Aralık 2026).** Önce yedek paket, yetmezse LM; tahmini digest yerine yedek paket ve mesaj hash'i doğrular | |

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

**Nasıl çalışır?** Digest yalnızca doğrulama için kullanılmaz. LM her boşluk için birkaç aday verir, kombinasyonlar olasılık sırasıyla denenir, digest'i tutturan kabul edilir. Deneme sayısına üst sınır konur; başlangıç değeri **3.000**.

**Neden 3.000?** Saf Python'da 100.000 denemelik başarısız bir tarama 1,4 saniye sürdü, yani 600 ms'lik RTT'den uzun. 3.000 deneme yaklaşık 40 ms sürüyor ve ortalama gecikmeyi en düşük yapan değerlerden biri. Tarama derlenmiş bir dille yazılırsa sınır yeniden ayarlanır.

**Sonuçları:**
- Doğru kelimelerden biri bile aday listesinde yoksa paketin tamamı NACK'e gider.
- 3.000 deneme ve 4 B hash ile yanlış kabul ihtimali paket başına en kötü durumda yaklaşık %0.00007'dir. Sıfır olmadığı için mesajın tamamına ayrıca uzun bir hash eklenmesi önerildi.
- Bir paketin digest'i hemen yanındaki pakette değil, uzak bir pakette taşınır. Aksi halde burst ikisini birden götürür.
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

**Karar:** Masked LM olarak **ModernBERT large**. Başlangıç ayarı pakette **8 token** ve **en fazla yaklaşık 250 token** geçmiş. Üçü de kodda parametredir.

| Model türü | Ön deney sonucu (8 kelimelik paket, ilk 5 aday) |
|---|---|
| **Masked: ModernBERT large (seçilen)** | Paketlerin %65'i, 37 ms. Aday taramasıyla %94 |
| Span doldurma: T5 v1.1 base | %1, 1605 ms. Eski t5-base ikinci deneyde daha iyiydi (taramayla %69) ama yine çok yavaş |
| Generative: Qwen2.5 1.5B | %1, 1094 ms |

**Neden 8 token? (18 Aralık 2026)** Üçüncü deneyde ([DENEY_3.md](deneyler/DENEY_3.md)) tek kayıpta paketlerin 8 token'da %97'si, 16'da %84'ü, 24'te %72'si, 36'da %46'sı kurtarıldı; burst'te fark daha büyük. Büyük paket daha az kaybolsa da bu düşüşü karşılamıyor: %10 kayıpta 8 token'lık CART mesajların %94'ünü, çerçeveyi dolduran TCP tarzı rakip %61'ini beklemeden tamamlıyor (hesap). Bedeli: mesaj başına yaklaşık 4 kat çerçeve ve %49 fazla byte. Bu yüzden ana deneylerde çerçeve sayısı ve byte da raporlanır, paket boyu parametre olarak kalır.

İlk deneydeki kelime ölçümü: 12 kelimede kurtarma %94'ten %83'e düşüyor, 4 kelimede %98 ama iki kat paket gerekiyor.

**Neden geçmiş?** İlk deneyde, kısa mesajlarda ve 8 kelimelik pakette:

| Önceki mesaj | Kurtarma | Süre |
|---|---|---|
| 0 | %44 | 25 ms |
| 1 | %66 | 40 ms |
| 3 | %82 | 59 ms |
| 10 | %95 | 116 ms |

**Neden sınır token ile?** Bu tabloda 10 mesaj yaklaşık 260 token'dı. İkinci deneyde mesajlar daha uzundu: 3 mesaj (yaklaşık 200 token) yetti, 10 mesaj ek fayda sağlamadı ve modeli yavaşlattı. İkisi de 200-250 token civarını gösteriyor.

**Konuşmanın başı:** 250 token bir şart değil, üst sınırdır. Model elinde ne kadar geçmiş varsa onu kullanır. Bu yüzden CART ilk mesajlarda daha zayıf başlar; doğruluk etkilenmez, yalnızca daha çok retransmission olur. İki önlem:
1. İlk mesajlarda FEC. Dördüncü deneyde ilk 3 mesajda yalnızca FEC, hem CART'tan hem CART + FEC'ten hızlı çıktı (11. bölüm).
2. Alıcı agent'ın görev tanımını ve bildiği isimleri modele geçmiş gibi vermek. Ek byte gerektirmez.

İkincisi henüz denenmedi. "Konuşma ilerledikçe kurtarma oranı" raporda ayrı bir grafik olur.

**Sonuçları:**
- Geçmişe yalnızca tamamlanmış ve doğrulanmış mesajlar girer.
- Birden fazla kayıpta, kurtarılan paketin token'ları yerine konur ve model kalan boşluklar için yeniden çalıştırılır. İkinci deneyde 5 kayıpta mesajın tamamını kurtarma oranını %73'ten %82'ye çıkardı.
- Süreler T4 GPU'da ölçüldü. RoBERTa base aynı makinenin işlemcisinde yaklaşık 340 ms sürdü; alıcıda GPU veya benzeri bir hızlandırıcı gerekir.
- Raporda "alıcının kendi LM'i tahmin ediyor" yerine "alıcının yanında küçük bir boşluk doldurma modeli çalışıyor" denmeli.

## 7. Karar 5: baseline'lar

**Karar:** CART üç yöntemle karşılaştırılır:
1. **TCP tarzı:** yalnızca retransmission.
2. **FEC:** CART'ın digest'iyle aynı byte bütçesi. XOR parity ve daha güçlü bir tür olan Reed-Solomon.
3. **Tek büyük paket:** mesaj bölünmeden gönderilir.

**Neden yalnızca TCP tarzı değil?** "Neden FEC kullanmadınız?" ve "Mesajı neden böldünüz?" soruları cevapsız kalırdı.

**FEC bütçesi:** CART'ın digest'leriyle aynı byte. 17 paketlik mesajda digest'ler 68 B tutar; küçük paketle yaklaşık 2, dolu çerçeveyle yaklaşık 1 yedek eder.

**FEC'in sınırı:** XOR'da bir grupta tek kayıp kesin kurtarılır, iki kayıpta retransmission gerekir. Reed-Solomon, 2 yedekle herhangi 2 kaybı kurtarır.

### Dolu çerçeveli rakip

**Karar (17 Aralık 2026):** TCP tarzı ve FEC, 85 B'lık çerçeveyi dolduran paketlerle de ölçülür. Gerçek bir protokol küçük paket göndermek zorunda değildir; yalnızca küçük paketli rakiple karşılaştırmak CART'ı haksız yere iyi gösterir.

### Rakiplerin ayarı (19 Aralık 2026, kod: `src/cart/baselines/`)

- Rakipler CART'ın gönderici ve alıcısını kullanır, yalnızca LM adımı kapalıdır. Digest, mesaj hash'i ve exact kopyaları taşımazlar; header'ları 7 B'dır.
- Küçük paket, CART'ın metin paketi gibi 24 token taşır; dolu çerçeve 39 token.
- FEC bütçesi digest'lerin byte'ı kadardır, en az 1 yedek. **Ek rakip:** CART'ın kullandığı çerçeve sayısına ulaşana kadar yedek gönderen FEC (`rs-equal`). Uyduda asıl maliyet çerçeve olduğu için en zorlu ve en adil rakip budur.

### Hesaplanan karşılaştırma

17 küçük pakete bölünen mesaj. Bütün yöntemler token numarası gönderir. Varsayımlar: kayıplar bağımsız ve paket boyutuna bağlı değil, exact paket yok, digest'ler ulaşıyor, FEC Reed-Solomon. CART'ın kurtarma oranları ikinci deneyde ölçüldü; 4 ve 5'ten fazla kayıp için tahmindir.

Retransmission beklemeden tamamlanan mesajlar:

| Kayıp | CART | TCP tarzı, küçük paket | TCP tarzı, dolu çerçeve | FEC, küçük paket (2 yedek) | FEC, dolu çerçeve (1 yedek) |
|---|---|---|---|---|---|
| %1 | %99 | %84 | %95 | %100 | %100 |
| %2 | %98 | %71 | %90 | %99 | %99 |
| %5 | %96 | %42 | %77 | %93 | %97 |
| %10 | %93 | %17 | %59 | %71 | %89 |

Toplam byte: CART yaklaşık 520, dolu çerçeveli TCP tarzı 360, dolu çerçeveli FEC 440. Geçmişsiz CART bu tablodan zayıftır; token dağıtımıyla henüz ölçülmedi.

**Simülasyonda sınanacak ana hipotez:** CART, yüksek kayıpta (yaklaşık %10) dolu çerçeveli FEC'i geçer; %5 ve altında geçmez. Burst'te durum ayrıca ölçülmeli. Hesabın kodu: `docs/deneyler/deney_2/8_dolu_cerceve_hesabi.py`.

### Simülasyondaki ilk karşılaştırma (19 Aralık 2026)

**Sahte LM ile, rapora girmez.** 450 mesaj, 26 kbps, RTT 600 ms; varsayım: LM her bloğu %97 ihtimalle 40 ms'de kurtarıyor. Ortalama tamamlanma süresi (ms):

| Kayıp | CART | TCP tarzı, dolu çerçeve | FEC, dolu çerçeve (digest bütçesi) | FEC, CART kadar çerçeve |
|---|---|---|---|---|
| %2 | 527 | 486 | 433 | 431 |
| %5 | 554 | 580 | 448 | 435 |
| %10 | 607 | 741 | 525 | 446 |
| %10, ortalama burst 3 | 623 | 630 | 565 | 494 |
| Çerçeve / mesaj (ACK ve NACK dahil) | 10-11 | 6-7 | 7-8 | 10 |

- **Yukarıdaki hipotez bu ayarda tutmadı:** CART, %10 kayıpta da dolu çerçeveli FEC'ten yavaş. Neden: CART mesaj başına ortalama 8,9 veri çerçevesi gönderiyor, FEC yaklaşık 6.
- **Model iyileşse de sonuç değişmiyor:** LM kusursuz ve 0 ms olsa bile, CART kadar çerçeve kullanan FEC denenen altı kanalın hepsinde daha hızlı (%10 kayıp; burst yok, 3 ve 6; 26 kbps ve 1 Mbps).
- **CART'ın önde olduğu yer:** çerçeve süresi önemsizken (1 Mbps, RTT 600 ms), kusursuz LM ile digest bütçeli FEC'i geçiyor (345 ve 382 ms).
- Bu yüzden LM, FEC'in yerine değil üstüne kondu (11. bölüm). Gerçek modelle ölçüm: [DENEY_4.md](deneyler/DENEY_4.md).

**CART'ın paket boyutu yeniden ölçüldü:** 16, 24 ve 36 token'lık paketlerde kurtarma belirgin şekilde düştü, 8 token seçildi (6. bölüm, [DENEY_3.md](deneyler/DENEY_3.md)).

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
- %10 kayıp yüksek bir orandır, zorlama testi olarak görülmeli. Skylo ölçümü ([arXiv 2609.06280](https://arxiv.org/html/2609.06280)) kaybın mesaj boyuyla arttığını yazıyor ama metinde oran vermiyor. Sionna ile 3GPP'nin GEO sinyal aralığının üst kısmında, 4 tekrarlı hatta %16-43 kayıp çıktı; oran tekrar sayısına bağlı ([DENEY_7.md](deneyler/DENEY_7.md)).

**Çerçeve boyutu:** 85 B, NB-IoT'nin ilk sürümündeki (Cat NB1) downlink sınırıyla aynıdır: 680 bit. Aynı sürümde uplink 1000 bit (125 B), Cat NB2'de iki yön de 2536 bit (317 B). 317 B'de aynı mesaj yalnızca yaklaşık 4 parçaya bölünür ve "mesaj zaten parçalanır" gerekçesi zayıflar; bu yüzden deneylerde 125 B ve 317 B de denenmeli.

**Veri hızı (karar, 20 Aralık 2026, Alperen):** Sionna kayıplı ana sonuçlar **10 kbps** hattıyla (`robust`, her çerçeve 4 kez) alınır; 26 kbps (`fast`, tekrarsız) iyi sinyal örneğidir. Neden: 26 kbps teorik tepe hızıdır ve 3GPP'nin GEO sinyal seviyelerinde çalışmıyor, 10 kbps'lik hat bu aralığın üst kısmında çalışıyor ([DENEY_7.md](deneyler/DENEY_7.md) 3. bölüm). 19 Aralık'ta ana değer 26 kbps seçilmişti; Deney 4 ve 5 o hızla yapıldı ve geçerli kalıyor, çünkü kanalları zaten varsayım.

**Neden önemli?** Küçük paket de bir çerçevenin tamamı kadar süre tutar. Simülatörle, kayıpsız durumda 20 küçük paketin (8 token) ve 5 dolu çerçevenin varış süresi:

| Veri hızı (varsayım) | 20 küçük paket | 5 dolu çerçeve | Fark |
|---|---|---|---|
| 2 kbps | 7.100 ms | 2.000 ms | 5.100 ms |
| 10 kbps | 1.660 ms | 640 ms | 1.020 ms |
| 26 kbps (Cat NB1 downlink tepe hızı, ikincil kaynak) | 823 ms | 431 ms | 392 ms |
| 62 kbps (Cat NB1 uplink tepe hızı, ikincil kaynak) | 519 ms | 355 ms | 165 ms |

Bir retransmission beklemek en az 600 ms. Yani düşük hızda küçük paketin ek süresi, CART'ın kazandırdığı RTT'den büyük olabilir. Önceki "beklemeden tamamlanan mesaj" hesapları bu süreyi içermiyor. Gerçek GEO NB-IoT ölçümünde (Skylo) gecikme 32 B'a kadar yaklaşık 9 s, 64 B'ta 11-12 s, 128 B'ta 15 s üzeri ([arXiv 2609.06280](https://arxiv.org/abs/2609.06280)); ağa erişim süresi de dahil olduğu için bizim 600 ms'lik modelimiz iyimserdir.

**Standarttan kontrol (21 Aralık 2026, A10):** 680 bit doğru. TS 36.306 (V19.4.0) Tablo 4.1C-1: Cat NB1 terminalin alabileceği en büyük downlink bloğu 680 bit; Cat NB2'de 2536 bit (Rel-17 16QAM ile 4968). TS 36.213 (V20.0.0) Tablo 16.4.1.5.1-1, NPDSCH blok boyu tablosunda 680 bit hem 4 subframe'de (I_TBS 10) hem 10 subframe'de (I_TBS 4) var; bizim iki hattımız (`fast` 4, `robust` 10 subframe) bu iki hücreye denk geliyor.

**Hâlâ ikincil kaynaktan:** tablodaki tepe hızlar (26 ve 62 kbps) ve uplink 1000 bit. 3GPP'nin uydu IoT için HARQ feedback'in kapatılmasını tartıştığı görüldü; nihai durum kontrol edilmedi.

## 9. Karar 7: paketleme

**Karar:**
- **Kelime yerine token dağıtılır** (interleaving). Alıcı eksik yerlerin sayısını ve konumunu kesin bilir; masked LM'e kaç maske konacağı sorunu ek byte olmadan çözülür. Bedeli: iki taraf aynı tokenizer'ı kullanmalı.
- **Paketler geniş adımlı sırayla gönderilir** (14 pakette 1, 4, 7, 10, 13, 2, 5...). Böylece burst'te art arda kaybolan paketler mesajda yakın duran token'ları taşımaz. Ek byte gerekmez. Adım, paket sayısıyla aralarında asal olan ve art arda 5 paketi birbirinden en uzak tutan sayıdır; iki taraf da paket sayısından hesaplar.
- **Pakete metin değil token numarası konur** (17 Aralık 2026). Her token 2 B: ModernBERT sözlüğü yaklaşık 50 bin satır, 2 B ile 65.536 farklı numara yazılabilir. Örnek bir pakette metin 50 B, numaralar 20 B tuttu. Rakipler de aynı kodlamayı kullanır. Bedeli: paket doğrudan okunmaz, demoda çevrilerek gösterilir.
- **Digest uzak bir pakette taşınır.**

### Paket formatı (19 Aralık 2026, kod: `src/cart/core/`)

İki birim var:
- **Blok:** en fazla 8 metin token'ı ve kendi digest'i. LM'in kurtardığı parça budur; arayüzdeki "paket numarası" blok numarasıdır.
- **Paket:** ağda giden, bir çerçeveye sığan parça. İçinde 3 blok ya da exact token'lar bulunur.

**Neden 3 blok?** 8 token'lık aramanın yüksek kurtarma oranı korunur, çerçeve sayısı yaklaşık üçte bire iner. Üçüncü deneyde art arda 3 tane 8 token'lık paket kaybolunca hepsi %91 kurtarıldı, 24 token'lık tek pakette bu oran %72. İki paket birden kaybolunca (6 blok) digest'i gelen blokların %94,5'i kurtarıldı, ama bütün blokları kurtarılan mesaj %60,2 (digest'i de kaybolan bloklar dahil; aynı ölçümde tek paket kaybında %92,9); ölçüm [GOREV_DAGILIMI.md](GOREV_DAGILIMI.md) B5 bölümünde.

| Alan | Boyut | Ne işe yarar? |
|---|---|---|
| Mesaj numarası | 2 B | Paketin hangi mesaja ait olduğu |
| Paket türü | 1 B | Metin, exact, yedek (FEC), NACK veya ACK; iki biti işaret: "mesaj hash'i var" ve "cevap ver" |
| Paket numarası | 1 B | Boşluğu bulmak ve token'ları yerine koymak |
| Exact paket sayısı | 1 B | İlk kaç paketin exact olduğu |
| Toplam token sayısı | 2 B | Mesajın uzunluğu |
| Exact token sayısı | 2 B | Toplamdan çıkarılınca metin token'ı, blok ve paket sayısı bulunur |
| **Header toplamı** | **9 B** | |
| Mesaj hash'i | 8 B | Yalnızca iki pakette |
| Digest'ler | blok başına 4 B | Mesajın yarısı kadar uzaktaki bir paketin blokları |
| Token numaraları | token başına 2 B | 3 blokta 48 B; dolu paket 69 B, hash'le 77 B |

- **Exact paketler iki kez gönderilir**, biri en başta biri en sonda. Kaybolurlarsa LM hiç denenemediği için. 450 mesajda, %10 bağımsız kayıpta exact token'ları eksik kalan mesaj %8,3'ten %0,8'e indi (simülasyon).
- **Exact paketler en küçük numaraları alır.** Her header'da exact paket sayısı yazdığı için alıcı, kaybolan paketin exact olup olmadığını ayrı bir işaret olmadan bilir.
- **Exact paketler, token'ların metindeki yerini de taşır** (başlangıç konumu 2 B, uzunluk 1 B). İki kopya da kaybolursa metin token'larının yeri de hesaplanamaz; alıcı bu durumda LM'i denemeden bütün eksikleri ister. RTT zaten bekleneceği için ek gecikme olmaz.
- **Sınır:** paket ve blok numaraları 1 B olduğu için bir mesajda en fazla 2.040 metin token'ı olabilir.
- **Ölçülen maliyet:** 450 mesajda ortalama 8,9 çerçeve ve 568 B. Bunun 1,6 çerçevesi exact paketler ve kopyaları. Dolu çerçeveli TCP tarzı rakip yaklaşık 5,1 çerçeve (hesap).
- **Digest**, blok numarası ve token numaraları üzerinden hesaplanır (BLAKE2b, 4 B). Mesaj numarası dahil edilmez, çünkü `recover`'a gitmiyor ve aramada digest'i B yeniden hesaplıyor. Mesaj hash'i de BLAKE2b, 8 B. İki fonksiyon da `src/cart/interface.py` içinde.

İkinci deneyde ölçülen, kurtarılan paket oranı (3.000 deneme):

| Art arda kayıp | Token dağıtımı, geniş adım | Kelime dağıtımı, geniş adım | Kelime dağıtımı, yarım kaydırma (1, 6, 2, 7...) | Dağıtılmamış |
|---|---|---|---|---|
| 1 | **%95** | %78 | %78 | %8 |
| 3 | **%94** | %77 | %61 | %2 |
| 5 | **%92** | %73 | %40 | %1 |

Kelime sütunlarında token sayısı alıcıya verilmedi. Yarım kaydırma ilk seçilen sıraydı; 3 ve daha uzun burst'lerde geride kaldığı için değiştirildi.

## 10. Karar 8: Sionna

**Karar:** Sionna, protokolden ayrı bir ön adım olarak çalışır. Uydu kanalında hangi çerçevenin kaybolduğunu zaman sırasıyla dosyaya yazar; simülatör bu listeyi okur. Tekrar gönderilen paket de gönderildiği andaki satıra bakar.

**Neden ayrı adım?** Kanal, protokolün ne yaptığına göre değişmez; sonuç bozulmaz. Bütün yöntemler aynı kayıpları görür, deneyler hızlı koşar ve protokol kodu Sionna'yı beklemez.

**Araçlar:** Sionna 2 ve uydu kanal modelleri için [OpenNTN](https://github.com/ant-uni-bremen/OpenNTN) eklentisi (3GPP TR 38.811, GEO yüksekliğini destekler). 20 Aralık 2026 kontrolü: OpenNTN 2, Sionna 2 (PyTorch) ile çalışıyor, `pip install openntn` ile kuruluyor, 160 km ile 35.786 km arası uydu yüksekliğini destekliyor. Mac'te (M1 Pro) çalıştı, Colab gerekmedi.

**Koşulları:**
- Çerçeve boyutu ve modülasyon sabit kalır; değişirse yeni liste üretilir.
- Listeler yeterince uzun olmalı ve farklı sinyal seviyeleri için ayrı üretilmeli.
- Burst deneyleri için elle ayarlanan kayıp modeli korunur.

**Yapıldı (20 Aralık 2026):** iki hat ve üç ortam için 29 liste, [DENEY_7.md](deneyler/DENEY_7.md). Kayıplar, yürüyen kullanıcıda burst'lü çıktı. Liste yalnızca üretildiği hatla kullanılır, çünkü iki satır arasındaki süre o hattın çerçeve süresidir; `load_trace` kanalı ve hattı birlikte verir.

## 11. Karar 9: CART + FEC

**Karar:** Ana plandadır (17 Aralık 2026'da ek hedef olmaktan çıkarıldı). İlk kayıpları yedek paketler, fazlasını LM karşılar. 20 Aralık 2026'da yapıldı ve gerçek modelle ölçüldü: [DENEY_4.md](deneyler/DENEY_4.md).

**Ana deneyin mesajları (karar, 20 Aralık 2026, Melik):** B2 `final` ve ayarda hiç kullanılmamış yeni uzun mesajlar; DENEY_4'ün mesajları ayarda kullanıldığı için son deneye girmez. Tasarım: [GOREV_DAGILIMI.md](GOREV_DAGILIMI.md), "Ana deney, 1. kısım".

**Projenin ana yöntemi CART + FEC'tir (karar, 20 Aralık 2026, Alperen ve Melik).** Neden: digest'li CART her kanalda FEC'ten yavaş kaldı; CART + FEC uzun mesajda ve %10 ve üstü kayıpta aynı yedek sayılı FEC'i geçti (DENEY_4). Digest'li CART raporda ve sunumda "ilk sürüm" olarak, karşılaştırmalarda da yer alır. Bedeli: CART + FEC exact alanları ayrı pakette göndermediği için öneri metnindeki "ID, tarih ve tutar tahmin edilmez" iddiası "doğrulanmadan teslim edilmez" olur; yanlış metni mesaj hash'i engeller.

**Nasıl? (kod: `src/cart/baselines/hybrid.py`, `solver.py`)**
- Paketler dolu çerçevedir. Mesajın token'ları ve sonunda 8 B'lık mesaj hash'i paketlere sırayla dağıtılır, Reed-Solomon yedekleri eklenir. **Digest, exact paket ve kopya yoktur.**
- Yedekler yetmezse LM çalışır. Gelen yedekler, kaybolan token'lar arasında denklem verir: biri tahmin edilince ötekiler hesaplanır. Digest'in yaptığı "bu tahmin doğru mu?" kontrolünü böylece ek byte olmadan yedek paket yapar.
- Aynı denklemdeki token'lar metinde birbirinden uzaktır.
- Metin ancak mesaj hash'inin en az 48 biti kontrol edilebiliyorsa ve tutuyorsa kabul edilir.
- **Model ne zaman denenmez?** Yedeklerin karşılayamadığı pay paketlerin %40'ını geçerse ya da hiç yedek gelmediyse. O zaman eksik kadar paket istenir.

**Digest'li CART'tan farkı, exact alanlar:** ayrı paketleri yoktur. Kaybolan bir exact token, denklemden hesaplanır veya aday olarak denenir; mesaj hash'i tutmadan hiçbiri teslim edilmez. Proposal'daki "exact alanlar tahmin edilmez" cümlesi bu sürümde "doğrulanmadan teslim edilmez" olur.

**Sonuç (Deney 4, 26 kbps, RTT 600 ms):**
- Uzun mesajlarda %10 ve üstü kayıpta, aynı yedek sayısıyla FEC'ten hızlı (%10'da 505 ve 535 ms, %20'de 680 ve 829 ms). Ortalama sürede digest'li CART'tan da denenen her kanalda hızlı.
- Bir yedek paket daha göndermek LM'den daha çok kazandırıyor; LM aynı süreye daha az çerçeveyle yaklaşmayı sağlıyor.
- Kısa mesajda, düşük kayıpta ve ilk mesajlarda kazanç yok. **Baştaki "öncelikle ilk mesajlarda kullanılır" beklentisi tutmadı:** orada LM'in geçmişi olmadığı için yalnızca FEC daha iyi.

## 12. Kayıp durumları nasıl ele alınıyor?

Proposal'daki Figure 1'de bulunmayan durumlar (kod: `src/cart/core/`, 19 Aralık 2026). Rakipler de aynı kodu kullanır; yalnızca LM adımı kapalıdır.

| Durum | Ne yapılır? |
|---|---|
| Sırasız veya geç gelen paket | Eksik paket, beklenen varış anından 10 ms sonra kayıp sayılır (parametre) |
| Son paketin kaybı | Alıcı ilk gelen header'dan kaç paket olduğunu ve her birinin ne zaman gelmesi gerektiğini hesaplar |
| Mesajın tamamının, NACK'in veya ACK'in kaybı | Gönderici süresinde cevap almazsa tek bir paketi "cevap ver" işaretiyle yeniden yollar; alıcı eksikleri ister ya da ACK'i tekrarlar |
| Tekrar gönderilen paketin kaybı | Alıcının süresi dolar, paket yeniden istenir |
| Çift gelen paket | Yok sayılır, mesaj ikinci kez teslim edilmez |
| Mesaj hash'inin tutmaması | Önce LM'in doldurdukları, yine tutmazsa her şey yeniden istenir; üçüncüde vazgeçilir |
| Link tamamen koparsa | Bir paket 10 kez istendikten ya da gönderici 6 kez cevap alamadıktan sonra iki taraf da "başarısız" der (parametre) |

- **LM ne zaman denenmez?** Eksiklerden biri bile LM ile tamamlanamıyorsa (exact paket, digest'i de kaybolan blok, mesaj hash'ini taşıyan iki paketin de kaybı) hepsi hemen istenir. RTT zaten bekleneceği için LM zaman kazandırmaz. Yeni bir paket gelirse LM yeniden denenebilir.
- **Hash'i doğrulanmayan mesaj teslim edilmez.**
- **Geçmiş:** tarafın kendi gönderdiği mesajlar da dahildir, çünkü onları kesin bilir.
- **Mesajlar arasında sıra beklenmez:** tamamlanan mesaj hemen teslim edilir.
- **"LM mi, NACK mi?"** kararı `receiver.py` içindeki `recover_first` fonksiyonundadır.

## 13. Benzer çalışmalar (kısa tarama, 21 Aralık 2026)

Raporun "Related Work" bölümü bu taramaya dayanır (`report/sections/related.tex`). SyncSC tam okundu, diğerlerinin özeti okundu.

**1. Kaybı modelle tamamlayanlar (CART'a en yakın grup):**
- [Reparo](https://arxiv.org/abs/2305.14135): video konferansta kaybolan görüntü parçalarını üretken modelle tamamlar, yeniden istemez.
- [SoundSpring](https://arxiv.org/abs/2501.12696): ses paketlerindeki kaybı masked language model ile tamamlar.
- [SyncSC](https://arxiv.org/abs/2408.04535): yüz videosu ve konuşmanın metnini gönderir. Metin tarafı CART + FEC'e çok benzer: kelimeleri karıştırır (interleaving), paketleri Reed-Solomon ile korur, kodun kurtaramadığı kelimeleri BERT tahmin eder. %50 üstü kayıpta, 1/2 oranlı RS'ye göre BLEU'yu yaklaşık 0,1 artırıyor. **Fark:** tahmini doğrulamaz ve yeniden istemez; sonucu orijinale benzerlikle (BLEU) ölçer. Konuşma için yeterli, agent mesajında yanlış bir sayı anlamı bozar. CART'ta tahmin digest tutmazsa teslim edilmez.

**2. Radyo alıcısının içinde dil modeli (fiziksel katman):** Burada blok bit hatasıyla gelir ve her bitin ne kadar güvenilir olduğu bilinir. Model bu bilgiyle birlikte kullanılır: Viterbi ([LLM-Viterbi](https://arxiv.org/abs/2604.19035)), polar kod ([Semantic SCL](https://arxiv.org/abs/2610.34729)), kelime düzeyinde birleştirme ([CL-SEC](https://arxiv.org/abs/2603.26125)), kısa kodlardan sonra düzeltme ([Hao vd.](https://arxiv.org/abs/2604.22269)). İkisi yanlış tahmin riskini de ele alıyor:
- [Park vd.](https://arxiv.org/abs/2608.14280): modelin düzeltmesini LDPC kodunun parity kontrolünden geçirip yalnızca tutanı kullanır. "Tahmin et, kontrol et" fikrine en yakın iş.
- [Hao vd.](https://arxiv.org/abs/2604.22269): model emin değilse o parçayı yeniden ister (SHARQ).

**Fark:** bu işler radyonun içinde çalışır, linki tasarlayan kişi yapar. CART üst katmandadır: paket ya tam gelir ya hiç gelmez, bit güvenilirliği bilgisi yoktur; bu yüzden UDP gibi var olan bir ağın üstünde çalışır. Kontrolü kodun yapısıyla değil, göndericinin gönderdiği digest ile yapar.

**"İlk biziz" denir mi? Hayır.** Parçaların hepsi var: modelle tamamlama, tahmini kontrol etme, emin olmayınca yeniden isteme. Söylenebilecek olan: "Kısa taramada, alıcının kaybolan metni dil modeliyle tahmin ettiği, tahmini göndericinin digest'iyle doğruladığı ve tutmazsa yeniden istediği bir transport protokolü bulamadık. Katkımız bu parçaları, uzun gidiş-dönüşlü linklerde agent'lar arası metin için birleştirmek."

Bulunan ama kaynak olarak kullanılmayan: GitHub'daki iTantra prototipi (T5 ile kaybolan metni tamamlıyor, doğrulama yok; makale değil).

## 14. Dersin beklentisi ve bonuslar

**Asıl iş 25 dakikalık sunumdur.** Bir konsepti ve geleceğe yönelik bir fikri anlatır. Kod ve deneyler bu fikri destekler.

| Bonus | Puan | Bizdeki karşılığı |
|---|---|---|
| Sionna ve implementasyon | 30 | CART, simülatör ve Sionna ile üretilen uydu kanalı kayıpları |
| Final raporunu Overleaf'te IEEE LaTeX formatında konferans makalesine çevirmek | 20 | Rapor baştan bu formatta yazılır |

- **Sionna ana plandadır** (8. karar). Duyuruda hoca Sionna'yı kuvvetle öneriyor ve 30 puanı kod veya simülasyon geliştirmeye veriyor; ikisini birden yapmak en güvenli yoldur.
- **Mevcut internet yapısını kullanan projelerden** hoca kod bekliyor. CART UDP üzerinde çalıştığı için bu gruba sayılabilir; o durumda kod bonus değil, zorunlu olur. İki durumda da kod yazıldığı için plan değişmez.
- **Teslim:** sunum, ilgili belgeler ve kod MS Teams'e yüklenir.

**Dil (karar, 19 Aralık 2026):** Sunum Türkçe. Rapor, kod ve deney mesajları İngilizce. Deney mesajları hazır konuşma setlerinden ve JSON'lu agent mesajlarından gelir (B2).

## 15. Ölçülmeyenler

Çoklu kayıp, burst, gönderme sırası, token dağıtımı ve tarama süresi ikinci deneyde; paket boyu ve token dağıtımıyla geçmişin etkisi üçüncü deneyde ölçüldü. Geriye kalanlar:
1. JSON ve exact alanı bol mesajlar: yalnızca 84 IoT mesajıyla bakıldı (Deney 4).
2. Digest'i de kaybolan blokların etkisi. Sıklığı simülasyonla bulundu: %10 kayıpta mesajların yaklaşık %5'i. İki paket birden kaybolunca kaybolan blokların %20'sinin digest'i de kayboluyor (B5 ölçümü).

İki paket (6 blok) kaybının kurtarma oranı B5'te ölçüldü: [GOREV_DAGILIMI.md](GOREV_DAGILIMI.md) B5 bölümü. Mac'te (M1 Pro) modelin bir çalıştırması yaklaşık 130 ms sürüyor (Deney 4). Melik'in Mac'inde (M3) ortanca 189 ms (B8 ölçümü, [GOREV_DAGILIMI.md](GOREV_DAGILIMI.md) B8 bölümü).

## 16. Açık sorular

[IS_PLANI.md](IS_PLANI.md) dosyasında.
