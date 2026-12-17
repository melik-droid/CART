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
- Her metin paketinin digest'i başka bir pakette taşınır. Aradaki mesafe parametre olur; burst ikisini birden götürmemeli.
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
- Üçü de aynı link modeli ve aynı mesajlarla çalışır.
- **Bitti sayılır:** küçük örneklerde sonuçlar elle yapılan hesapla uyuşur.

### A5. Ölçüm kaydı
- Her mesaj için: tamamlanma süresi, gönderilen toplam byte (header ve digest dahil), retransmission sayısı, LM deneme ve başarı sayısı, yanlış kabul sayısı.
- **Bitti sayılır:** çıktı, B'nin grafik kodunun okuyabildiği ortak formatta.

### A6. Sionna kayıp listeleri
- Sionna 2 ve OpenNTN ile GEO uydu kanalı; farklı sinyal seviyelerinde çerçeve kaybı.
- Çıktı: zaman sırasıyla "geldi / kayboldu" listesi ve sinyal seviyesine göre kayıp oranı grafiği.
- Mac'te sorun çıkarsa Colab'de üretilir.
- **Bitti sayılır:** simülatör listeleri okuyor, listedeki kayıp oranı Sionna'nın verdiği oranla aynı.

### A7. CART + FEC
- Tek kaybı yedek paket, kalanları LM kurtarır. Önce konuşmanın ilk mesajlarında kullanılır.
- **Bitti sayılır:** ilk mesajlarda CART ve FEC ile ayrı ayrı karşılaştırılmış, toplam byte raporlanmış.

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

### B3. Exact alan tespiti
- JSON alanları, sayılar, tarihler, ID'ler, tutarlar, URL'ler.
- Şüpheli durumda alan exact sayılır: fazladan koruma yalnızca verim kaybettirir.
- A'nın packetizer'ı bu fonksiyonu gönderici tarafında çağırır.
- **Bitti sayılır:** elle etiketlenmiş örneklerde kaçırılan exact alanlar ölçülmüş.

### B4. LM modülü
- Boşluklu metin ve geçmiş girer; her boşluk için adaylar ve olasılıklar çıkar.
- Geçmiş: en yeni mesajlardan geriye doğru yaklaşık 250 token (parametre). Yalnızca doğrulanmış mesajlar kullanılır.
- Bir paket kurtarılınca token'ları yerine konur ve kalan boşluklar için model yeniden çalıştırılır.
- Konuşma başında agent'ın görev tanımı ve bildiği isimler geçmiş gibi verilebilir.
- Süre ölçülür; simülatör bu değeri sanal saate ekler.
- Aynı girdinin sonucu saklanır, deneyler tekrar koşulduğunda model yeniden çalışmaz.
- **Bitti sayılır:** ön deneydeki isabet oranları bu modülle de elde edilir.

### B5. Aday arama ve digest kontrolü
- Aday kombinasyonları olasılık sırasıyla denenir, deneme sayısına üst sınır konur (başlangıç 3.000).
- Tarama süresi ölçülür ve `T_LM`'e eklenir.
- Digest tutarsa metin kabul edilir, tutmazsa `None` döner.
- **Bitti sayılır:** yanlış kabul oranı ölçülmüş ve beklenen değerle karşılaştırılmış.

### B6. Confidence eşiği
- Hangi confidence altında LM sonucunun hiç denenmeyeceği veriyle belirlenir.
- **Bitti sayılır:** eşik, son deneyde kullanılmayan veriyle seçilmiş.

### B7. Analiz
- Grafikler: kayıp oranı, burst uzunluğu ve RTT'ye göre tamamlanma süresi ve toplam byte.
- CART'ın hangi koşulda kazandığı ve kaybettiği.
- Geçmiş uzunluğuna göre kurtarma oranı.
- **Bitti sayılır:** her grafik tek komutla yeniden üretilir.

### B8. UDP sürücüsü ve demo
- A'nın çekirdeğini gerçek socket üzerinde çalıştırır. Araya kayıp ve gecikme ekleyen bir proxy girer.
- İki agent ve kaybolan, kurtarılan, tekrar gönderilen kısımları gösteren ekran.
- **Bitti sayılır:** iki ayrı süreç, kayıplı link üzerinden mesajlaşabilir.

Bu iş, Sionna A'ya eklendiği için A'dan B'ye kaydırıldı (onaylandı).

### B'nin rapor bölümleri
LM ile kurtarma, veri seti, deney sonuçları ve tartışma.

## 4. Birlikte yapılacaklar

- Paket formatı ve arayüz (kod başlamadan önce).
- Paket boyutu ve geçmiş uzunluğunun son hali (gerçek veri setiyle).
- Entegrasyon.
- Deney ayarlarının listesi.
- Raporun giriş ve sonuç bölümleri.
- **Sunum (25 dakika):** bir konsept ve gelecek fikri anlatır, kod anlatımı değildir. Önerilen sıra: agent'ların internetinde problem, bir örnekle fikir, nasıl çalıştığı, demo ve sonuçlar, nerede işe yaramadığı, gelecekte nereye gidebileceği.
- Birbirinin kodunu gözden geçirme. İkiniz de projenin tamamını anlatabilmelisiniz.

### Arayüz (onaylandı, 17 Aralık 2026)

```python
# B yazar, A çağırır
find_exact(message) -> list[Span]
recover(tokens, missing, history, digests) -> dict[int, Result]

# tokens:  mesajın bütün token'ları sırayla, eksik olanlar None
# missing: paket numarası -> eksik token konumları
# history: önceki doğrulanmış mesajlar, eskiden yeniye
# digests: paket numarası -> digest (digest'i de kaybolan paket yer almaz)
# Sonuç her kayıp paket için ayrıdır.
# Result: tokens (kurtarılamazsa None), elapsed_ms, confidence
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
- **Sionna kurulumu sorun çıkarırsa:** Colab kullanılır. Protokol geliştirme elle ayarlanan kayıp modeliyle devam eder.
- **Takvim sıkışırsa kesme sırası:** önce uyarlamalı akış, sonra confidence eşiği (B6), sonra UDP (demo simülatörle gösterilir). Sunum, Sionna ve IEEE LaTeX formatında rapor kesilmez.

## 7. Açık sorular

[IS_PLANI.md](IS_PLANI.md) dosyasında.
