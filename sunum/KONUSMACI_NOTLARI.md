# CART sunumu: konuşmacı notları

Bu dosyayı `kaynak/build.js` üretir; metni değiştirmek için `kaynak/notlar.js` düzenlenir. Toplam süre 25 dakika.

## 1. Kapak

**Konuşan:** Alperen · **Süre:** 0:20

**Amaç:** Kendimizi ve konuyu tanıtmak.

- CART, AI agent'lar arasındaki metin mesajları için bir transport protokolü.
- Şekil, konuşmanın özeti: uydu üzerinden giden paketlerden biri kayboluyor (kesikli kutu), alıcı onu yeniden istemeden yerine koyuyor (kırmızı).
- Tanıtım cümlesinde "simülasyonda denenen bir protokol" deyin; gerçek uyduda denemedik.

**Geçiş:** Önce konuşmanın sırasına kısaca bakalım.

**Kaynak:** README.md

## 2. İçerik

**Konuşan:** Alperen · **Süre:** 0:25

**Amaç:** Sırayı göstermek. Maddeleri tek tek okumayın.

- Hikâye tek cümlede: bir dert var, bir fikrimiz var, ilk deneme yetmedi, değiştirdik, ölçtük ve sınırlarını gördük.
- Ortada canlı demo olacağını söyleyin.

**Geçiş:** Dertten başlayalım: bir paket kaybolursa ne olur?

**Kaynak:** docs/SUNUM.md, 2. bölüm

## 3. Bir paket kaybolursa?

**Konuşan:** Alperen · **Süre:** 1:55

**Amaç:** Yeniden istemenin uyduda neden pahalı olduğunu göstermek.

- Senaryo: uzak bir ölçüm istasyonundaki agent (A), merkezdeki agent'la (B) sabit yörüngedeki (GEO) bir uydu üzerinden konuşuyor.
- Üstteki çizelge: 4 paketlik mesaj, kayıp yok, 572 ms'de tamam.
- Alttaki: ikinci paket kayboluyor. B bunu fark edip NACK ("şunu tekrar yolla") gönderiyor, paket yeniden geliyor: 1.252 ms. Aradaki 680 ms'nin 600'ü gidiş-dönüş, kalanı çerçevelerin sırası ve süresi.
- 600 ms bütün uydular için geçerli değil: GEO senaryomuzun RTT varsayımı. Alçak yörüngede çok daha kısadır. Ağa erişim süresi de dahil değil; gerçek bir GEO NB-IoT ağında uçtan uca 9-15 s ölçülmüş (arXiv 2609.06280).

**Sayılar:** RTT 600 ms (varsayım). Kayıpsız 572 ms, bir kayıpla 1.252 ms (simülatör, 10 kbps, tek örnek).

**Geçiş:** Peki alıcı, kaybolanı istemeden önce kendi bildiğine bakabilir mi?

**Kaynak:** docs/KARARLAR.md 8. bölüm; sunum/kaynak/ornek.txt

## 4. Bağlam zaten biliniyorsa?

**Konuşan:** Alperen · **Süre:** 1:00

**Amaç:** Temel fikri tek görselle vermek.

- Bugünkü ağ için her mesaj anlamsız byte'lardır. Oysa iki agent aynı konuşmanın içinde: önceki mesajlar ikisinde de var.
- Ortadaki kırmızı alan bu ortak geçmiş. Bir paket kaybolunca alıcı önce buraya bakıyor.
- Ayrıntı isteyen olursa: geçmişe yalnızca doğrulanmış mesajlar girer, model en fazla 250 token geçmiş kullanır.

**Geçiş:** Bunu gerçek bir mesajda görelim.

**Kaynak:** docs/SUNUM.md 1. bölüm; src/cart/recovery/lm.py

## 5. Eksik olanı tamamlamak

**Konuşan:** Alperen · **Süre:** 1:45

**Amaç:** Fikri somut örnekle göstermek ve doğrulamanın neden şart olduğunu hissettirmek.

- Cümlenin Türkçesi: "Düşüş altı saatte yaklaşık 3,2 hPa ve bölgesel modelde gördüğünüzle uyuşuyor."
- 137 token'lık bir hava istasyonu mesajının bir cümlesi. 4 veri paketinden 2'si kayboldu; bu cümlede 11 parça eksik.
- Modelin ilk tahmini 11 parçanın 9'unu biliyor. Ama "drop" yerine "pressure", "about" yerine "down" diyor. Cümle akıcı, anlamlı ve yanlış.
- Sağdaki metin, doğrulamadan geçen metin. Farkı yaratan modelin zekâsı değil, kontrol.
- Dürüst olun: kayıpları biz seçtik, konuşma da bizim kurgu veri setimizden (LLM ile yazıldı).

