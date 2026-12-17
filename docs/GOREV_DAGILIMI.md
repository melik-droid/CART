# CART: Görev Dağılımı

CSE 476/575, Fall 2026. Ekip: Yusuf Alperen Çelik, Melik Ahmet Caymazoğlu.

Durum: taslak, 17 Aralık 2026. Rollerin kime ait olduğu ve teslim tarihi henüz belli değil.

| Rol | Konu | Kişi |
|---|---|---|
| A | Protokol ve ağ | _belirlenecek_ |
| B | Kurtarma ve veri | _belirlenecek_ |

## 1. Şimdiye kadar verilen kararlar

Gerekçeler ve elenen seçenekler: [KARARLAR.md](KARARLAR.md).

| Konu | Karar |
|---|---|
| Kurtarma akışı | Sıralı: önce LM, olmazsa NACK |
| Digest | Paket başına bir kısa hash, uzak bir pakette taşınır |
| Ortam | Ortak protokol çekirdeği; önce simülasyon, sonra UDP |
| LM | ModernBERT large, 8 kelimelik paket, 10 mesaja kadar geçmiş (parametre) |
| Paketleme | Token dağıtımı, karışık gönderme sırası |
| Baseline | TCP tarzı, aynı byte bütçeli FEC (XOR ve Reed-Solomon), tek büyük paket |
| Senaryo | Ana: uydu IoT. Karşı örnek: genel kablosuz |
| Kayıp kaynağı | Sionna'nın önceden ürettiği kayıp listesi |
| Ek hedefler | Önce CART + FEC, sonra uyarlamalı akış |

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
- Paketler karışık sırayla gönderilir; burst yan yana duran token'ları götürmemeli.
- Header: mesaj numarası, sequence numarası, toplam paket sayısı, paket türü.
- Her paketin digest'i ve "exact" bilgisi başka bir pakette taşınır. Aradaki mesafe parametre olur; burst ikisini birden götürmemeli.
- Mesajın tamamı için ayrıca uzun bir hash gönderilir.
- **Bitti sayılır:** kayıpsız durumda her mesaj bölünüp birebir geri birleşir.

### A3. Gönderici ve alıcı mantığı
- Ağdan habersiz çekirdek: olay girer, yapılacak işlem çıkar. İçinde `sleep`, socket veya sistem saati bulunmaz.
- Boşluk tespiti, NACK, retransmit buffer, timer'lar.
- Ele alınacak durumlar: son paketin kaybı, mesajın tamamının kaybı, NACK'in kaybı, tekrar gönderilen paketin kaybı, çift gelen paket, mesaj hash'inin tutmaması.
- "LM mi, NACK mi?" kararı tek fonksiyonda kalır; uyarlamalı akış sonradan buraya eklenir.
- **Bitti sayılır:** bu durumların her biri için test var ve teslim edilen mesajlar orijinaliyle aynı.

### A4. Baseline'lar
- TCP tarzı: CART ile aynı küçük paketler, yalnızca retransmission.
- FEC: XOR parity ve Reed-Solomon, CART'ın digest'iyle aynı byte bütçesi (25 paketlik mesajda yaklaşık 2 yedek paket).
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

### A7. CART + FEC (ilk ek hedef)
- Tek kaybı yedek paket, kalanları LM kurtarır. Önce konuşmanın ilk mesajlarında kullanılır.
- **Bitti sayılır:** ilk mesajlarda CART ve FEC ile ayrı ayrı karşılaştırılmış, toplam byte raporlanmış.

### A'nın rapor bölümleri
Protokol tasarımı, paket formatı, Sionna ile link modeli, baseline'lar.

## 3. Rol B: kurtarma ve veri

Sorumluluk: eksik metnin tahmini, doğrulanması, deney verisi ve sonuçların yorumu. Ağ bu rol için kapalı bir kutudur.

### B1. Ön deney (tamamlandı, 17 Aralık 2026)
- Sonuçlar [ON_DENEY.md](ON_DENEY.md) dosyasında. ModernBERT large seçildi.

