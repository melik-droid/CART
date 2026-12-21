# CART: Görev Dağılımı

CSE 476/575, Fall 2026. Ekip: Yusuf Alperen Çelik, Melik Ahmet Caymazoğlu.

Roller 17 Aralık 2026'da paylaşıldı. İşlerin sırası ve durumu ayrı dosyada: [IS_PLANI.md](IS_PLANI.md).

| Rol | Konu | Kişi |
|---|---|---|
| A | Protokol ve ağ | Alperen |
| B | Kurtarma ve veri | Melik |

## 1. Kararlar

Verilen kararların özeti ve gerekçeleri: [KARARLAR.md](KARARLAR.md), 1. bölüm.

## 2. Rol A: protokol ve ağ

Sorumluluk: mesajın paketlere bölünmesinden karşı tarafta tamamlanmasına kadar olan her şey. LM bu rol için kapalı bir kutudur.

### A1. Simülatör
- Sanal saatle çalışan olay kuyruğu. Gerçek zamanda beklemez.
- Link parametreleri: çerçeve boyutu, RTT, veri hızı, kayıp oranı, burst uzunluğu.
- Üç kayıp kaynağı: Sionna listesi (ana sonuçlar), bağımsız kayıp ve burst'lü kayıp (Gilbert-Elliott; test ve burst deneyleri için).
- Çerçeveden büyük paketler parçalanır; bir parça kaybolursa paketin tamamı kaybolur.
- **Bitti sayılır:** aynı seed aynı sonucu verir, ölçülen kayıp oranı ayarlanan değere uyar.

### A2. Packetizer ve paket formatı
- Exact alanlar ayrı paketlere konur, metnin token'ları paketlere dağıtılır. Tokenizer, B'nin modeliyle aynı olmalı.
- Paketler geniş adımlı sırayla gönderilir (kural: [KARARLAR.md](KARARLAR.md) 9. bölüm); burst yan yana duran token'ları götürmemeli.
- Pakete token numarası konur. Header alanları ve exact paketlerin düzeni: [KARARLAR.md](KARARLAR.md) 9. bölüm.
- Her bloğun digest'i başka bir pakette taşınır. Aradaki mesafe parametre olur; burst ikisini birden götürmemeli.
- Mesajın tamamı için ayrıca uzun bir hash gönderilir.
- **Bitti sayılır:** kayıpsız durumda her mesaj bölünüp birebir geri birleşir.

### A3. Gönderici ve alıcı mantığı
- Ağdan habersiz çekirdek: olay girer, yapılacak işlem çıkar. İçinde `sleep`, socket veya sistem saati bulunmaz.
- Boşluk tespiti, NACK, retransmit buffer, timer'lar.
- Ele alınacak durumlar: son paketin kaybı, mesajın tamamının kaybı, NACK'in kaybı, tekrar gönderilen paketin kaybı, çift gelen paket, sırasız gelen paket, mesaj hash'inin tutmaması.
- Boşluk görülünce paket hemen kayıp sayılmaz, kısa bir süre beklenir. Süre parametredir ve baseline'larda da aynıdır.
- "LM mi, NACK mi?" kararı tek fonksiyonda kalır; uyarlamalı akış sonradan buraya eklenir.
- **Bitti sayılır:** bu durumların her biri için test var ve teslim edilen mesajlar orijinaliyle aynı.

### A4. Baseline'lar
- TCP tarzı: CART ile aynı küçük paketler, yalnızca retransmission.
- FEC: XOR parity ve Reed-Solomon, CART'ın digest'iyle aynı byte bütçesi ([KARARLAR.md](KARARLAR.md) 7. bölüm).
- TCP tarzı ve FEC iki boyutta ölçülür: CART ile aynı küçük paketler ve 85 B'lık çerçeveyi dolduran paketler.
- Tek büyük paket.
- Ek: CART ile aynı sayıda çerçeve kullanan Reed-Solomon.
- Hepsi aynı link modeli ve aynı mesajlarla çalışır.
- **Bitti sayılır:** küçük örneklerde sonuçlar elle yapılan hesapla uyuşur.

### A5. Ölçüm kaydı
- Her mesaj için: tamamlanma süresi, gönderilen toplam byte (header ve digest dahil), retransmission sayısı, LM deneme ve başarı sayısı, yanlış kabul sayısı.
- **Bitti sayılır:** çıktı, B'nin grafik kodunun okuyabildiği ortak formatta.
- **Format:** CSV, her mesaj bir satır. Sütunların anlamı `src/cart/sim/experiment.py` içindeki `Record` sınıfında yazılı.
- `recovery` sütunu kullanılan modeli gösterir. `fake` ile başlayan satırlar sahte LM'dendir, sonuçlara girmez.

### A6. Sionna kayıp listeleri
- Sionna 2 ve OpenNTN ile GEO uydu kanalı; farklı sinyal seviyelerinde çerçeve kaybı.
- Çıktı: zaman sırasıyla "geldi / kayboldu" listesi ve sinyal seviyesine göre kayıp oranı grafiği.
- Mac'te sorun çıkarsa Colab'de üretilir.
- **Bitti sayılır:** simülatör listeleri okuyor, listedeki kayıp oranı Sionna'nın verdiği oranla aynı. Sonuç: [DENEY_7.md](deneyler/DENEY_7.md).

### A7. CART + FEC
- İlk kayıpları yedek paket, kalanları LM kurtarır. Tasarım: [KARARLAR.md](KARARLAR.md) 11. bölüm.
- **Bitti sayılır:** ilk mesajlarda CART ve FEC ile ayrı ayrı karşılaştırılmış, toplam byte raporlanmış. Sonuç: [DENEY_4.md](deneyler/DENEY_4.md).

### A8. Sionna listelerinin kanal adı
- `load_trace` kanalı `sionna-` önekiyle adlandırır. Önek olmazsa grafik kodu bu satırları bağımsız kayıp sayar (`cart.analysis.stats.synthetic`).
- **Bitti sayılır:** bir test, listeden gelen satırların `synthetic` ile ayıklandığını gösteriyor.

### A9. Rapor iskeleti ve A'nın bölümleri
- IEEE konferans şablonu, bölüm başlıkları ve kaynakça; İngilizce. B bölümlerini bu iskelete yazar.
- **Bitti sayılır:** Overleaf'te derleniyor, A'nın bölümleri yazılmış, her sayının yanında kaynağı (deney raporu) belli.

### A10. Literatür ve standart kontrolü
- Kaybı modelle tahmin edip yedek paketle doğrulayan çalışmalar; 680 bitin TS 36.213'ün kendi metninden kontrolü.
- **Bitti sayılır:** bulunanlar `KARARLAR.md` 13. bölümde; "ilk biziz" denip denemeyeceği belli.

