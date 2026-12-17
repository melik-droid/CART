# CART: Görev Dağılımı

CSE 476/575, Fall 2026. Ekip: Yusuf Alperen Çelik, Melik Ahmet Caymazoğlu.

Durum: taslak, 17 Aralık 2026. Rollerin kime ait olduğu ve teslim tarihi henüz belli değil.

| Rol | Konu | Kişi |
|---|---|---|
| A | Protokol ve ağ | _belirlenecek_ |
| B | Kurtarma ve veri | _belirlenecek_ |

## 1. Şimdiye kadar verilen kararlar

Gerekçeler ve elenen seçenekler: [KARARLAR.md](KARARLAR.md).

| Konu | Karar | Opsiyonel ek |
|---|---|---|
| Kurtarma akışı | Sıralı: önce LM, olmazsa NACK | RTT'ye göre uyarlanan akış |
| Digest | Paket başına bir kısa hash, grup boyutu parametre | Kelime veya grup başına hash |
| Ortam | Ortak protokol çekirdeği; önce simülasyon, sonra UDP | |
| LM | Ana aday masked LM, son kararı ön deney verecek | |
| Baseline | TCP tarzı, aynı byte bütçeli FEC, tek büyük paket | CART + FEC |
| Senaryo | Ana: uydu IoT. Karşı örnek: genel kablosuz | |

## 2. Rol A: protokol ve ağ

Sorumluluk: mesajın paketlere bölünmesinden karşı tarafta tamamlanmasına kadar olan her şey. LM bu rol için kapalı bir kutudur.

### A1. Simülatör
- Sanal saatle çalışan olay kuyruğu. Gerçek zamanda beklemez.
- Link parametreleri: çerçeve boyutu, RTT, veri hızı, kayıp oranı, burst uzunluğu.
- İki kayıp modeli: bağımsız kayıp ve burst'lü kayıp (Gilbert-Elliott).
- Çerçeveden büyük paketler parçalanır; bir parça kaybolursa paketin tamamı kaybolur.
- **Bitti sayılır:** aynı seed aynı sonucu verir, ölçülen kayıp oranı ayarlanan değere uyar.

### A2. Packetizer ve paket formatı
- Exact alanlar ayrı paketlere, metin kelimeleri paketlere dağıtılarak yerleştirilir.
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
- FEC: XOR parity, CART'ın digest'iyle aynı byte bütçesi.
- Tek büyük paket.
- Üçü de aynı link modeli ve aynı mesajlarla çalışır.
- **Bitti sayılır:** küçük örneklerde sonuçlar elle yapılan hesapla uyuşur.

### A5. Ölçüm kaydı
- Her mesaj için: tamamlanma süresi, gönderilen toplam byte (header ve digest dahil), retransmission sayısı, LM deneme ve başarı sayısı, yanlış kabul sayısı.
- **Bitti sayılır:** çıktı, B'nin grafik kodunun okuyabildiği ortak formatta.

### A6. UDP sürücüsü
- Aynı çekirdeği gerçek socket üzerinde çalıştırır. Araya kayıp ve gecikme ekleyen bir proxy girer.
- **Bitti sayılır:** iki ayrı süreç, kayıplı link üzerinden mesajlaşabilir.

### A'nın rapor bölümleri
Protokol tasarımı, paket formatı, link modeli, baseline'lar.

## 3. Rol B: kurtarma ve veri

Sorumluluk: eksik metnin tahmini, doğrulanması, deney verisi ve sonuçların yorumu. Ağ bu rol için kapalı bir kutudur.

### B1. Ön deney (ilk iş)
- Üç modelin karşılaştırılması: masked LM, küçük generative LM, T5 tipi model.
- Ölçülecekler: ilk 1 ve ilk 5 isabeti, paketin tamamını kurtarma oranı (`p`), süre (`T_LM`).
- Farklı paket boyutları denenir: paketteki kelime sayısı arttıkça `p` hızla düşer.
- **Bitti sayılır:** sonuç tablosu hazır, model birlikte seçildi.

### B2. Mesaj veri seti
- Gerçekçi agent mesajları: JSON alanları, serbest metin ve konuşma geçmişi.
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
- Birden fazla token'dan oluşan kelimeler ele alınır.
- Süre ölçülür; simülatör bu değeri sanal saate ekler.
- Aynı girdinin sonucu saklanır, deneyler tekrar koşulduğunda model yeniden çalışmaz.
- **Bitti sayılır:** ön deneydeki isabet oranları bu modülle de elde edilir.

### B5. Aday arama ve digest kontrolü
- Aday kombinasyonları olasılık sırasıyla denenir, deneme sayısına üst sınır konur.
- Digest tutarsa metin kabul edilir, tutmazsa `None` döner.
- **Bitti sayılır:** yanlış kabul oranı ölçülmüş ve beklenen değerle karşılaştırılmış.

### B6. Confidence eşiği
- Hangi confidence altında LM sonucunun hiç denenmeyeceği veriyle belirlenir.
- **Bitti sayılır:** eşik, son deneyde kullanılmayan veriyle seçilmiş.

### B7. Analiz ve demo
- Grafikler: kayıp oranı, burst uzunluğu ve RTT'ye göre tamamlanma süresi ve toplam byte.
- CART'ın hangi koşulda kazandığı ve kaybettiği.
- Demo için iki agent ve kaybolan, kurtarılan, tekrar gönderilen kısımları gösteren ekran.
- **Bitti sayılır:** her grafik tek komutla yeniden üretilir.

### B'nin rapor bölümleri
LM ile kurtarma, veri seti, deney sonuçları ve tartışma.

## 4. Birlikte yapılacaklar

- Paket formatı ve arayüz (kod başlamadan önce).
- Model seçimi ve paket boyutu (ön deneyden sonra).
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
| 1 | Paket formatı taslağı, A1 | B1 | Model, paket boyutu ve arayüz kesinleşir |
| 2 | A2, A3, A4 | B2, B3, B4, B5 | İki taraf kendi başına çalışır |
| 3 | Entegrasyon, A5 | Entegrasyon, B6 | CART simülasyonda uçtan uca çalışır |
| 4 | Deneyleri koşma | B7: grafikler ve analiz | Sonuçlar hazır |
| 5 | A6, rapor | B7: demo, rapor | Teslim |

## 6. Riskler

- **`p` düşük çıkarsa:** paketler küçültülür, aday sayısı artırılır veya CART + FEC öne alınır. A baseline'ları bitirdikten sonra B'ye destek olur.
- **FEC, CART'ı geçerse:** bu da geçerli bir sonuçtur. Rapor, hangi koşulda hangisinin iyi olduğunu anlatır.
- **Takvim sıkışırsa kesme sırası:** önce CART + FEC, sonra uyarlamalı akış, en son UDP demo.

## 7. Açık kalanlar

- Kim hangi rolü alıyor?
- Teslim tarihi ve istenenler (kod, rapor, sunum, canlı demo, ara teslim).
- Mesajların dili (öneri: İngilizce) ve veri kaynağı.
- Uydu IoT çerçeve boyutu: konuşmalarda kullanılan 85 B bir varsayım, standarttan doğrulanmalı.
