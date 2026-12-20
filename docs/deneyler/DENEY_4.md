# CART: Dördüncü Deney Sonuçları (A7, CART + FEC)

Tarih: 20 Aralık 2026. Ortam: MacBook (M1 Pro, 16 GB), model MPS üzerinde. Önceki deneyler: [1](DENEY_1.md), [2](DENEY_2.md), [3](DENEY_3.md). Kararlar: [KARARLAR.md](../KARARLAR.md), 11. bölüm.

> **Bu sonuçlar yön gösterir, rapora doğrudan girmemeli.** Model gerçektir (ModernBERT large), kanal simülasyondur. Kurallar da aynı mesajlarla seçildi; son sayılar B2'nin `final` bölümü ve Sionna kayıplarıyla ölçülecek.

## 1. Kısa sonuç

1. **LM, FEC'in üstünde işe yarıyor.** Uzun mesajlarda ve %10 veya üstü kayıpta, aynı sayıda yedek paketle CART + FEC daha hızlı: %10 kayıpta 535 yerine 505 ms, %20 kayıpta 829 yerine 680 ms.
2. **Digest'e gerek kalmıyor.** Doğru tahmini, gelen yedek paket ayırt ediyor. Digest'li CART, %20'ye kadar bağımsız kayıpta ve %10 burst'te FEC'ten yavaş; çok ağır kayıpta 1 yedekli FEC'i yakalıyor (8. bölüm).
3. **Bir yedek paket daha göndermek, LM'den daha çok kazandırıyor.** %10 kayıpta 1 yedek + LM 505 ms, LM'siz 2 yedek 465 ms. LM'in getirisi, aynı sonuca daha az çerçeveyle yaklaşmak.
4. **Kısa mesajda, konuşmanın başında ve %5 veya altı kayıpta belirgin kazanç yok.** CART + FEC orada FEC'ten birkaç ms, ilk mesajlarda 9-18 ms yavaş.

## 2. Nasıl çalışıyor?

Mesaj 4 pakete bölünsün, 1 de yedek gitsin. İki paket kaybolursa FEC tek başına yetmez. Ama gelen yedek, her sırada kaybolan iki token arasında bir denklem verir: birini bilen ötekini hesaplar. LM ilk token için "akşam" derse denklem ikinciyi verir, örneğin "toplantı". İkisi de metne uyuyorsa tahmin büyük ihtimalle doğrudur; yanlış tahminde ikinci token anlamsız çıkar. Bütün mesaj en sonda 8 B'lık hash ile doğrulanır.

- Aynı denklemdeki token'lar metinde birbirinden uzak seçilir. Yan yana olduklarında, 2 kayıp ve 1 yedekle kısa CAMEL mesajlarının %57'si, uzakta %72'si kurtarıldı (prototip ölçümü).
- Ek yük yalnızca 8 B mesaj hash'i. Kod: `src/cart/baselines/hybrid.py` ve `solver.py`.

## 3. Yöntem

- **Mesajlar:** ikinci deneyin 450 mesajı (uzun); B2'nin `tune` bölümünden CAMEL 240 ve IoT 84 mesaj (çoğu 1-3 paket).
- **Link:** 85 B çerçeve, 26 kbps, RTT 600 ms. Aynı mesajda bütün yöntemler aynı kaybı görür.
- **Süre:** model süresi bu Mac'te ölçüldü (bir çalıştırma yaklaşık 130 ms; Colab T4'te 28 ms). Aramanın süresi, ölçülen birim maliyetten hesaplanır.
- **Karşılaştırma:** her CART + FEC yöntemi, aynı yedek sayısını kullanan FEC ile eşlenir. Köşeli parantez, farkın %95 güven aralığıdır (bootstrap).

## 4. Uzun mesajlar

Ortalama tamamlanma süresi (ms):