### A11. Slaytların ilk taslağı
- Türkçe, 25 dakika. İçerik ve sıra: [SUNUM.md](SUNUM.md).
- **Bitti sayılır:** bütün slaytlar var; ana deney sayılarının geleceği yerler işaretli.

### A'nın rapor bölümleri
Protokol tasarımı, paket formatı, Sionna ile link modeli, baseline'lar.

## 3. Rol B: kurtarma ve veri

Sorumluluk: eksik metnin tahmini, doğrulanması, deney verisi ve sonuçların yorumu. Ağ bu rol için kapalı bir kutudur.

### B1. Ön deney (tamamlandı, 17 Aralık 2026)
- Sonuçlar [DENEY_1.md](deneyler/DENEY_1.md) dosyasında. ModernBERT large seçildi.

### B1b. İkinci deney (tamamlandı, 17 Aralık 2026)
- Çoklu kayıp, burst, gönderme sırası, dağıtılmamış hal, token dağıtımı ve hash tarama süresi. Sonuçlar [DENEY_2.md](deneyler/DENEY_2.md) dosyasında.

### B1c. Daha büyük paketler
- Token dağıtımıyla 8, 16 ve 24 token'lık paketlerde kurtarma oranı, tek ve art arda kayıpta.
- **Bitti sayılır:** CART'ın paket boyutu seçilmiş ve `KARARLAR.md` dosyasına yazılmış.

### B2. Mesaj veri seti
- Gerçekçi agent konuşmaları: JSON alanları ve serbest metin. **Her konuşma en az 11 mesaj** olmalı ki 10 mesajlık geçmiş denenebilsin.
- Konuşmaların ilk mesajları da ölçülür; geçmiş birikirken oranın nasıl arttığı raporlanır.
- Kaynak birlikte seçilecek. Mesajları bir LLM üretirse tahmin etmek kolaylaşabilir; raporda belirtilmeli.
- Eşik ayarı ve son deney için ayrı bölümler.
- **Bitti sayılır:** iki bölüm ayrılmış, mesaj uzunluğu ve exact alan oranı raporlanmış.

