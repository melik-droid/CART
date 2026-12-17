# CART: Ön Deney Sonuçları

Tarih: 17 Aralık 2026. Ortam: Google Colab, Tesla T4 GPU. İlgili belgeler: [KARARLAR.md](../KARARLAR.md), [GOREV_DAGILIMI.md](../GOREV_DAGILIMI.md).

> **Bu sonuçlar yön gösterir, rapora doğrudan girmemeli.** Mesajlar deney için yazıldı, örnek sayısı küçük ve ağ simüle edilmedi. Ayrıntılar 8. bölümde.
>
> **Devamı var:** [DENEY_2.md](DENEY_2.md). 9. bölümdeki geçmiş sınırı ve 100.000 deneme ikinci deneyden sonra değişti; 10. bölümdeki 1, 2 ve 4 numaralı ölçümler orada yapıldı.

## 1. Kısa sonuç

1. **Masked LM bu iş için açık ara en uygun tür.** T5 ve Qwen hem daha az paket kurtardı hem çok daha yavaştı.
2. **En iyi sonuç ModernBERT large'dan geldi:** 8 kelimelik paketlerin %94'ünü, 12 kelimeliklerin %83'ünü kurtardı. Model süresi yaklaşık 36 ms.
3. **Aday taraması şart.** Yalnızca ilk tahmin kabul edilseydi 8 kelimede oran %94 yerine %11 olurdu.
4. **Konuşma geçmişi çok işe yarıyor.** Kısa mesajlarda, 8 kelimelik pakette oran geçmişsiz %44, 10 önceki mesajla %95.
5. **Token sayısı alıcıya ulaştırılmalı.** Bu bilgi olmadan sonuçlar belirgin şekilde düşer.

## 2. Amaç

Tasarımdaki hesaplar varsayımlara dayanıyordu. Ön deney üç soruya ilk gerçek sayıları verdi:
- Bir LM, kaybolan paketteki kelimeleri birebir bulabiliyor mu? (`p`)
- Bu ne kadar sürüyor? (`T_LM`)
- Hangi model, paket boyutu ve geçmiş uzunluğu uygun?

## 3. Yöntem

**Kayıp nasıl oluşturuldu?** Mesajın kelimeleri paketlere dağıtıldı (interleaving) ve tek bir paket silindi. Örneğin 10 paket varsa 3., 13., 23. kelimeler kayboldu. Ağ, header, digest veya NACK yoktu; yalnızca modelin tahmini ölçüldü.

**Doğru sayılma koşulu:** kelime, noktalama ve büyük harf dahil birebir aynı olmalı. Digest de bunu gerektirir.

**İki test yapıldı:**

| | Test 1: modeller | Test 2: geçmiş |
|---|---|---|
| Veri | 16 İngilizce agent mesajı, ortalama 84 kelime | 6 konuşma, her biri 15 mesaj |
| Hedef | Mesajın kendisi | Her konuşmanın son 4 mesajı, ortalama 32 kelime |
| Geçmiş | Tek cümlelik istek | 0, 1, 3 ve 10 önceki mesaj |
| Paket boyutu | 2, 4, 8, 12 kelime | 4 ve 8 kelime |
| Deneme | Model başına 320 (boyut başına 80) | Model başına 309 (201 + 108) |

**Ölçüler:**
- **İlk 1 / ilk 5:** doğru kelimenin ilk tahminde veya ilk 5 adayda olma oranı.
- **Paket, ilk 5:** paketteki bütün kelimelerin ilk 5 adayda olması. Bütün modelleri aynı ölçüyle karşılaştırır.
- **Paket, tarama:** adaylar olasılık sırasıyla birleştirildiğinde doğru kombinasyonun ilk 100.000 deneme içinde çıkması. CART'ın gerçek çalışma biçimine en yakın ölçü. Yalnızca masked modellerde hesaplandı.
- **Süre:** tek denemenin ortanca süresi. Hash tarama süresi dahil değil.

## 4. Model karşılaştırması

### 4.1 Aynı ölçüyle bütün modeller (paket, ilk 5)

| Model | Tür | 2 kelime | 4 | 8 | 12 | 8 kelimede süre |
|---|---|---|---|---|---|---|
| **ModernBERT large** | Masked | %91 | %81 | %65 | %60 | **37 ms** |
| RoBERTa large | Masked | %88 | %76 | %55 | %48 | 28 ms |
| ModernBERT base | Masked | %85 | %71 | %50 | %40 | 21 ms |
| RoBERTa base | Masked | %79 | %69 | %43 | %33 | 11 ms |
| T5 v1.1 base | Span doldurma | %35 | %18 | %1 | %0 | 1605 ms |
| Qwen2.5 1.5B | Generative | %31 | %13 | %1 | %0 | 1094 ms |
| Qwen2.5 0.5B | Generative | %3 | %0 | %0 | %0 | 905 ms |