**Sayılar:** Mesajın tamamında 69 eksik token, ilk tahminde 52'si doğru.

**Geçiş:** Boşluklar cümleye dağılmış durumda. Bu tesadüf değil, bilerek yapıyoruz.

**Kaynak:** data/b2/iot.jsonl, ilk konuşma, 3. mesaj; sunum/kaynak/ornek.txt

## 6. Komşu kelimeler ayrı pakette

**Konuşan:** Alperen · **Süre:** 1:10

**Amaç:** Interleaving'in ne işe yaradığını göstermek: modele her boşluğun iki yanında kelime bırakmak.

- İki yanda da aynı cümle var ve 2. paket kayıp. Kelimelerin altındaki rakam, kelimenin gittiği paket.
- Solda kelimeler sırayla paketlenmiş: beş komşu kelime birden gidiyor, ortada uzun bir delik kalıyor. Sağda komşular farklı paketlerde: yine beş kelime eksik ama her birinin yanında gelen kelimeler var.
- Ön deneyde (ilk tasarım, 8 kelimelik paket, FEC yok) bir paket kaybolunca sırayla gönderilen paketlerin %8'i, dağıtılanların %78'i kurtarıldı. Bu CART + FEC'in sonucu değil.
- Önceki slayttaki mesajda aynı iki paketi düşürüp modelin ilk tahminini saydık: sırayla 72 eksik token'ın 11'i, dağıtarak 69'un 52'si doğru. Bu tek mesaj, bir gösterim.
- Dürüst olun: sıralı halin bu kadar düşük çıkmasında modelin yan yana boşlukları birbirinden bağımsız tahmin etmesinin de payı var. Başka tür bir modelde fark daha küçük olabilir.
- Interleaving bizim buluşumuz değil, bilinen bir yöntem. Genelde art arda hataları yaymak için kullanılır; biz modele bağlam bırakmak için kullanıyoruz.
- Sorulursa: çizim kelimelerle basitleştirildi, sistem token dağıtıyor. Şimdiki sistemde tek kaybı zaten FEC çözer; model daha fazlası kaybolunca çalışır.

**Sayılar:** Ön deney, kurtarılan paket: 1 kayıpta %8 ve %78; art arda 3 kayıpta %2 ve %77 (geniş adımlı sıra). Tek mesaj, 2 paket kayıp: 11/72 ve 52/69; altı paket çiftinin toplamında 63/411 ve 279/411.

**Geçiş:** Peki sistem doğru metni yanlış ama akıcı olandan nasıl ayırıyor?

**Kaynak:** docs/deneyler/DENEY_2.md 4. bölüm; report/sections/protocol.tex; sunum/kaynak/dagitim.txt

## 7. Üç aşamalı kurtarma

**Konuşan:** Alperen · **Süre:** 1:35

**Amaç:** Bütün sistemi tek şemada göstermek.

- Soldan sağa gidin. 1: Kayıp, gelen yedekten fazla değilse FEC eksik paketi kesin hesaplar. Kayıp hiç yoksa mesaj doğrudan hash'e gider.
- 2: Yedek yetmezse model denenir, ama şartları var: en az bir yedek gelmiş olmalı, yedeğin karşılayamadığı pay veri paketlerinin %40'ını geçmemeli, hash'in 64 bitinin en az 48'i kontrol edilebilmeli.
- 3: Şart yoksa ya da tutan aday bulunmazsa paket yeniden istenir (NACK). Yalnızca yedeğin karşılayamadığı kadar paket istenir.
- Alttaki siyah bant en önemli parça: hangi yoldan gelirse gelsin, metin hash tutmadan teslim edilmez.
- Tamamlanmış mesajın hash'i tutmazsa önce modelin doldurdukları, sonra hepsi istenir; üçüncü uyuşmazlıkta mesaj başarısız sayılır.

**Geçiş:** Aşamalara tek tek bakalım. İlki, kesin olan.

**Kaynak:** src/cart/core/receiver.py (_progress, recover_first); src/cart/baselines/hybrid.py (recoverable, verified)

## 8. Önce deterministik kurtarma

**Konuşan:** Alperen · **Süre:** 1:05

**Amaç:** FEC'i ve modelin nerede devreye girdiğini anlatmak.