**Tasarım (19 Aralık 2026, Melik):**
- **Kaynak (karar, 19 Aralık 2026: karışık):**
  - `camel`: CAMEL AI Society'den 60 konuşmanın ilk 12 mesajı (720 mesaj). En az 12 mesajlı konuşmalar `Random(476)` ile seçilir; yalnızca ASCII, boşluklar teke indirilir (deney 2'deki işlem).
  - `iot`: uydu IoT senaryosunda iki agent arasında 20 konuşma × 12 mesaj (240 mesaj). Bu oturumda Claude yazar (karar: hazır setteki JSON'lu konuşmalar çok kısa). Mesajlar 40-150 kelime, JSON alanları ve exact değerler (ID, zaman, ölçüm) içerir. Raporda "LLM ile yazıldı" diye belirtilir, sonuçları ayrı gösterilir.
- **Neden Hermes değil?** Hermes function calling'de 11+ mesajlı konuşma yalnızca 153 tane ve mesajlar ortanca 11 kelime. Bu kadar kısa mesaj tek pakete sığar; digest başka pakette taşındığı için tek paketlik mesajda CART'ın kurtaracağı bir şey yoktur.
- **Bölümler:** konuşma düzeyinde, her grupta üçte biri `tune` (B6), üçte ikisi `final`. Bir konuşmanın mesajları tek bölümdedir.
- **Dosyalar:** `data/b2/iot.jsonl` (elle yazılan), `data/b2/conversations.jsonl` (her satır bir konuşma: `id`, `src`, `split`, `messages`). `src/cart/recovery/dataset.py` içindeki `load_messages(path, split)`, Alperen'in `Message` biçimini üretir: konuşmanın i. mesajı, önceki mesajlar geçmiş olarak verilerek ayrı bir mesajdır; ilk mesaj da dahil.
- **Uzunluk süzülmez;** tek pakete sığan mesaj oranı raporlanır.
- **Ölçüm (19 Aralık 2026):** `python -m cart.recovery.dataset data/b2/conversations.jsonl` (B3 tokenizer'ı, Alperen'in paket düzeni). Metin paketi: exact olmayan token'ların paketleri.

  | Grup | Bölüm | Konuşma | Mesaj | Kelime (ortanca) | Token (ortanca) | Metin paketi (ortanca) | Exact token oranı | Tek pakete sığan mesaj |
  |---|---|---|---|---|---|---|---|---|
  | camel | tune | 20 | 240 | 35 | 47 | 2 | %2,2 | %17,9 |
  | camel | final | 40 | 480 | 38,5 | 48,5 | 2 | %2,5 | %17,9 |
  | iot | tune | 7 | 84 | 55 | 83 | 3 | %24,6 | %0 |
  | iot | final | 13 | 156 | 53 | 87,5 | 3 | %25,4 | %0 |

  - CAMEL mesajları tasarımda tahmin edilenden kısa çıktı (100 yerine ortanca 37 kelime; bölümlerde 35 ve 38,5): deney 2'de 100-200 kelimelik mesajlar süzülmüştü, burada konuşmanın tamamı alındı. CAMEL mesajlarının %18'i tek pakete sığar ve CART'la kurtarılamaz; bunlar sonuçlarda ayrı gösterilmeli.
  - IoT mesajları 40-76 kelime ve exact oranı yüksek (%25): ID, zaman ve ölçüm değerleri. Bu, exact paketlerin maliyetini ölçmek için iyi bir zor durum.
  - Aynı komutla iki kez kurulan dosya birebir aynı.

### B3. Exact alan tespiti
- Şüpheli durumda alan exact sayılır: fazladan koruma yalnızca verim kaybettirir.
- A'nın packetizer'ı bu fonksiyonu gönderici tarafında çağırır.
- **Bitti sayılır:** elle etiketlenmiş örneklerde kaçırılan exact alanlar ölçülmüş.

**Tasarım (18 Aralık 2026, Melik):**
- **Yöntem: kurallar.** NER modeli ve göndericide LM elendi: ikisi de göndericiye model ve süre ekler; sınırda kalan durumları zaten digest yakalar.
- **Exact olanlar:** rakam içeren her parça (sayı, tarih, saat, tutar, sürüm, telefon), URL, e-posta, dosya yolu, harf ve rakam karışık ID'ler (`A7F3-221`, UUID, hash), tamamı büyük harfli kelimeler (`API`, `USD`; ikinci deneydeki kural, kelimelerin yaklaşık %0,4'ü, kodda ayar olarak kalır).
- **Exact olmayanlar:** özel isimler (`Alice`, `Berlin`); geçmişten tahmin edilir, yanlışsa digest reddeder.
- **JSON:** yalnızca yukarıdaki desenlere uyan değerler exact. Anahtarlar, noktalama, `true`/`false`/`null` ve düz kelimeli değerler (`"shipped"`) LM'e kalır.
- **Token'a çevirme:** mesaj tek parça halinde ModernBERT tokenizer'ıyla bölünür. Exact bir parçayla tek karakteri bile çakışan token'ın tamamı exact sayılır. Böylece alıcının gördüğü token'lar göndericininkiyle birebir aynı kalır.
- **Arayüz:** `find_exact` yerine `tokenize_message` ve `decode` (4. bölüm). Tokenizer tek yerde, B'de kalır; exact sınırı token ortasına düşmez. Ağa giden format değişmez. Alperen 18 Aralık 2026'da onayladı.
- **Test:** her kural için birim testi; ayrıca yaklaşık 100 mesajlık elle etiketlenmiş set (ikinci deneyin mesajlarından ve JSON'lu agent mesajlarından). Etiketleri Melik kontrol eder. Kaçırılan exact token oranı (hedef sıfır) ve gereksiz yere exact sayılan token oranı raporlanır.
- **Sonradan eklenen kurallar (19 Aralık 2026, ilk ölçümden sonra, Melik onayıyla):** rakamlar arasındaki virgül bölünmez (`$1,249.90`), tire veya alt çizgiyle bağlı büyük harf blokları exact (`TSHIRT-BLK-M`), şemasız alan adları exact (`shop.acme.io`), Bitext yer tutucuları (`{{Order_Number}}`) exact. Rakamsız küçük harfli ID'ler (`abcdef`) bilerek exact sayılmaz; yanlış tahmini digest reddeder.
- **Ölçüm (19 Aralık 2026):** 100 mesajlık set (`data/exact_etiketli.jsonl`), karakter düzeyinde. Kaçırılan: 1.492 etiketli karakterin 6'sı (%0,4), hepsi `abcdef`. Gereksiz exact: bütün karakterlerin %1,3'ü; bunun çoğu kelime yerine geçen Bitext yer tutucuları (`{{Account_Type}}`), gerçek mesajlarda olmaz. Kod: `src/cart/recovery/` (`exact.py`, `tokenizer.py`, `eval_exact.py`).

### B4. LM modülü
- Boşluklu metin ve geçmiş girer; her boşluk için adaylar ve olasılıklar çıkar.
- Geçmiş: en yeni mesajlardan geriye doğru yaklaşık 250 token (parametre). Yalnızca doğrulanmış mesajlar kullanılır.
- Bir paket kurtarılınca token'ları yerine konur ve kalan boşluklar için model yeniden çalıştırılır.
- Konuşma başında agent'ın görev tanımı ve bildiği isimler geçmiş gibi verilebilir.
- Süre ölçülür; simülatör bu değeri sanal saate ekler.
- Aynı girdinin sonucu saklanır, deneyler tekrar koşulduğunda model yeniden çalışmaz.
- **Bitti sayılır:** ön deneydeki isabet oranları bu modülle de elde edilir.

**Tasarım (19 Aralık 2026, Melik):**
- **B4 ile B5'in sınırı:** B4 yalnızca tahmin yapar. Arama, digest kontrolü ve "kurtarılanı yerine koy, modeli yeniden çalıştır" döngüsü B5'tedir; `recover` B5'te yazılır. Böylece B4 tek başına test edilir ve ölçülür.
- **Arayüz** (`src/cart/recovery/lm.py`, B'nin içinde; ortak arayüz değişmez):
  ```python
  MaskedLM(cache_path=None, top_k=100, history_tokens=250, device=None)
  predict(tokens, positions, history) -> Prediction
  # tokens: mesajın bütün token'ları, tahmin edilecek yerlerde None
  # positions: tahmin edilecek yerler; tokens içindeki her None burada olmalı
  # history: önceki doğrulanmış mesajlar (metin), eskiden yeniye
  # Prediction: candidates (positions sırasıyla her yer için {token: log olasılık}, en iyi top_k), elapsed_ms
  ```
- **Modele giden girdi:** `[CLS]` + geçmiş + mesaj + `[SEP]`. Geçmiş, mesajlar B3'ün tokenizer'ıyla bölünüp `[SEP]` ile birleştirilerek kurulur; en yeniden geriye doğru `history_tokens` kadarı alınır. Model sınırı (8.192 token) aşılırsa önce geçmiş kısalır. Tahmin edilecek yerlere `[MASK]` konur, hepsi tek çalıştırmada tahmin edilir.
- **Adaylar:** özel token'lar (`[MASK]`, `[SEP]` ve benzerleri) hiç aday olmaz, çünkü tokenizer metinden özel token üretmez (B3).
- **Süre (karar, 19 Aralık 2026):** model ilk çalıştığında gerçek süre ölçülür ve sonuçla birlikte cache'e yazılır; aynı girdi yeniden gelince saklanan süre kullanılır. Ölçülen kısım: modelin çalışması ve aday seçimi (GPU'da bitmesi beklenerek). Model yükleme ve ilk ısınma çalıştırması sayılmaz. Süre makineye bağlıdır; raporda ölçülen makine yazılır.
- **Cache:** diskte tek SQLite dosyası (`cache_path`; verilmezse yalnızca bellekte). Anahtar: model adı, `top_k`, modele giden token'lar ve maskeli yerler. Dosya git'e girmez. Colab'da üretilen dosya Mac'te de kullanılabilir. Her sonucun yanında ölçüldüğü makine (GPU adı, `mps` veya `cpu`) da saklanır; `eval_lm` makine başına sayıyı yazar, böylece farklı makinelerin süreleri fark edilmeden karışmaz.
- **Donanım:** CUDA, yoksa MPS (Mac), yoksa CPU. CUDA'da fp16, diğerlerinde fp32.
- **Görev tanımı ve isimler:** şimdilik yok. Gerekirse geçmişin başına bir mesaj olarak eklenir, ayrı kod gerekmez.
- **Test:** girdinin kurulması, geçmişin kırpılması, cache (aynı girdide modelin ikinci kez çalışmadığı ve saklanan sürenin döndüğü) sahte bir modelle, torch olmadan test edilir. Gerçek modelle olan test, torch ve model yoksa atlanır.
- **"Bitti sayılır" ölçümü:** Colab T4'te, üçüncü deneyin verisi ve dağıtımıyla (8 token, tek kayıp ve art arda 3 kayıp, 250 token geçmiş) doğru cevabın 3.000 denemeye kadar bulunduğu blok oranı hesaplanır. Deney 3'teki %97 ve %96'dan en fazla 2 puan farklıysa tamam sayılır. Geçmiş artık kelime kelime değil mesaj olarak bölündüğü için küçük fark beklenir. Model süresi de raporlanır.
- **Ölçüm (19 Aralık 2026, Colab T4):** `python -m cart.recovery.eval_lm`, deney 3'ün 450 mesajı ve aynı kayıplarla. 3.000 denemeye kadar bulunan blok oranı: tek kayıpta %96,4 (deney 3'te %96,9), art arda 3 kayıpta %96,1 (%96,2); 3 bloğun hepsinin kurtarıldığı mesaj %90,7 (%91,1). Model süresi medyanı 27-28 ms. Aynı komut ikinci kez koşunca sonuçlar cache'ten birebir aynı geldi (41 s yerine 4 s). Kod: `src/cart/recovery/lm.py`, `eval_lm.py`.