### 4.2 Masked modellerde taramayla kurtarma

| Model | 2 kelime | 4 | 8 | 12 |
|---|---|---|---|---|
| **ModernBERT large** | %100 | %98 | **%94** | **%83** |
| RoBERTa large | %98 | %98 | %89 | %73 |
| ModernBERT base | %99 | %91 | %80 | %68 |
| RoBERTa base | %99 | %90 | %74 | %61 |

### 4.3 Kelime isabeti (8 kelimelik paket)

| Model | İlk 1 | İlk 5 |
|---|---|---|
| ModernBERT large | %78 | %95 |
| RoBERTa large | %76 | %93 |
| ModernBERT base | %73 | %91 |
| RoBERTa base | %71 | %90 |
| T5 v1.1 base | %57 | %60 |
| Qwen2.5 1.5B | %30 | %52 |
| Qwen2.5 0.5B | %10 | %26 |

### 4.4 Yorum

- **Masked modeller** bütün boşlukları tek geçişte doldurur; süre kelime sayısıyla neredeyse hiç artmaz.
- **T5** ilk tahminde fena değil, ama 10 adayı birbirine çok benziyor; ilk 5'e bakmak az şey katıyor. Süresi 10'lu beam search ile ölçüldü, daha küçük beam ile kısalır.
- **Qwen** boşluk doldurmak için eğitilmedi, talimatla kullanıldı. Ek eğitim veya daha iyi bir prompt sonucu yükseltebilir.
- **Karşılaştırma tam eşit değil:** masked modellere kelimelerin kaç token olduğu verildi, T5 ve Qwen'e verilmedi. Farkın büyüklüğü nedeniyle sıralamanın değişmesi beklenmiyor, ama bu ayrıca ölçülmedi.

## 5. Aday taraması neden şart?

ModernBERT large, paketin tamamını kurtarma oranı:

| Yöntem | 2 kelime | 4 | 8 | 12 |
|---|---|---|---|---|
| Yalnızca ilk tahmin | %63 | %33 | %11 | %5 |
| Her kelimede ilk 5 | %91 | %81 | %65 | %60 |
| Olasılık sırasıyla 100.000 deneme | %100 | %98 | %94 | %83 |

Digest burada yalnızca doğrulama yapmıyor, doğru kombinasyonu seçmeye de yarıyor. 4 B'lik digest ve 100.000 denemede yanlış kabul ihtimali en fazla yaklaşık %0.002'dir (hesap, ölçüm değil).

## 6. Konuşma geçmişinin etkisi

Paket kurtarma oranı (tarama ile):

| Önceki mesaj | Yaklaşık geçmiş | Base, 4 kelime | Base, 8 kelime | Large, 4 kelime | Large, 8 kelime |
|---|---|---|---|---|---|
| 0 | yok | %66 | %34 | %71 | %44 |
| 1 | 29 kelime | %77 | %58 | %81 | %66 |
| 3 | 74 kelime | %88 | %74 | %92 | %82 |
| **10** | 190 kelime | **%92** | **%81** | **%96** | **%95** |

Süre (8 kelimelik paket):

| Önceki mesaj | Base | Large |
|---|---|---|
| 0 | 19 ms | 25 ms |
| 1 | 20 ms | 40 ms |
| 3 | 27 ms | 59 ms |
| 10 | 36 ms | 116 ms |

- Aynı boşluklar kullanıldı. Large ve 8 kelimede, 10 mesajlık geçmiş 108 paketin 55'ini daha kurtardı ve hiçbirini kaybettirmedi.
- **Kazancın kaynağı:** geçmişte geçen ama mesajın kalanında bulunmayan uzun kelimeler (özellikle isimler). Bunlarda ilk 5 isabeti large modelde %42'den %95'e çıktı.
- **Test 1'de etki küçüktü:** ModernBERT base'de tek cümlelik istek, 8 kelimede fark yaratmadı (%80 ve %80), 12 kelimede %60'tan %68'e çıkardı. O mesajlar uzundu ve geçmiş çok kısaydı.
- FEC geçmişten yararlanamaz. Bu, CART'ın ona karşı en ayırt edici yanı olabilir.

## 7. Tasarıma etkisi

### 7.1 FEC'e karşı durum (hesap)

Adil bütçede FEC yaklaşık 2 yedek paket gönderebilir: 25 paketlik mesajda digest'ler 100 B, bir yedek yaklaşık 56 B. Bu bütçeyle, 600 ms RTT'de:

| Kayıp | Tekrar istemeden tamamlanan: FEC | CART, 10 mesaj geçmiş | Ortalama süre: FEC | CART, 10 mesaj geçmiş |
|---|---|---|---|---|
| %1 | %98 | %99 | 310 ms | 332 ms |
| %2 | %94 | %98 | 334 ms | 360 ms |
| %5 | %73 | %94 | 461 ms | 418 ms |
| %10 | %36 | %89 | 682 ms | 473 ms |

Az kayıpta FEC, çok kayıpta CART daha hızlı görünüyor. Geçmişsiz CART ise FEC'in gerisinde kalıyor. CART'ın oranı tek kayıpla ve kısa mesajlarla ölçüldüğü için bu tablo CART lehine iyimser olabilir. Varsayımların tamamı ve diğer yöntemler [KARARLAR.md](../KARARLAR.md) 7. bölümde.

### 7.2 Süre

T4 üzerinde bütün masked modeller, 600 ms'lik uydu RTT'sinin çok altında kalıyor. RoBERTa base aynı makinenin işlemcisinde yaklaşık 340 ms sürdü (40 deneme). GPU'suz bir alıcıda avantaj küçülür. Mac'te ölçüm yapılmadı.

### 7.3 Token sayısı

Masked modele her kelimenin kaç token olduğu verildi. Yalnızca tek token'lı kelimelerden oluşan paketler kurtarılabilseydi, ModernBERT large'ın ilk 5 oranı 8 kelimede %65'ten %30'a düşerdi. Çözüm seçenekleri:
1. Kelime yerine token dağıtmak. Ek byte gerekmez, iki taraf aynı tokenizer'ı kullanır.
2. Token sayılarını göndermek. 8 kelimelik pakette yaklaşık 2 B.
3. Alıcının farklı sayıları denemesi. Ek byte gerekmez, tarama büyür.

## 8. Sınırlar

- **Mesajlar Claude tarafından, deney için yazıldı.** Sade ve düzgün İngilizce; gerçek mesajlar daha zor olabilir. Konuşmalarda isimler sık tekrar ediyor, bu geçmişin etkisini büyütmüş olabilir.
- **Örnek sayısı küçük.** Hücre başına 80-201 deneme var; birkaç puanlık farklar anlamlı sayılmamalı. Aynı mesajdan birden çok deneme alındığı için denemeler tam bağımsız değil.
- **Her denemede tek paket kayboldu.** Birden fazla kayıpta modelin elindeki metin azalır, oran düşebilir.
- **Test 1 ve Test 2 doğrudan karşılaştırılamaz.** Mesaj uzunlukları ve paket sayıları farklı.
- **Ölçülmeyenler:** hash tarama süresi, confidence eşiği, exact alanların etkisi, Mac'teki süre.
- **Rakam içeren kelimeler** Test 1'de silinecekler arasından çıkarıldı; mesajlarda zaten neredeyse hiç yoktu.

## 9. Öneriler (17 Aralık 2026'da onaylandı)

| Konu | Öneri | Gerekçe |
|---|---|---|
| Model | ModernBERT large; yedek olarak base | En yüksek kurtarma, uzun geçmiş alabiliyor (8192 token) |
| Paket boyutu | Başlangıç 8 kelime, deneyde 4-12 arası | 12'ye göre belirgin daha güvenilir, 4'e göre daha az header |
| Geçmiş | En fazla 10 mesaj, parametre olarak; konuşma başında elde ne varsa | En yüksek oran; süre uydu RTT'sine sığıyor |
| Dağıtım birimi | Token | Token sayısı sorununu ek byte olmadan çözer |
| Raporun ana grafiği | Geçmiş uzunluğuna göre kurtarma oranı | Projenin "Context-Aware" iddiasını doğrudan gösterir |

## 10. Sonraki ölçümler

1. Birden fazla paket kaybı ve burst (normal ve karışık gönderme sırası), dağıtılmış ve dağıtılmamış hal.
2. Hash tarama süresi.
3. Kullanılacak bilgisayarda (Mac) model süresi.
4. Gerçek veya bağımsız bir veri setiyle tekrar.

## 11. Tekrar üretme

Kod deneme amaçlıdır, projenin kodu değildir. Süreler makineye göre değişir.

```bash
colab run --gpu T4 --timeout 900 docs/deneyler/deney_1/model_testi.py
colab run --gpu T4 --timeout 900 docs/deneyler/deney_1/gecmis_ve_t5_testi.py
```

Ham sonuçlar: `docs/deneyler/deney_1/model_testi_sonuc.txt` ve `docs/deneyler/deney_1/gecmis_ve_t5_sonuc.txt`. İlk testteki T5 denemesi tokenizer dosyası okunamadığı için hata verdi; T5 sonuçları ikinci koşudan, aynı test verisiyle alındı. Toplam harcama yaklaşık 0.7 Colab compute unit.
