# CART: Sunum ve Rapor Notları

Sunumda (25 dakika, Türkçe) ve raporda anlatılacak noktalar, kanıtları ve gelebilecek sorular. Tasarım gerekçeleri [KARARLAR.md](KARARLAR.md), ölçümlerin ayrıntısı [deneyler/](deneyler/) klasöründedir.

> **Slaytlar:** [sunum/](../sunum/), konuşmacı notlarıyla birlikte. Slaytlardaki sonuçlar ana deneylerden (DENEY_5, DENEY_6). Bu dosyada 3. bölümdeki örnek ve 4. bölümdeki tablo ise ön deneyden (DENEY_4) ve rapora girmez. Kanal her yerde simülasyondur.

## 1. Tek cümlede fikir

**"Agent'lar birbirinin konuşmasını biliyor. Ağ da bu bilgiyi kullanıp kaybolanı yeniden istemeden tamamlayabilir."**

Bugünkü ağlar için her mesaj anlamsız byte'lardır; kaybolan parça ya yeniden istenir ya da yedekten hesaplanır. CART üçüncü bir kaynak ekliyor: alıcının konuşma hakkında bildikleri.

## 2. Önerilen sıra

Asıl iş bir konsept ve gelecek fikri anlatmak; kod anlatımı değil.

1. **Problem:** agent'lar uzak yerlerden konuşuyor, hat zayıf, yeniden istemek pahalı.
2. **Fikir, bir örnekle** (3. bölüm).
3. **Nasıl çalışıyor?** Önce yedek paket, yetmezse model, o da olmazsa yeniden isteme. Hash tutmadan hiçbir metin teslim edilmez.
4. **İlk deneme neden yetmedi, ne değiştirdik?** (4. bölüm)
5. **Sonuçlar ve demo:** Sionna'nın uydu kayıplarıyla (4. bölümün sonu).
6. **Nerede işe yaramıyor?** (5. bölüm)
7. **Gelecekte nereye gidebilir?** (6. bölüm)

## 3. Gerçek örnek

Deney 4'ten, `agent` mesajı (CAMEL veri seti, CC BY-NC 4.0; slaytta kaynak yazılmalı). 4 paket ve 1 yedek gönderildi, 2 paket kayboldu, yani metnin yarısı yok:

> **Gelen:** ___ will ___ data ___ the ___ real ___ market ___, ___ supply ___ demand ___ and ___.
>
> **Tamamlanan:** I will gather data on the current real estate market conditions, including supply, demand, and pricing.

Mesajın tamamında 114 token'ın 57'si eksikti. Model 52'sini ilk tahminde bildi, kalan 5'ini yedek paket düzelttirdi:

| Modelin ilk tahmini | Yedekle bulunan doğru kelime |
|---|---|
| analyzing **newspaper** reports | analyzing **market** reports |
| other **available** sources | other **relevant** sources |

Toplam 187 ms sürdü; yeniden istemek en az 600 ms. **Anlatılacak nokta:** model tek başına "newspaper" deyip yanılırdı, yedek tek başına iki kaybı çözemezdi. İkisi birlikte doğru metni buldu.

Tek seçilmiş örnek değil: 4 paketlik mesajlarda 2 paket kaybolup yedek ulaştığında 103 mesajın 103'ü tamamlandı. Kod: `deneyler/deney_4/4_ornek.py`.

## 4. Mutlaka anlatılacak: model, FEC'in rakibi değil, yedeği

Modeli önce tek başına denedik (ilk CART). Ortalama sürede FEC'i geçemedi. FEC'in üstüne koyunca (CART + FEC) uzun mesajda ve yüksek kayıpta FEC'i geçti.

Yeniden istemeden tamamlanan uzun mesajlar (tam bu kadar paket düşürüldü):

| Kaybolan paket | İlk CART | XOR, 1 yedek | CART + FEC, 1 yedek |
|---|---|---|---|
| 1 | %94 | **%100** | **%100** |
| 2 | **%74** | %0 | %68 |
| 3 | **%42** | %0 | %28 |

- **Yedek 1 kayıpta kesin çözer**, modele gerek yok. **2 kayıpta çaresiz kalır**, model orada devreye girer.
- **İlk CART neden ortalamada geride?** Mesaj başına 6 yerine 9 paket gönderiyor ve 2 kayıp seyrek: %10 kayıpta mesajların yaklaşık %89'unda 0 veya 1 paket kaybolur (hesap).
- **Sonuç:** %10 kayıpta yeniden isteyen mesaj FEC'te %11,1, CART + FEC'te %4,9; gönderilen paket sayısı aynı.