### B5. Aday arama ve digest kontrolü
- Aday kombinasyonları olasılık sırasıyla denenir, deneme sayısına üst sınır konur (başlangıç 3.000).
- Tarama süresi ölçülür ve `T_LM`'e eklenir.
- Digest tutarsa metin kabul edilir, tutmazsa `None` döner.
- **Bitti sayılır:** yanlış kabul oranı ölçülmüş ve beklenen değerle karşılaştırılmış.

**Tasarım (19 Aralık 2026, Melik):**
- **Dosya:** `src/cart/recovery/recoverer.py`. `LMRecoverer(lm, max_tries=3000, max_passes=4, try_ms=...)`, `interface.Recoverer`'ı uygular; ortak arayüz değişmez.
- **Akış:** digest'i olmayan blok denenmez, `None` döner. Bütün eksik yerler için `lm.predict` bir kez çalışır. Her blok için (blok numarası sırasıyla) kombinasyonlar en olasıdan başlayarak denenir ve `interface.packet_digest` ile kontrol edilir, blok başına en fazla 3.000 deneme. Bulunanlar yerine konur, kalanlar için model yeniden çalışır; en fazla 4 tur, bir turda hiçbiri bulunmazsa durur.
- **Süre (karar, 19 Aralık 2026):** arama süresi ölçülmez, deneme sayısı × sabit maliyet (`try_ms`) olarak hesaplanır; böylece tekrar koşunca aynı sonuç çıkar. `try_ms` Colab'da bir kez ölçülür, ölçüldüğü makine kodda yazılır. Bir bloğun `elapsed_ms` değeri çağrının başından o blok bulunana kadar birikir: geçen turların model süreleri ve aramaları, bu turun model süresi ve o bloğa kadarki aramalar. Bulunamayan blok çağrının toplam süresini alır.
- **Confidence:** kabul edilen kombinasyonun olasılığı (log olasılıklar toplamının üssü); bulunamazsa 0. B6 bunu kullanır.
- **Simülatöre bağlama:** `lm_recovery(lm)` Alperen'in deney koşucusundaki `Recovery`'yi üretir; Alperen'in dosyası değişmez.
- **Ölçüm 1, gerçek akış (Colab):** deney 2'nin mesajları B3 tokenizer'ıyla bölünür, Alperen'in paket düzeniyle (pakette 3 blok) 1 ve 2 metin paketi kaybedilir. Digest'i de kaybolan bloklar ayrı sayılır. Kurtarılan blok, bütün blokları kurtarılan mesaj ve süre raporlanır. Bu, iki paket (6 blok) kaybının ilk ölçümüdür.
- **Ölçüm 2, yanlış kabul:** digest bilerek 1 ve 2 byte'a kısaltılır. Ölçülen yanlış kabul sayısı, denenen yanlış kombinasyon sayısından hesaplanan beklenen sayıyla (`1 - (1 - 2^-8k)^n`) karşılaştırılır. Tutarsa 4 byte için hesaplanan oran raporlanır.
- **Ölçüm (19 Aralık 2026, Colab T4):** `python -m cart.recovery.eval_recover`, deney 2'nin 450 mesajı, B3 tokenizer'ı ve Alperen'in paket düzeni (pakette 3 blok), 250 token geçmiş.

  | Kayıp | Digest'i gelen bloklardan kurtarılan | Digest'i de kaybolan blok | Bütün blokları kurtarılan mesaj | `elapsed_ms` medyan / en büyük |
  |---|---|---|---|---|
  | 1 metin paketi (3 blok) | %96,7 (1.278 bloktan) | %0 | %92,9 | 30 / 255 ms |
  | 2 metin paketi (6 blok) | %94,5 (2.074 bloktan) | %20,0 | %60,2 | 34 / 520 ms |

  - 2 pakette mesajların düşük çıkmasının ana sebebi digest kaybı: digest yarım mesaj uzakta taşındığı için kısa mesajlarda iki kayıp sık sık bir bloğu ve digest'ini birlikte götürüyor. Bu A'nın tasarımını ilgilendirir (digest mesafesi), Alperen'e iletilecek.
  - Süreler `try_ms = 0,0137` ile hesaplandı; ölçülen değer 0,0091 (Colab T4 CPU; Mac'te 0,0034), yani gerçek süreler biraz daha kısa.
  - **Yanlış kabul:** 4 byte'ta 3.352 blokta 0. Formülün kontrolü için digest kısaltıldı; ilk turdaki yanlış kabuller, gerçeğin önünde sıralanan yanlış kombinasyon sayısından hesaplanan beklenen değerle karşılaştırıldı:

    | Digest | 1 paket: ölçülen / beklenen | 2 paket: ölçülen / beklenen |
    |---|---|---|
    | 2 byte | 2 / 3,3 | 11 / 10,0 |
    | 1 byte | 148 / 145,8 | 392 / 395,7 |

    Hepsi beklenen değerin 1 standart sapması içinde. Formül tuttuğu için 4 byte'ta yanlış kabul tur başına en fazla 3.000 / 2³² ≈ %0,00007, bir blok 4 tura kadar arandığı için blok başına en fazla 4 × 3.000 / 2³² ≈ %0,00028 (hesap); mesaj hash'i bunları da yakalar.
  - İlk koşuda beklenen değer, kısaltılmış aramanın kendi deneme sayısından hesaplanmıştı ve 1 byte'ta düşük çıktı (148'e karşı 93). Sebep: arama ilk yanlış kabulde durduğu için deneme sayısı kısalıyor. Hesap 4 byte'lık koşunun deneme sayısına bağlanınca düzeldi.
  - Kod: `src/cart/recovery/` (`recoverer.py`, `eval_recover.py`).

### B6. Confidence eşiği
- Hangi confidence altında LM sonucunun hiç denenmeyeceği veriyle belirlenir.
- **Bitti sayılır:** eşik, son deneyde kullanılmayan veriyle seçilmiş.

### B7. Analiz
- Grafikler: kayıp oranı, burst uzunluğu ve RTT'ye göre tamamlanma süresi ve toplam byte.
- CART'ın hangi koşulda kazandığı ve kaybettiği.
- Geçmiş uzunluğuna göre kurtarma oranı.
- **Bitti sayılır:** her grafik tek komutla yeniden üretilir.