- FEC: önceden gönderilen yedek. Kullandığımız kod Reed-Solomon; yedek sayısı mesaja göre değişir, en az 1'dir. Bu mesajda 4 veri, 1 yedek.
- Bir veri paketi kaybolursa kalan dördü eksiği kesin hesaplar. Tahmin yok, model çalışmaz.
- İki veri paketi kaybolursa tek yedek yetmez, açık 1 pakettir. Model FEC'in yerine geçmez, bu açığı kapatmaya çalışır.
- Genel kural: kayıp paket sayısı gelen yedek sayısını geçmiyorsa FEC yeter.

**Geçiş:** İki kayıpta yedek boşa gitmiyor: modelin tahminini sınamaya yarıyor.

**Kaynak:** src/cart/baselines/erasure.py; hybrid.py; plain.py (digest_budget)

## 9. Tahmin et. Doğrula.

**Konuşan:** Alperen · **Süre:** 1:50

**Amaç:** "s → 15" örneğiyle tahmin, denklem ve hash'i ayırmak.

- Aynı mesajda "15 m/s"nin s'si ile "15:00"ın 15'i kayboldu. İkisi farklı paketlerde ama aynı sırada, bu yüzden yedek paket aralarında bir denklem kuruyor: birini bilen ötekini hesaplar.
- Model s için %99 veriyor. s'yi denkleme koyunca 15 çıkıyor. h koyunca "ople", sec koyunca "iff" çıkıyor: anlamsız, modelin olası bulmadığı parçalar. Bu adaylar geriye düşüyor.
- Model 15'i tek başına bilemezdi: 16'ya %35, 15'e %33 veriyordu.
- Son söz hash'te: göndericinin eklediği 8 byte'lık BLAKE2b özeti bütün mesajla karşılaştırılıyor. Tutarsa teslim, tutmazsa sıradaki aday; aday biterse NACK.
- Hash yanlış tahmini yakalar. Kimlik doğrulama ya da şifreleme değildir, saldırgana karşı korumaz. Yanlış metnin geçme olasılığı sıfır değil, kurtarma başına en fazla yaklaşık 4 × 10⁻¹¹ (hash rastgele davranıyorsa).