| Kayıp | CART (digest'li) | TCP tarzı | FEC (yaklaşık 1 yedek) | CART + FEC | FEC, 2 yedek | CART + FEC, 2 yedek | FEC, CART kadar çerçeve | CART + FEC, aynı çerçeve |
|---|---|---|---|---|---|---|---|---|
| %2 | 545 | 492 | **434** | 437 | **431** | 435 | **431** | 435 |
| %5 | 592 | 605 | 454 | **452** | **437** | 439 | **436** | 439 |
| %10 | 661 | 790 | 535 | **505** | 465 | **458** | **448** | 451 |
| %20 | 906 | 1172 | 829 | **680** | 621 | **535** | 496 | **482** |
| %10, ortalama burst 3 | 691 | 713 | 640 | **615** | 591 | **575** | 537 | **528** |
| Çerçeve / byte, %10 kayıpta | 10,5 / 599 | 7,4 / 444 | 7,5 / 493 | 7,5 / 492 | 8,2 / 567 | 8,3 / 561 | 10,1 / 729 | 10,1 / 706 |

CART + FEC eksi FEC (ms, eksi değer CART + FEC lehine):

| Kayıp | Yaklaşık 1 yedek | 2 yedek | CART kadar çerçeve |
|---|---|---|---|
| %2 | +3 [+2, +4] | +3 [+2, +4] | +3 [+2, +4] |
| %5 | -2 [-7, +2] | +2 [0, +4] | +3 [+2, +4] |
| %10 | **-31 [-46, -17]** | -7 [-17, 0] | +3 [+1, +5] |
| %20 | **-150 [-193, -110]** | **-87 [-113, -61]** | **-14 [-27, -3]** |
| %10, burst 3 | **-25 [-43, -7]** | -17 [-39, +2] | -9 [-23, +4] |

Kalın olmayan farklarda aralık sıfıra değiyor ya da CART + FEC geride. Yeniden isteme bekleyen mesaj oranı %10 kayıpta %11,1'den %4,9'a, %20 kayıpta %34,0'dan %16,7'ye indi (1 yedek).

## 5. Kısa mesajlar ve konuşmanın başı

- **B2, CAMEL ve IoT:** fark çoğu kanalda +2 ile +3 ms, yani hash'in bedeli. Daha büyük farklarda (-13 ile +24 ms) aralık neredeyse hep sıfırı içeriyor. Tek istisna CAMEL'de burst ve CART kadar çerçeve: +21 ms [+6, +44]. Bu mesajlar 2-3 paket tuttuğu için iki kayıp, metnin çoğunu götürüyor.
- **IoT mesajlarında digest'li CART en kötü yöntem:** %10 kayıpta 742 ms, TCP tarzı 535 ms, FEC 394 ms. Token'ların yaklaşık dörtte biri exact ve bunlar LM ile kurtarılamıyor.
- **Her konuşmanın ilk 3 mesajı** (81 mesaj, 10 farklı kayıp örneği):

| Kayıp | CART | FEC | CART + FEC | CART + FEC eksi FEC | Byte: CART / FEC / CART + FEC |
|---|---|---|---|---|---|
| %10 | 550 | **383** | 392 | +9 [+5, +15] | 261 / 225 / 230 |
| %20 | 787 | **464** | 479 | +15 [+1, +31] | 293 / 247 / 249 |
| %10, burst 3 | 531 | **429** | 448 | +18 [+9, +29] | 264 / 233 / 238 |

Yani ilk mesajlarda en iyisi yalnızca FEC.

## 6. Model ne zaman denenmeli?

"Tahmin edilecek pay", yedeklerin karşılayamadığı paketlerin mesajdaki oranıdır. 4 paketlik mesajda 2 kayıp ve 1 yedek varsa pay 1/4'tür.

| Pay | Deneme | Başarı | Ortalama süre |
|---|---|---|---|
| %30'a kadar | 277 | %99 | 264 ms |
| %30-40 | 66 | %91 | 678 ms |
| %40-50 | 35 | %43 | 1.619 ms |
| %50'den fazla | 37 | %5 | 1.720 ms |

Bu yüzden pay %40'ı geçerse model denenmez, paket hemen istenir. Kural konmadan önce burst'te CART + FEC, FEC'ten 29 ms yavaştı; kuraldan ve arama kısaltıldıktan sonra 25 ms hızlı.

## 7. Tam 1, 2 ve 3 paket kaybolursa

Melik'in sorusu: "2 kayıpta XOR çalışmaz, o zaman ilk CART neden geride?" Her mesajın ilk gönderiminden tam bu kadar paket düşürüldü; tekrar gönderilenler ve kontrol paketleri kaybolmadı. XOR ve CART + FEC 1 yedek gönderiyor. Her yöntemde en az 5 paket tutan aynı 417 uzun mesaj.

Yeniden istemeden tamamlanan mesaj (parantezde ortalama süre):

| Kaybolan paket | İlk CART (9,2 paket) | XOR, 1 yedek (6,1 paket) | CART + FEC, 1 yedek (6,2 paket) |
|---|---|---|---|
| 0 | %100 (517 ms) | %100 (433 ms) | %100 (435 ms) |
| 1 | %94 (665 ms) | **%100 (454 ms)** | **%100 (456 ms)** |
| 2 | **%74** (837 ms) | **%0** (1.104 ms) | %68 (**821 ms**) |
| 3 | **%42** (1.046 ms) | %0 (1.123 ms) | %28 (1.070 ms) |

- 2 ve 3 kayıpta ilk CART, XOR'u geçiyor. Yine de %10 kayıpta ortalaması geride, çünkü 6 paketlik mesajların yaklaşık %89'unda 0 veya 1 paket kaybolur (hesap) ve orada XOR daha hızlı. İlk CART ayrıca daha çok paket gönderdiği için daha çok kayıp görür.
- CART + FEC 2 kayıpta %68'de kalıyor, çünkü mesajların yaklaşık üçte birinde kaybolan iki paketten biri yedeğin kendisi (hesap). Yedek geldiyse model neredeyse her seferinde buluyor.
- XOR'un küçük paketli hali (digest bütçesi) %10 kayıpta 665 ms, ilk CART 661 ms; %20'de 1.058 ve 906 ms. Dolu çerçeveli XOR, dolu çerçeveli Reed-Solomon ile aynı: çoğu mesajda tek yedek var.

## 8. Çok yüksek kayıpta ilk CART tek başına yeter mi?

450 uzun mesaj. Ortalama süre (ms), parantezde yeniden isteyip bekleyen mesaj oranı:

| Kayıp | İlk CART | FEC (yaklaşık 1 yedek) | FEC, CART kadar çerçeve | CART + FEC (yaklaşık 1 yedek) | İlk CART eksi FEC, 1 yedek |
|---|---|---|---|---|---|
| %20 | 906 (%28) | 829 (%34) | **496** (%4) | 680 (%17) | +77 [+17, +137] |
| %30 | 1.311 (%47) | 1.281 (%57) | **635** (%12) | 1.030 (%32) | +30 [-69, +127] |
| %40 | 2.117 (%70) | 2.221 (%75) | **1.043** (%27) | 1.660 (%49) | -106 [-278, +76] |
| %20, burst 3 | 907 (%23) | 950 (%35) | **648** (%14) | 862 (%24) | -43 [-125, +31] |
| %30, burst 3 | 1.273 (%37) | 1.427 (%49) | **870** (%24) | 1.236 (%36) | **-153 [-260, -42]** |

- İlk CART, 1 yedekli FEC'i yalnızca %30 burst'te belirgin geçiyor. %30 ve %40 bağımsız kayıpta ve %20 burst'te fark belirsiz.
- Aynı sayıda çerçeve kullanan FEC her satırda ilk CART'tan çok daha hızlı. CART + FEC de ortalamada her satırda ilk CART'ın önünde; %30 burst'te aradaki fark küçük.
- %40 kayıpta bazı mesajlar hiç teslim edilemedi (ilk CART 1, FEC 5, CART + FEC 5); ortalamaya girmiyorlar.

## 9. Sınırlar

- Pay sınırı (%40) ve seçenek sayısı (300) bu deneyin mesajlarıyla seçildi; sonuçlar biraz iyimser olabilir.
- Kazanç yalnızca ikinci deneyin uzun mesajlarında görüldü; B2'de uzun mesaj az olduğu için orada ayrıca doğrulanamadı.
- Hiç yedek paket gelmediyse denklem de yoktur; LM denenmez.
- %20 bağımsız kayıp bir zorlama testidir. Gerçekçi oran Sionna ile belirlenecek (A6).

## 10. Dosyalar

`deney_4/1_cart_fec.py` (karşılaştırma, çıktısı `sonuc_1.txt`, mesaj başına satırlar `satirlar.csv.gz`), `deney_4/2_ne_zaman_denenmeli.py` (6. bölüm, çıktısı `sonuc_2.txt`), `deney_4/3_kayip_sayisi.py` (7. bölüm, çıktısı `sonuc_3.txt`), `deney_4/4_ornek.py` (tek mesajlık örnek, çıktısı `sonuc_4.txt`), `deney_4/5_yuksek_kayip.py` (8. bölüm, çıktısı `sonuc_5.txt`).