**Tasarım (20 Aralık 2026, Melik):**
- **Kod:** `src/cart/analysis/`. Girdi: deney koşucusunun CSV'si (`cart.sim.experiment.read_csv`). Komut: `uv run --with matplotlib python -m cart.analysis.figures sonuclar.csv cikti/ [--methods ...] [--allow-fake]`. matplotlib `pyproject.toml`'a eklenmez; istatistik kodu matplotlib'siz çalışır.
- **Süre (karar, 20 Aralık 2026):** ana grafiklerde ortalama ve %95 güven aralığı (1,96 × standart sapma / √n); ayrıca seçilen koşullarda süre dağılımı (CDF), 600 ms çizgisi ve beklemeden biten mesaj oranı (`waited`). Teslim edilmeyen mesajlar süreye katılmaz, teslim oranı ayrıca yazılır.
- **Grafikler (PDF ve PNG):** (1) süre – kayıp oranı (burst'süz), (2) süre – burst uzunluğu (sabit kayıp, varsayılan %10), (3) süre – RTT, (4) mesaj başına çerçeve ve byte – kayıp oranı, (5) CDF (varsayılan %10 bağımsız ve %10 burst 3), (6) kazanç haritası: her (kayıp, burst) hücresinde CART'ın ortalama süresi eksi en iyi rakibinki, (7) geçmiş mesaj sayısına göre kurtarılan blok oranı, `camel` ve `iot` ayrı.
- **Sahte LM:** `recovery` sütunu `fake` ile başlayan satırlar alınmaz; `--allow-fake` ile alınır ve grafik başlığına "SAHTE LM" yazılır.
- **Yöntemler:** `method` sütunundaki her ad bir çizgi olur, `--methods` ile seçilir; A7 eklenirse kod değişmez.
- **Deneme verisi:** `python -m cart.analysis.demo_data` sahte LM ile CART ve 8 rakibi B2'nin `tune` mesajları üzerinde birkaç kanal ve RTT'de koşar; yalnızca grafiklerin denenmesi içindir, sonuç değildir.
- **Sonuç (20 Aralık 2026):** iki komutla 7 grafik (14 dosya) üretildi: `uv run --extra dev python -m cart.analysis.demo_data demo.csv --limit 120`, sonra `uv run --extra dev --with matplotlib python -m cart.analysis.figures demo.csv cikti/ --allow-fake`. `--allow-fake` olmadan açık hata veriyor. Sahte LM'le %10 kayıpta sıralama Alperen'in tablosuyla aynı: `rs-equal` 350, `rs-full` 355, `cart` 425, `tcp-full` 452 ms (mesajlar farklı olduğu için sayılar değil, sıra karşılaştırıldı). Bu sayılar sonuç değildir. Gerçek grafikler ana deneylerin CSV'siyle aynı komutla üretilecek.

**Ek: CART + FEC eşleştirmesi (20 Aralık 2026, Melik; ana yöntem kararından sonra):**
- Ana yöntem `cart-fec`: kalın siyah çizgi, kazanç haritası ve geçmiş grafiği onun üzerinden (`--main`, yoksa `cart`).
- Grafik 8 (`8_pairs_time_vs_loss`): üç panel, her CART + FEC yöntemi aynı yedek sayılı rakibiyle: `cart-fec`/`rs-full`, `cart-fec-2`/`rs-2`, `cart-fec-equal`/`rs-equal`. Grafik 9 (`9_pairs_gain_map`): her panelde hücre başına yöntem eksi kendi rakibi.
- Gerçek modelli veri Colab T4'te üretilir: B2 `tune` mesajları (`final`'e dokunulmaz), 8 yöntem (`cart`, üç CART + FEC, `rs-full`, `rs-2`, `rs-equal`, `tcp-full`), kanallar kayıpsız, %2, %5, %10, %20, %10 burst 3 ve 6; %10'da RTT 300 ve 900 de. Ön sonuçtur.
- **Sonuç (20 Aralık 2026, ön sonuç):** `python -m cart.analysis.colab_data` Colab T4'te 324 `tune` mesajıyla 23.328 satır üretti (69 s); veri `data/b7/onsonuc_tune.csv.gz`. 9 grafik `python -m cart.analysis.figures` ile üretildi. Ortalama süre (ms, RTT 600):

  | Kayıp | `cart` | `cart-fec` | `rs-full` | `cart-fec-2` | `rs-2` | `tcp-full` |
  |---|---|---|---|---|---|---|
  | %2 | 420 | 361 | 359 | 361 | 359 | 383 |
  | %10 | 522 | 380 | 379 | 366 | 363 | 500 |
  | %20 | 678 | **474** | 487 | **388** | 396 | 812 |
  | %10, burst 3 | 522 | 459 | **443** | 433 | **418** | 481 |
  | %10, burst 6 | 551 | 492 | **459** | 479 | **454** | 483 |

  - **DENEY_4'ün kısa mesaj sonucuyla (5. bölüm) uyumlu.** DENEY_4 de aynı `tune` mesajlarında farkın küçük olduğunu ve aralığın neredeyse hep sıfırı içerdiğini bulmuştu; uzun mesajlardaki kazanç (4. bölüm) bu kısa mesajlarda beklenmez.
  - Aynı mesajlar üzerinden eşli fark (CART + FEC eksi aynı yedek sayılı rakip, ms, %95 aralık):

    | Kanal | `cart-fec` − `rs-full` | `cart-fec-2` − `rs-2` | `cart-fec-equal` − `rs-equal` |
    |---|---|---|---|
    | %2 | +2,7 ± 0,9 | +2,7 ± 0,9 | +2,7 ± 0,9 |
    | %10 | +0,7 ± 15,4 | +2,9 ± 1,0 | +2,9 ± 1,0 |
    | %20 | −12,6 ± 22,4 | −7,4 ± 12,4 | +4,7 ± 5,8 |
    | %10, burst 3 | +16,0 ± 25,5 | +14,5 ± 20,3 | +16,0 ± 13,9 |
    | %10, burst 6 | +33,7 ± 39,2 | +24,9 ± 40,3 | +35,4 ± 38,9 |

  - Belirgin olan iki fark var: düşük kayıpta yaklaşık 3 ms (mesaj hash'inin maliyeti, DENEY_4'te de var) ve burst 3'te `cart-fec-equal`'in 16 ms gerisi. Diğerleri sıfırdan ayırt edilemiyor; yukarıdaki ortalamalardaki "%20'de önde, burst'te geride" görüntüsü buna dayanamaz. Burst ortalamalarını birkaç uzun kuyruklu mesaj (ör. 8.251 ve 3.255 ms) çekiyor; bunların çoğunda model hiç çağrılmadı, fark bir fazla çerçeve ya da yoklama bekleyişinden. Tek tohum, 324 mesaj.
  - Model gerçekten çalıştı: `cart` satırlarında 465 mesajda çağrıldı; CART + FEC'te yalnızca 52 mesajda (yedeğin yetmediği, 2-3 paket kaybı), çünkü 2-3 paketlik kısa mesajlarda bu durum seyrek.
  - Yeniden istemeden biten mesaj (%10 bağımsız): `cart-fec` %99,1, `rs-full` %97,8, `cart` %87,7, `tcp-full` %81,2.