### B1b. İkinci test (sıradaki iş)
- Birden fazla paket kaybı, burst (normal ve karışık gönderme sırası), dağıtılmış ve dağıtılmamış hal, hash tarama süresi.
- **Bitti sayılır:** FEC karşılaştırmasındaki hesaplar çoklu kayıpta ölçülen `p` ile güncellenmiş.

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
- Geçmiş: elde kaç mesaj varsa o, en fazla 10. Yalnızca doğrulanmış mesajlar kullanılır.
- Konuşma başında agent'ın görev tanımı ve bildiği isimler geçmiş gibi verilebilir.
- Süre ölçülür; simülatör bu değeri sanal saate ekler.
- Aynı girdinin sonucu saklanır, deneyler tekrar koşulduğunda model yeniden çalışmaz.
- **Bitti sayılır:** ön deneydeki isabet oranları bu modülle de elde edilir.

### B5. Aday arama ve digest kontrolü
- Aday kombinasyonları olasılık sırasıyla denenir, deneme sayısına üst sınır konur (ön deneyde 100.000).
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

Bu iş, Sionna A'ya eklendiği için A'dan B'ye kaydırıldı. Yusuf Alperen ile teyit edilmeli.

### B'nin rapor bölümleri
LM ile kurtarma, veri seti, deney sonuçları ve tartışma.

## 4. Birlikte yapılacaklar

- Paket formatı ve arayüz (kod başlamadan önce).
- Paket boyutu ve geçmiş uzunluğunun son hali (ikinci testten sonra).
- Entegrasyon.
- Deney ayarlarının listesi.
- Giriş, sonuç, sunum ve demo provası.
- Birbirinin kodunu gözden geçirme. İkiniz de projenin tamamını anlatabilmelisiniz.

### Arayüz (taslak)

```python
# B yazar, A çağırır
find_exact(message) -> list[Span]
recover(received, missing, history, digest) -> Result

# Result: text (kurtarılamazsa None), elapsed_ms, confidence
```

- A, gerçek LM hazır olana kadar belirli oranda başarılı olan sahte bir `recover` kullanır.
- B, simülatör hazır olana kadar elle silinmiş paketlerle çalışır.

## 5. Sıra ve buluşma noktaları

| Aşama | A | B | Aşama sonunda |
|---|---|---|---|
| 1 | Paket formatı taslağı, A1 | B1 (bitti), B1b | Arayüz ve başlangıç ayarları kesinleşir |
| 2 | A2, A3, A4 | B2, B3, B4, B5 | İki taraf kendi başına çalışır |
| 3 | A6, entegrasyon, A5 | Entegrasyon, B6 | CART simülasyonda uçtan uca çalışır |
| 4 | Deneyleri koşma, A7 | B7 | Sonuçlar hazır |
| 5 | Rapor | B8, rapor | Teslim |

## 6. Riskler

- **Çoklu kayıpta veya gerçek veride `p` düşerse:** ön deney tek kayıp ve elle yazılmış mesajlarla yapıldı. Paketler küçültülür veya CART + FEC öne alınır. A, baseline'ları bitirdikten sonra B'ye destek olur.
- **İlk mesajlarda geçmiş yok:** CART zayıf başlar. Çözüm adayları A7 ve B4'te.
- **FEC, CART'ı geçerse:** hesaplara göre %1-2 kayıpta zaten daha hızlı. Bu da geçerli bir sonuçtur; rapor hangi koşulda hangisinin iyi olduğunu anlatır.
- **GPU yoksa:** model yavaşlar ve avantaj küçülür. Demo bilgisayarında süre erkenden ölçülmeli.
- **Sionna kurulumu sorun çıkarırsa:** Colab kullanılır. Protokol geliştirme elle ayarlanan kayıp modeliyle devam eder.
- **Takvim sıkışırsa kesme sırası:** önce uyarlamalı akış, sonra Reed-Solomon, sonra CART + FEC, en son UDP demo. Sionna ve makale bonus puanı getirdiği için korunur.

## 7. Açık kalanlar

- Kim hangi rolü alıyor?
- Teslim tarihi ve istenenler (kod, rapor, sunum, canlı demo, ara teslim).
- Sionna ve makale bonuslarının koşulları (hocadan teyit).
- Mesajların dili (öneri: İngilizce) ve veri kaynağı.
- Uydu IoT çerçeve boyutu: konuşmalarda kullanılan 85 B bir varsayım, standarttan doğrulanmalı.