**Geçiş:** Bu tasarıma ilk denemede ulaşmadık. (Söz Melik'te.)

**Kaynak:** src/cart/baselines/solver.py; report/sections/protocol.tex (Verification); sunum/kaynak/ornek.txt

## 10. İlk yaklaşım yetmedi.

**Konuşan:** Melik · **Süre:** 2:35

**Amaç:** Araştırma sürecini göstermek: hipotez, deney, değişiklik.

- İlk CART'ta yedek paket yoktu. Metin küçük bloklara bölünüyor, her blok için 4 byte'lık digest başka bir pakette gidiyordu. Model kaybolan bloğu tahmin ediyor, digest doğruluyordu.
- Beklentimiz FEC'i geçmesiydi. Geçemedi: %10 kayıpta 632 ms, FEC 547 ms.
- Neden: digest'ler ve iki kez gönderilen exact alanlar yer tutuyor, mesaj başına 9,6 çerçeve gidiyor; FEC'te 6,4. Üstelik çoğu mesajda 0 ya da 1 paket kayboluyor ve orada tek yedek kesin çözüyor.
- Modeli atmadık, yerini değiştirdik: önce FEC, yetmezse model. Tahmini digest yerine yedek paket sınıyor. Sonuç 498 ms, çerçeve sayısı FEC ile aynı.
- Kararı ön deneyde (DENEY_4) verdik; buradaki sayılar daha önce hiç kullanılmamış mesajlarla yapılan ana deneyden (DENEY_5).

**Sayılar:** Uzun mesaj, %10 bağımsız kayıp, 26 kbps, RTT 600 ms: yalnız yeniden isteme 779, ilk CART 632, FEC 547, CART + FEC 498 ms. CART + FEC eksi FEC: −49 ± 12 ms (%95 aralık).

**Geçiş:** Şimdi sistemi çalışırken görelim.

**Kaynak:** docs/deneyler/DENEY_4.md 4. ve 7. bölüm; DENEY_5.md 3. bölüm; deney_5/satirlar.csv.gz

## 11. Sistem çalışırken.

**Konuşan:** Melik · **Süre:** 4:00

**Amaç:** Canlı demo.

- Sunumdan önce hazır olsun: .venv/bin/python -m cart.udp.demo, sonra http://127.0.0.1:8080/ . Model yüklenince adres terminalde yazar, internet gerekmez.
- "Sonraki mesaj" düğmesiyle ilerleyin. Her mesajda üç şeyi gösterin: hangi paket kayboldu, boşluklu metin, tamamlanan metin ve modelin düzeltilen tahminleri.
- 4. mesaj provada yeniden istendi (1.355 ms). Bunu gizlemeyin, üçüncü aşamayı gösteriyor.
- Söyleyin: konuşma ve kayıplar seçilmiştir, kanal bu bilgisayarda taklit ediliyor. Bu bir gösterim, ölçüm değil.
- YEDEK: demo açılmazsa ekran kaydını oynatın. Kayıt depoda değil, Melik'te; sunumdan önce masaüstüne koyun.

**Geçiş:** Bir gösterim kanıt değildir. Nasıl ölçtüğümüze bakalım.

**Kaynak:** docs/GOREV_DAGILIMI.md B11; src/cart/udp/demo.py

## 12. Nasıl test ettik?

**Konuşan:** Melik · **Süre:** 1:15

**Amaç:** Deney düzenini ve simülasyon olduğunu açıkça söylemek.

- Hiçbir şey gerçek uyduda ölçülmedi. Sionna ve OpenNTN, 3GPP TR 38.811 modeliyle her çerçeveyi radyo sinyali olarak gönderip çözüyor; çözülemeyen çerçeve kayıp sayılıyor.
- Çıkan kayıp listesini protokol simülatörü okuyor. Şekildeki dizi, şehir 0 dB listesinin gerçek bir parçası. Bütün yöntemler aynı kayıpları görüyor.
- 14 kanal koşulu: 10 kbps hattın 12 listesi (açık arazi ve şehir), 26 kbps hattın 2 listesi. Liste seçimi ve ayarlar sonuçlar görülmeden sabitlendi.
- Ölçtüğümüz: göndericinin mesajı yollamaya başlamasından alıcının mesajı eksiksiz teslim etmesine kadar geçen süre. Modelin süresi gerçek bir GPU'da (T4) ölçüldü ve bu süreye dahil.

**Sayılar:** 8 yöntem × 1.086 mesaj × 14 koşul × 3 tekrar = 364.896 satır.

**Geçiş:** Uzun mesajlarda ne gördük?

**Kaynak:** docs/deneyler/DENEY_6.md 2. bölüm; DENEY_7.md 2. bölüm; data/sionna/robust_urban-nlos_3kmh_+0dB.txt

## 13. Uzun mesajlarda avantaj

**Konuşan:** Melik · **Süre:** 1:45

**Amaç:** Ana bulguyu doğru okutmak.

- 9/14: uzun mesajlarda, 14 kanal koşulunun 9'unda CART + FEC, aynı sayıda yedek gönderen FEC'ten anlamlı ölçüde hızlı. Anlamlı demek, eşli farkın %95 güven aralığı sıfırı içermiyor demek. Kalan 5'inde fark belirsiz; anlamlı ölçüde geride kaldığı koşul yok.
- Bu bir başarı oranı değil, "%64 daha hızlı" demek de değil. Koşullar birbirinden bağımsız da değil (aynı mesajlar), 14 ayrı deney gibi okunmamalı.
- Sağdaki grafik yalnız şehir koşulları; kazancın en tutarlı olduğu yer. −4 dB'de 1.972 yerine 1.622 ms. Sinyal iyileştikçe fark kapanıyor.
- Açık arazide 6 koşulun 3'ünde anlamlı. Orada kayıplar üst üste geliyor ve mesajın çoğu birden gidiyor.

**Sayılar:** Eşli fark, şehir: −351 [−436, −269], −156 [−195, −119], −75 [−96, −56], −35 [−46, −23], −11 [−18, −4], −1 [−6, +4] ms. Diğer anlamlılar: açık arazi −4 dB −130, −2 dB −98, +2 dB −10; 26 kbps, 50 km/sa −30 ms.

**Geçiş:** Her yerde böyle değil; bunu biz söyleyelim.

**Kaynak:** docs/deneyler/DENEY_6.md 3. ve 6. bölüm; deney_6/satirlar.csv.gz

## 14. Her koşulda değil.

**Konuşan:** Melik · **Süre:** 1:00

**Amaç:** Sınırları saklamadan söylemek.

- Kısa mesajda 14 koşulun hiçbirinde anlamlı süre kazancı yok, 3'ünde 4-44 ms geride.
- Sinyal iyiyse yedek zaten yetiyor. Çok kötüyse (açık arazi −6 ve −8 dB) model de yetmiyor: mesajların %15'i ve %43'ü hiç ulaşmıyor.
- En önemli itiraz: "Neden bir yedek daha göndermiyorsunuz?" Yer varsa daha iyisi o. Modelsiz 2 yedek, 1 yedekli CART + FEC'ten 14 koşulun 8'inde hızlı, 6'sında fark belirsiz. Bizimki, fazladan paket gönderilemediğinde anlamlı.
- Modelin bedeli var: T4'te kurtarma başına ortalama 176 ms (şehir, 0 dB). Yavaş makinede kazanç küçülür.

**Geçiş:** Peki bu koşullar nerede bir araya gelebilir? (Söz Alperen'de.)

**Kaynak:** docs/deneyler/DENEY_6.md 1., 3., 4. ve 5. bölüm

## 15. Nerede işe yarayabilir?

**Konuşan:** Alperen · **Süre:** 1:10

**Amaç:** Sınırlardan sonra, fikrin uygun olabileceği yerleri göstermek. Bunlar senaryo; hiçbirinde deneme yapmadık.

- Ölçüm istasyonu: istasyondaki agent merkezdeki agent'a ölçüm ve durum raporu yolluyor. Yerinde kimse yok, tek bağlantı uydu.
- Gemi: gemideki agent kıyıdaki ofise konum, hava ve arıza bilgisi yolluyor. Açık denizde karasal ağ yok.
- Afet bölgesi: ekibin agent'ı koordinasyon merkezine durum ve ihtiyaç raporu yolluyor. Yerdeki ağ çökmüşse geriye uydu kalıyor.
- Üçünde de yeniden istemek uyduya gidip dönmek demek; GEO varsayımımızda en az 600 ms.
- Sağdaki blok ortak nokta: modeli alıcı çalıştırıyor. Uzaktaki cihaz yalnızca gönderir, güçlü bilgisayar tamamlar. Ters yön, yani merkezden cihaza, zor.
- Alttaki dört koşul birlikte gerekiyor. Biri eksikse kazanç azalıyor ya da kayboluyor; örneğin kısa mesajda süre kazancı görmedik.
- Veri setimizdeki istasyon konuşmaları kurgu; gerçek bir istasyondan alınmadı.

**Geçiş:** Bugün için bu kadar. Peki bu fikir ileride nereye gidebilir?

**Kaynak:** docs/SUNUM.md 5. bölüm; docs/KARARLAR.md 8. bölüm

## 16. Bağlamın farkında olan ağlar

**Konuşan:** Alperen · **Süre:** 1:50

**Amaç:** Konsepti geleceğe taşımak. Bunların hiçbiri yapılmadı; bunu açıkça söyleyin.

- Bugün elimizde olan soldaki kırmızı kutu: simülasyonda ölçülmüş bir protokol ve UDP demosu.
- 1. Bağlam destekli protokoller: agent'lar çoğaldıkça iki uçta da aynı konuşmayı bilen modeller olacak. Ağ bilinen şeyi yeniden taşımayabilir.
- 2. Adaptif yedeklilik: hat iyiyse az, kötüyse çok yedek. Gönderici, alıcının neyi tahmin edebileceğini kendi modeliyle kestirip yedeği zor kısımlara ayırabilir. Az önceki "bir yedek daha" bulgusu bunu destekliyor.
- 3. Geri kanalsız iletim: tek yönlü yayında yeniden istemek mümkün değil. Orada model süre kazandırmaz, mesajı kurtarır.
- "İlk biziz" demeyin. Parçaları literatürde var (en yakını SyncSC); kısa taramamızda bu birleşimi yapan bir transport protokolü bulamadık.

**Geçiş:** Kapanış cümlesi: "Ağ, uçların zaten bildiğini bilirse, kaybolan her şeyi yeniden istemek zorunda kalmaz."

**Kaynak:** docs/SUNUM.md 6. bölüm; docs/KARARLAR.md 13. bölüm

## 17. Teşekkürler.

**Konuşan:** Alperen ve Melik · **Süre:** 0:20

**Amaç:** Kapatıp soruları almak.

- Kapaktaki şekil tamamlandı: kaybolan paket yerinde.
- Olası soruların cevapları docs/SUNUM.md 7. bölümde. Deney ve demo soruları Melik'e, protokol soruları Alperen'e.

**Geçiş:** Sorular.

**Kaynak:** docs/SUNUM.md 7. bölüm