### B8. UDP sürücüsü ve demo
- A'nın çekirdeğini gerçek socket üzerinde çalıştırır. Araya kayıp ve gecikme ekleyen bir proxy girer.
- İki agent ve kaybolan, kurtarılan, tekrar gönderilen kısımları gösteren ekran.
- **Bitti sayılır:** iki ayrı süreç, kayıplı link üzerinden mesajlaşabilir.

Bu iş, Sionna A'ya eklendiği için A'dan B'ye kaydırıldı (onaylandı).

**Tasarım (20 Aralık 2026, Melik):**
- **Ekran (karar, 20 Aralık 2026):** önce terminal, sonra tarayıcı. Bu tasarım terminal sürümünü kapsar; tarayıcı sürümü ayrı iş.
- **Üç süreç** (`src/cart/udp/`): agent A ↔ proxy ↔ agent B. Proxy her paketi Alperen'in kayıp modelleriyle (`IndependentLoss`, `GilbertElliott`) düşürür ya da RTT/2 + çerçeve süresi bekletip iletir; her paketi bir çerçeve sayar ve kendi penceresine "geçti/düştü" yazar.
- **Agent:** Alperen'in `Endpoint`'ini gerçek saatle tek bir `select` döngüsünde çalıştırır (thread yok). LM çağrısı döngüyü bekletir; gelen paketler bu sırada socket'te bekler, süre gerçek model süresidir.
- **Çalışma biçimleri:** senaryo (B2'den bir IoT konuşması; A tek, B çift numaralı mesajları, karşıdan gelen teslim edilince kendi sırasındakini gönderir) ve elle (terminale yazılan satır).
- **LM:** `--lm real` (ModernBERT, Mac'te MPS, B4 cache'iyle) ya da `--lm none` (LM kapalı, yalnızca yeniden gönderim). Sahte LM süreçler arasında kullanılamaz: hem sahte tokenizer'ın numaraları süreçten sürece değişir hem sahte LM orijinal mesajı bilmek zorundadır. Bu yüzden iki biçimde de B3'ün tokenizer'ı kullanılır.
- **Ekran:** teslim edilen mesaj yazılır, LM ile kurtarılan token'lar yeşil (ANSI, ek kütüphane yok). Altında süre, kurtarılan blok, yeniden istenen paket ve "beklemeden" bilgisi. Sürücü kurtarılan yerleri `Recover` olayından bilir; yeniden istenenleri çekirdek yalnızca sayı olarak verdiği için sayı gösterilir.
- **Portlar:** A 9001, proxy 9000 (A tarafı) ve 9002 (B tarafı), B 9003; komuttan değişir.
- **Bitti sayılır:** üç ayrı süreç başlatan bir test, bir IoT konuşmasını kayıplı link üzerinden sonuna kadar oynatır.
- **Sonuç (20 Aralık 2026):** `tests/udp/test_udp_processes.py` üç süreçle `iot-00` konuşmasının 12 mesajının hepsini %10 kayıplı linkte oynatıyor; hiçbir mesaj başarısız sayılmıyor. Senaryo bitince agent bir süre daha açık kalır ki son ACK'i kaybolan karşı taraf yeniden sorabilsin. Sınır: karşı tarafın göndermekten vazgeçtiği bir mesaj (link uzun süre kopuk) bu tarafa hiç gelmez; o durumda senaryo `--timeout` sonunda biter. Elle koşu: `iot-00` konuşmasının 12 mesajı, %10 kayıp, RTT 600 ms, `--lm none`: proxy 107 paketten 7'sini düşürdü, bütün mesajlar teslim edildi, düşen paketler yeniden istendi. Bu bir ölçüm değil, demonun çalıştığının gösterimi. **CART + FEC (20 Aralık 2026, ana yöntem kararından sonra):** agent'lar varsayılan olarak `--method cart-fec` ile çalışır; sürücü `Recover` olayında `equations` doluysa `ParityRecoverer.solve` çağırır (Alperen'in `sim/session.py`'si gibi), `--lm real` artık `ParityRecoverer` kurar. `--method cart-fec --lm none` yalnızca FEC'tir; demoda iki hal yan yana gösterilebilir. Sınır: tek kayıpta yedek eksiği kendisi hesaplar, model çağrılmaz, bu token'lar yeşil gösterilmez. Üç süreçli test iki yöntemle de koşar.
- **Mac'te model süresi (ölçüm, 20 Aralık 2026, Apple M3, MPS, fp32):** deney 2'den 150 mesaj, 8 eksik token, cache yok, başka iş çalışmazken: ortanca 189 ms (%10'luk dilim 92 ms, %90'lık 240 ms). Colab T4'te aynı iş 28 ms. Başka işle aynı anda koşan iki ölçümde ortanca 240-320 ms çıktı, bu yüzden demoda Mac'te başka ağır iş çalışmamalı. Kurtarma oranı T4'tekiyle aynı (%96,4 ve %96,1). Demoda model 600 ms'lik RTT'den yine kısa sürer, ama fark edilir. `--lm real` henüz denenmedi: bu Mac'te torch kurulu değil, bu yüzden ModernBERT'in Mac'teki süresi hâlâ ölçülmedi (`KARARLAR.md` 15. bölüm). Kod: `src/cart/udp/`.

### B8b. Demonun tarayıcı ekranı

**Tasarım (20 Aralık 2026, Melik):**
- **Kayıp (karar):** canlı ama seçilmiş. Süreçler ve model gerçekten çalışır; proxy "seçilmiş" kipte her mesajın ilk gönderiminde belirli paket numaralarını (varsayılan 1 ve 2) düşürür, yeniden gönderilenleri geçirir. Ekrandaki düğmeyle rastgele kayba (`--loss`) geçilir. Sunumda kaybın seçildiği söylenir.
- **Yerleşim (karar, taslak üzerinden):** hat görünümü ile metin odaklının karışımı, açık renk. Üstte A, paket şeridi (düşen kırmızı ✕, yedek mavi) ve B; ortada büyük metin: B'ye gelen boşluklu metin ve tamamlanmış hali (model ve yedekle bulunan kelimeler yeşil); altında etiketler: modelin ilk tahmini ile yedeğin düzelttiği kelime, hash tuttu, süre. En altta "Sonraki mesaj" düğmesi (sunucu hızı belirler), kayıp kipi düğmesi ve konuşma sayacı (yedek, model, yeniden isteme).
- **Mimari:** yeni `cart.udp.web` süreci: Python standart kütüphanesiyle HTTP sunucusu, sayfaya olayları Server-Sent Events ile iter, düğmeler POST ile gelir. Agent'lar ve proxy olaylarını bu sürece JSON datagram olarak yollar (`--viewer PORT`); "sonraki mesaj" yalnızca sırası gelen agent'a (web süreci sırayı teslim olaylarından izler; ikisine birden gitseydi, model çalışırken meşgul olan taraf komutu geç okuyup bir tıklamada iki mesaj gönderebiliyordu), kayıp kipi komutu proxy'ye gider. Ek kütüphane yok.
- **Modelin ilk tahmini:** `solve`'dan sonra sürücü aynı girdiyle `lm.predict` çağırır (B4 cache'inden gelir, model yeniden çalışmaz) ve en olası token'ı son metinle karşılaştırır; farklı olanlar "model X dedi, yedek Y'ye düzeltti" olarak gösterilir.
- **Sınır:** yedeğin tek başına çözdüğü tek kayıpta `Recover` olmadığı için boşluklu metin gösterilemez; şeritte düşen paket ve "yedek tamamladı" yazar.
- **Sonuç (20 Aralık 2026):** dört süreç (web, proxy `--mode selected`, iki agent `--lm real --step`) Mac'te `iot-03` konuşmasıyla çalıştırıldı; sayfa tarayıcıda açıldı. B'ye giden mesajlarda 2 paket düştü, model ve yedek 153-179 ms'de yeniden istemeden tamamladı; A'ya giden kısa mesajlarda aynı kayıp yeniden istemeye yol açtı (900-950 ms). Sayfa boşluklu metni, tamamlanan metni ve modelin düzeltilen tahminlerini (ör. "reading" → "meter", en fazla 3 kelime ve kalan sayısı) gösterdi; sonradan açılan sayfa konuşmanın tamamını aldı. Gösterimdir, ölçüm değildir. Not: bu koşuda bir hata yüzünden seçilmiş kipte %10 rastgele kayıp da etkindi (incelemede bulundu ve düzeltildi); süreler o yüzden kısmen rastgele kayıptan da etkilendi.
- **Komutlar:** `python -m cart.udp.web`; `python -m cart.udp.proxy --mode selected --viewer 9100 --control 9102`; `python -m cart.udp.agent B --lm real --cache lm.sqlite --script iot-03 --step --viewer 9100 --control 9103`; aynısı A için `--control 9101`; sonra `http://127.0.0.1:8080/`.