Bu hikâye sunumu güçlendirir: bir hipotez kurduk, deney onu çürüttü, tasarımı değiştirdik ve işe yaradı. Kaynak: [DENEY_4.md](deneyler/DENEY_4.md) 4. ve 7. bölüm.

**Sionna kayıplarıyla da geçerli, ama daha ölçülü** ([DENEY_6.md](deneyler/DENEY_6.md), ana deney): uzun mesajlarda CART + FEC, aynı yedekli FEC'i 14 uydu listesinin 9'unda belirgin geçti (şehir, %14 kayıp: 837 ve 912 ms; %32 kayıp: 1.622 ve 1.972 ms), beşinde fark belirsiz. Bekleyen mesaj 14'ünde de az (şehir, %14 kayıpta %21 yerine %10). Kısa mesajda süre kazancı yok. Modelsiz bir yedek daha göndermek en az o kadar iyi. Sunumda bunlar birlikte söylenmeli.

### Sionna ne işe yaradı?

**Söylenecek cümle:** "Kayıp oranını varsaymadık, Sionna ile uydu kanalını simüle ettik. Sonuç ilk varsayımımızı çürüttü."

- **Ne yapıyor?** Paketi radyo sinyaline çeviriyor, 35.786 km yukarıdaki uydunun kanalından geçiriyor, gürültü ekliyor ve alıcıda çözmeye çalışıyor. Çözülemeyen paket kayıptır. Simülatörümüz bu kayıpları okuyor.
- **Öğrendiğimiz 1:** kayıplar tek tek değil, art arda geliyor. Yürürken sinyal kötüleşince birkaç paket birden gidiyor.
- **Öğrendiğimiz 2:** 26 kbps varsayımı fazla iyimserdi. 3GPP'nin GEO sinyal seviyelerinde neredeyse her paket kayboluyor; her paketi 4 kez gönderen 10 kbps'lik hat gerekiyor.
- **Gösterilecek grafik:** [sinyal seviyesine göre kayıp](deneyler/deney_7/kayip_sinyal.png). Anlatılacak nokta: uydu sinyali zayıf, aynı paketi 4 kez göndermek bile kaybı bitirmiyor.
- **Sionna'nın göstermediği:** yöntemimizin her yerde daha hızlı olduğu. Yukarıdaki ölçülü tabloyu biz söyleyelim.

## 5. Nerede mantıklı, nerede değil?

**Dördü bir aradaysa mantıklı:**