### B9. Ana deney, 2. kısım (Sionna)
- 1. kısmın betiği, mesajları, yöntemleri ve seed'leri (4. bölüm), kanal olarak `data/sionna/` listeleri. Öneri (Alperen'in ajanı): açık arazi ve şehirdeki 12 `robust` listesi, ayrıca iyi sinyal için `fast_rural_3kmh_+10dB` ve `fast_rural_50kmh_+10dB`. Liste seçimi sonuçlar görülmeden sabitlenir.
- **Bitti sayılır:** DENEY_6 yazılmış; eşli fark, yeniden isteyen mesaj ve teslim oranı raporlanmış, sinyal seviyesine göre bir grafik var. Sonuç: [DENEY_6.md](deneyler/DENEY_6.md).

### B10. B'nin rapor bölümlerinin yazılması
- A9'un iskeletine yazılır; İngilizce.
- **Bitti sayılır:** LM, veri seti, sonuçlar ve tartışma yazılmış; sayılar DENEY_5 ve DENEY_6'dan.

### B11. Demo hazırlığı
- Sunumda kullanılacak bilgisayarda gerçek modelle baştan sona deneme; bir aksilik için ekran kaydı.
- **Bitti sayılır:** demo iki kez sorunsuz oynatılmış, kayıt hazır.
- **Komut:** `.venv/bin/python -m cart.udp.demo` (dört süreci açar, model yüklenince adresi yazar, Ctrl-C hepsini kapatır; internet gerekmez).
- **Sonuç (21 Aralık 2026, Melik'in M3 Mac'i, pilde):** `iot-03`, 12 mesaj, iki tam prova: hepsi doğru teslim, ikisinde de 7'si yeniden istemeden. İlk 5 mesaj (kayıtlı prova): 276, 502, 365, 1.355 (yeniden istendi), 374 ms. Gösterimdir, ölçüm değildir.
- **Provada bulunup düzeltilenler:** (1) GPU birkaç saniye boş kalınca ilk çağrı yavaşlıyordu (ilk mesaj 970 ms); `--warm` boşta küçük bir girdi çalıştırır, tahminleri değiştirmez. (2) Sunucu 120 saniyeden uzun konuşursa bekleyen agent kapanıyordu; `--step` ile artık süre sınırı yok.
- **Demo ekranı (karar, 21 Aralık 2026, Melik):** B8b'deki tek ekranlık görünümün yerini aldı. Türkçe ve sunumun tarzında (krem zemin; koyu kutu paket, mavi yedek, kesikli çerçeve kayıp, kırmızı modelin kurtardığı). Canlı demo yalnızca sunum bilgisayarında açılır. Mesaj başına 8 adım: mesaj, paketler, gönderim, eksik metin, tahmin, düzeltme, kontrol, sonuç. Model bulamazsa "yeniden iste". Gönderim, tahmin ve yeniden isteme adımları ağır çekim animasyonludur. Agent mesajları İngilizce kalır, çünkü model İngilizce.
  - **Konuşma:** `src/cart/udp/simple_talk.json`, demo için yazılmış sade mesajlar (kurgu, deneylerde kullanılmaz). 4 mesaj: 1. düz metin, 2. içinde iki kod olan metin (kurtarılır), 3. çok kodlu metin (model bulamaz, yeniden istenir), 4. düz metin. Örnekler bunun için seçildi. Kaybolan paketler 1 ve 2.
  - **Herkese açık kopya (karar, 21 Aralık 2026, Melik):** https://cart.melik.dev, Cloudflare Workers. Model orada çalışamadığı için gerçek bir koşunun kaydını (`site/recording.json`) oynatır ve sayfada "Kayıt" yazar. Yayınlama: `python -m cart.udp.site`, sonra `site/` içinde `npx wrangler deploy`. Konuşma değişirse kayıt yenilenmeli (test bunu denetler).
  - **Ayrıntılı sayfa:** `http://127.0.0.1:8080/details`, aynı koşuyu 11 teknik adımda gösterir (denklem, arama turları, hash). Soru gelirse açılır.
  - Veriyi `src/cart/udp/explain.py` üretir: `TracingRecoverer` protokolü yalnızca izler, sonucu değiştirmez (test edildi).
- **Eski konuşma (`--script iot-03 --drop 1,2`):** 20 IoT konuşması aynı kayıpla denendi, ilk 8 mesajda en çok kurtarma `iot-03`'te (5). Sunumda kaybın ve örneğin seçildiği söylenir.

### B'nin rapor bölümleri
LM ile kurtarma, veri seti, deney sonuçları ve tartışma.

## 4. Birlikte yapılacaklar

- Paket formatı ve arayüz (kod başlamadan önce).
- Paket boyutu ve geçmiş uzunluğunun son hali (gerçek veri setiyle).
- Entegrasyon.
- Deney ayarlarının listesi.
- Raporun giriş ve sonuç bölümleri.
- **Sunum (25 dakika):** bir konsept ve gelecek fikri anlatır, kod anlatımı değildir. Önerilen sıra, anlatılacak noktalar, örnek ve olası sorular: [SUNUM.md](SUNUM.md).
- Birbirinin kodunu gözden geçirme. İkiniz de projenin tamamını anlatabilmelisiniz.

### Ana deney, 1. kısım: varsayımsal kanallar (tasarım, 20 Aralık 2026, Melik)
- **Mesajlar (karar, 20 Aralık 2026):** B2 `final` (53 konuşma, 636 mesaj; geçmişin etkisi ve kısa mesaj sonucu) ve yeni, hiç kullanılmamış uzun mesajlar (`data/b2/uzun_final.jsonl`): CAMEL, OASST ve Bitext'ten 150'şer, 100-200 kelime, ASCII, her birinin önceki en fazla 10 mesajı geçmiş olarak. `deney_2/items.json` ve B2'deki hiçbir mesaj alınmaz (test edilir). Seçim `random.Random(2026)` ile. Neden: CART + FEC'in kazancı uzun mesajda; bu iddia ayarın görmediği veriyle doğrulanmalı, DENEY_4'ün mesajları ayarda kullanıldığı için son deneyde kullanılmaz.
- **Yöntemler:** `cart`, `cart-fec`, `cart-fec-2`, `cart-fec-equal`, `rs-full`, `rs-2`, `rs-equal`, `tcp-full`; gerçek ModernBERT, `ParityRecoverer`.
- **Kanallar:** RTT 600 ms'de kayıpsız, %2, %5, %10, %20 bağımsız, %10 burst 3 ve 6; %10'da ayrıca RTT 300 ve 900 ms. 3 tohum (0, 1, 2).
- **Raporlama:** eşli fark (aynı mesaj, aynı tohum; CART + FEC eksi aynı yedek sayılı rakip) ve %95 aralık; B7'nin 9 grafiği. Rapor `docs/deneyler/DENEY_5.md`, kod, ham CSV ve grafikler `deney_5/`.
- **Kural:** bu sonuçlara bakılarak hiçbir ayar değiştirilmez.
- **2. kısım:** Sionna kayıp listeleriyle DENEY_6 (3. bölüm, B9).

### Ana deney, 2. kısım: Sionna kayıpları (tasarım, 21 Aralık 2026, Melik)
Sonuçlar görülmeden sabitlendi.
- **Aynı kalanlar:** 1. kısmın mesajları, 8 yöntemi ve 3 tohumu.
- **Kanallar (14 liste):** `robust` hattın 12 listesinin tamamı (açık arazi -8 ile +2 dB, şehir -4 ile +6 dB). İyi sinyal örneği olarak `fast_rural_3kmh_+10dB` ve `fast_rural_50kmh_+10dB`. Her liste kendi hattıyla koşulur.
- **Raporlama:** eşli fark, yeniden isteyen mesaj oranı ve teslim oranı; ana sonuç uzun mesajlar ve `cart-fec` ile `rs-full`. İki hat ayrı raporlanır, ortalanmaz.
- **Güven aralığı:** aynı kullanıcının kaybını paylaşan denemeler bağımsız değil. Bu yüzden aralık, listedeki 80 kullanıcı üzerinden de hesaplanır (cluster bootstrap); sonuç buna göre okunur.
- **Kural:** bu sonuçlara bakılarak hiçbir ayar değiştirilmez.

### Arayüz (onaylandı 17 Aralık 2026, tokenizer kısmı 18 Aralık 2026'da değişti)

Kodda: `src/cart/interface.py`. Değişiklik iki tarafın onayıyla yapılır.

```python
# B yazar, A çağırır
tokenize_message(message) -> list[tuple[int, bool]]   # (token numarası, exact mi), metin önce NFC
decode(token_ids) -> str                              # decode(tokenize_message(m) numaraları) == NFC(m)
recover(tokens, missing, history, digests) -> dict[int, Result]

# tokens:  mesajın bütün token'ları sırayla, eksik olanlar None
# missing: paket numarası -> eksik token konumları
# history: önceki doğrulanmış mesajlar, eskiden yeniye
# digests: paket numarası -> digest (digest'i de kaybolan paket yer almaz)
# Sonuç her kayıp paket için ayrıdır.
# Result: tokens (kurtarılamazsa None), elapsed_ms, confidence
# elapsed_ms: çağrının başından bu sonuca kadar geçen süre; A, çağrının süresi olarak en büyüğünü alır
```

- A, gerçek LM hazır olana kadar belirli oranda başarılı olan sahte bir `recover` kullanır.
- B, simülatör hazır olana kadar elle silinmiş paketlerle çalışır.

## 5. Sıra ve takip

İşlerin sırası, durumu ve gelişme günlüğü [IS_PLANI.md](IS_PLANI.md) dosyasındadır.

## 6. Riskler

- **Kendi veri setimizde `p` düşerse:** CART + FEC öne alınır. Paketleri küçültmek tek başına çözüm değildir: `p` artar ama mesaj daha çok pakete bölündüğü için daha çok paket kaybolur ([DENEY_2.md](deneyler/DENEY_2.md)). A, baseline'ları bitirdikten sonra B'ye destek olur.
- **İlk mesajlarda geçmiş yok:** CART zayıf başlar. Çözüm adayları A7 ve B4'te.
- **FEC, CART'ı geçerse:** hesaplara göre %1-2 kayıpta zaten daha hızlı. Bu da geçerli bir sonuçtur; rapor hangi koşulda hangisinin iyi olduğunu anlatır.
- **GPU yoksa:** model yavaşlar ve avantaj küçülür. Demo bilgisayarında süre erkenden ölçülmeli.
- **Takvim sıkışırsa kesme sırası:** önce uyarlamalı akış, sonra confidence eşiği (B6), sonra UDP (demo simülatörle gösterilir). Sunum, Sionna ve IEEE LaTeX formatında rapor kesilmez.

## 7. Açık sorular

[IS_PLANI.md](IS_PLANI.md) dosyasında.