| Koşul | Neden? |
|---|---|
| Sinyal zayıf, kayıp yüksek | İyi hatta yedek zaten yetiyor. 6 paketlik mesajda 2 veya daha fazla kayıp: %2 kayıpta mesajların %1'inden azı, %10'da %11'i, %20'de %34'ü (hesap, bağımsız kayıp) |
| Beklemek pahalı | Yeniden istemek uyduda en az 600 ms. Skylo uydu ağında ölçülen uçtan uca gecikme 9-15 s ([arXiv 2609.06280](https://arxiv.org/html/2609.06280)); bunun ne kadarının yeniden istemede tekrarlanacağı bilinmiyor |
| Mesaj uzun, paket küçük | Modelin bakacağı metin kalmalı. 85 B'lık çerçevede uzun mesaj yaklaşık 5 pakete bölünür; ev internetinde tek pakete sığar ve CART'a iş düşmez |
| Alıcı güçlü | Modeli alıcı çalıştırır. Uzaktaki cihaz gönderir, merkezdeki sunucu tamamlar; ters yön zor |

**Örnek senaryolar:** afet bölgesindeki ekip, açık denizdeki gemi, uzak bir ölçüm istasyonu.

**İşe yaramadığı yerler (biz söyleyelim, soru olarak gelmesin):**
- Kısa mesaj, düşük kayıp ve konuşmanın ilk mesajları: yalnızca FEC daha iyi.
- Fazladan bir yedek göndermek, modelden daha çok kazandırıyor (%10 kayıpta 1 yedek + model 505 ms, modelsiz 2 yedek 465 ms). CART + FEC, hat dolu ya da pil kısıtlı olduğu için fazla yedek gönderilemediğinde anlamlı.
- Yavaş hareket edende kayıplar üst üste geliyor (açık arazide ortalama 3-5 çerçeve). Mesajın çoğu birden kaybolunca model de kurtaramıyor.
- Hiç yedek ulaşmazsa ya da metnin %40'ından fazlası tahmin edilecekse model denenmez.

## 6. Gelecek vizyonu (fikir, hiçbiri denenmedi)

- **Anlamı bilen ağ:** agent'lar çoğaldıkça iki uçta da aynı konuşmayı bilen modeller olacak. Ağ bu ortak bilgiyi kullanırsa bilinen şeyi yeniden taşımaz.
- **Duruma göre karar:** hat iyiyse hiç yedek, kötüleşince yedek, konuşma ilerledikçe model. Gönderici, alıcının neyi tahmin edebileceğini kendi modeliyle kestirip yalnızca zor kısımlara yedek ekleyebilir.
- **Geri kanalı olmayan hatlar:** tek yönlü yayında yeniden istemek mümkün değil; orada model süre kazandırmaz, mesajı kurtarır.
- **Pil:** uzaktaki cihaz daha az tekrar gönderirse daha az enerji harcayabilir. Ölçülmedi.
- **Daha küçük ve özel model:** aynı agent'ların konuşmalarına göre eğitilmiş küçük bir model hem hızlı hem daha isabetli olabilir.

## 7. Gelebilecek sorular

| Soru | Cevap |
|---|---|
| Model yanlış tahmin ederse? | Metin, 8 B'lık mesaj hash'i tutmadan teslim edilmez; tutmazsa paket yeniden istenir. Deney 4'te teslim edilen her mesaj orijinaliyle aynıydı |
| Tutar, tarih, ID gibi alanlar? | İlk CART bunları hiç tahmin etmez, iki kez gönderir. CART + FEC'te bunlar da yedekle hesaplanabilir ama doğrulanmadan teslim edilmez |
| Kayıp çok yüksekse ilk CART tek başına yetmez mi? | %30 art arda kayıpta 1 yedekli FEC'i geçiyor (1.273 ve 1.427 ms). Ama FEC'e de aynı sayıda paket verilince FEC 870 ms. CART + FEC de ilk CART'tan geride değil ([DENEY_4.md](deneyler/DENEY_4.md) 8. bölüm) |
| Neden sadece daha çok yedek göndermiyorsunuz? | Yer varsa o daha iyi, bunu ölçtük. Bizimki aynı sayıda paketle daha çok kaybı karşılıyor |
| TCP varken neden yeni protokol? | TCP kaybolanı yeniden ister, uyduda her istek en az 600 ms. "TCP tarzı" rakibimiz işletim sisteminin TCP'si değil, aynı çekirdekte yalnızca yeniden isteyen sürüm |
| Gerçekte paketlerin yüzde kaçı kayboluyor? | Hatta göre değişir. Sionna simülasyonumuzda, 3GPP'nin GEO sinyal aralığının üst kısmında, her çerçeve 4 kez gönderildiği halde %16-43 ([DENEY_7.md](deneyler/DENEY_7.md)). Gerçek ölçüm olarak güvenilir bir oran bulamadık. Uydu ölçümü kaybın mesaj büyüdükçe arttığını söylüyor ama metinde oran vermiyor; bir [karasal NB-IoT çalışması](https://pmc.ncbi.nlm.nih.gov/articles/PMC7146203/) tekil gönderimlerde kayıp görmemiş. Tekrar artarsa kayıp azalır ama hat yavaşlar |
| Sionna'yı nerede kullandınız? | Uydu kanalında hangi paketin kaybolduğunu üretmek için: 29 durum, her birinde 40.000 paket. Protokol bu kayıplarla simülatörde koşuyor ([DENEY_7.md](deneyler/DENEY_7.md)) |
| Ağ alt katmanda zaten tekrar göndermiyor mu? | Gönderiyor; o zaman kayıp, gecikme olarak görünür. Uyduda her tekrar yine bir gidiş-dönüş sürer |
| Model ne kadar yavaş, GPU şart mı? | Bir çalıştırma MacBook'ta (M1 Pro) yaklaşık 130 ms, Colab T4'te 28 ms. Yalnızca işlemciyle çok yavaş |
| Bunu yapan var mı? | Parçaları var: ses, video ve metinde kaybı modelle tamamlayanlar (en yakını SyncSC, ama tahmini doğrulamıyor), radyo içinde tahmini kontrol eden ve emin değilse yeniden isteyenler. Bunları transport katmanında digest ve NACK ile birleştiren bir protokol bulamadık. "İlk biziz" demeyelim ([KARARLAR.md](KARARLAR.md) 13. bölüm) |

## 8. Söylenmeyecekler

- "Her ağda daha hızlıyız." Yalnızca 5. bölümdeki koşullarda.
- "Daha az veri gönderiyoruz." CART + FEC, FEC ile aynı kadar gönderiyor.
- "Gerçek uyduda denedik." Kanal simülasyon.
- "İlk biziz." Literatür taraması kısa.

## 9. Sunumdan önce tamamlanacaklar

- Slayt sırası ve kimin neyi anlatacağı için ikimizin onayı.
- Demonun sunum bilgisayarında açılması ve yedek kaydın o bilgisayarda durması.
- Süre tutarak prova (25 dakika).
