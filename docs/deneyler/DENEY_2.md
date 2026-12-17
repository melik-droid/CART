# CART: İkinci Deney Sonuçları

Tarih: 17 Aralık 2026. Ortam: Google Colab, Tesla T4 GPU. Önceki deney: [DENEY_1.md](DENEY_1.md). Kararlar: [KARARLAR.md](../KARARLAR.md).

> **Bu sonuçlar yön gösterir, rapora doğrudan girmemeli.** Kurtarma oranları ve süreler ölçüm, 7. bölümdeki tamamlanma süreleri hesaptır.

## 1. Kısa sonuç

1. **Token dağıtımı işe yarıyor.** Tek kayıpta paketlerin %95'i, 5 paket art arda kaybolunca %92'si kurtarıldı. Gerçek veriyle ve yalnızca 3.000 hash denemesiyle.
2. **Dağıtmadan olmuyor.** Kelimeler pakette yan yana durunca kurtarma %8'de kaldı.
3. **Gönderme sırası önemli.** Uzun burst'lerde geniş adımlı sıra, yarım kaydırmadan (1, 6, 2, 7...) belirgin şekilde iyi.
4. **100.000 hash denemesi çok pahalı.** Python'da başarısız bir tarama 1,4 saniye sürdü. 3.000 deneme yaklaşık 40 ms.
5. **Modeli ikinci kez çalıştırmak faydalı.** Kurtarılan paketin kelimeleri, kalan boşluklara ipucu oluyor.

## 2. Yöntem

**Veri:** 450 hazır İngilizce mesaj, 100-200 kelime, ortalama 137 kelime ve 17 paket.

| Alan | Kaynak | Mesaj | Geçmiş |
|---|---|---|---|
| Agent konuşması | CAMEL AI Society (iki LLM'in rol yaptığı konuşmalar) | 150 | 10 mesaj |
| Serbest sohbet | OpenAssistant OASST1 (insan yazımı) | 150 | ortalama 3 mesaj |
| Müşteri desteği | Bitext | 150 | 1 mesaj |

**Ortak ayarlar:** pakette 8 kelime (yaklaşık 9-10 token), en fazla 3 önceki mesaj. Rakam, URL ve benzeri içeren kelimeler exact sayıldı ve silinmedi. Doğru sayılma koşulu ilk deneydekiyle aynı: noktalama ve büyük harf dahil birebir aynı metin.

**Üç dağıtım ölçüldü:**
- **Kelime, token sayısı bilinmiyor:** alıcı 1, 2 ve 3 token'lık seçenekleri dener. 3-6. bölümlerde bu kullanıldı, yani oralardaki oranlar seçilen tasarımdan düşüktür.
- **Kelime, token sayısı biliniyor:** ilk deneydeki yöntem.
- **Token:** seçilen tasarım.

## 3. Token dağıtımı

ModernBERT large, 3.000 deneme, geniş adımlı sıra. "Paket" tek geçişte kurtarılan paket oranı, "mesaj" kayıpların hepsinin kurtarıldığı mesaj oranıdır (model gerektiğinde yeniden çalıştırılarak).

| Art arda kayıp | Paket: kelime, sayı bilinmiyor | Paket: kelime, sayı biliniyor | Paket: token | Mesaj: token |
|---|---|---|---|---|
| 1 | %78 | %90 | **%95** | **%95** |
| 2 | %76 | %86 | **%94** | **%91** |
| 3 | %77 | %87 | **%94** | **%89** |
| 5 | %73 | %85 | **%92** | **%82** |

- Token dağıtımının, sayısı bilinen kelime dağıtımına üstünlüğü her satırda istatistiksel olarak anlamlı (eşli bootstrap, %95 güven aralığı; tek kayıpta fark 4 puan, aralık 2-7).
- Olası neden: kelimenin bir parçası başka pakette ulaşınca kalan parça kolay bulunuyor. Ayrıca ölçülmedi.
- Tek kayıpta alanlara göre: agent %96, serbest sohbet %95, destek %93.
- Model süresi ortanca 28 ms.

## 4. Gönderme sırası ve burst

Kelime dağıtımı (token sayısı bilinmiyor), kurtarılan paket oranı:

| Art arda kayıp | Dağıtılmamış | Sırayla (1, 2, 3...) | Yarım kaydırma (1, 8, 2, 9...) | Geniş adım |
|---|---|---|---|---|
| 1 | %8 | %78 | | |
| 2 | %3 | %51 | %78 | %76 |
| 3 | %2 | %33 | %61 | **%77** |
| 4 | %2 | %21 | %52 | **%75** |
| 5 | %1 | %16 | %40 | **%73** |

2 kayıpta iki karışık sıra arasında anlamlı fark yok, 3 ve üzerinde geniş adım anlamlı şekilde iyi. 14 pakette geniş adım: 1, 4, 7, 10, 13, 2, 5, 8, 11, 14, 3, 6, 9, 12.

Burst'lü linkte (Gilbert-Elliott, %10 kayıp, ortalama 3 paketlik burst) kurtarılan paket: sırayla %32, yarım kaydırma %50, geniş adım %65.

Dağıtılmamış halin bu kadar düşük çıkmasında modelin yan yana boşlukları birbirinden bağımsız tahmin etmesinin de payı var; generative bir modelle fark daha küçük olabilir.

## 5. Hash deneme sınırı

Tek kayıp, kelime dağıtımı, saf Python tarama. Gecikme = model + tarama + gerekirse 600 ms RTT:

| En fazla deneme | Kurtarma | En uzun tarama | Ortalama gecikme |
|---|---|---|---|
| 100 | %56 | 1 ms | 338 ms |
| 1.000 | %71 | 14 ms | 255 ms |
| **3.000** | %75 | 41 ms | **239 ms** |
| 10.000 | %78 | 138 ms | 240 ms |
| 100.000 | %82 | 1383 ms | 460 ms |

Tarama derlenmiş bir dille yazılırsa en iyi sınır yukarı kayar. 150 gerçek taramada yanlış kabul görülmedi; örnek, oranı ölçmeye yetecek kadar büyük değil.

## 6. Diğer ölçümler

**Modeller** (kelime dağıtımı, 100.000 deneme): ModernBERT large %82, RoBERTa large %76, ModernBERT base %74, RoBERTa base %72. 150 mesajlık alt kümede t5-base %69, Qwen2.5 0.5B %35. t5-base'in elenme sebebi kalitesi değil süresi: yalnızca ilk tahmini üretmek bile yaklaşık 900 ms sürdü.

**Geçmiş** (ModernBERT base, agent konuşmaları): 0 mesaj %65, 1 mesaj %72, 3 mesaj %85, 10 mesaj %85. 3 mesaj yaklaşık 200 token. İlk deneyde en iyi sonuç 10 **kısa** mesajla alınmıştı, bu da yaklaşık 260 token. İki deney birlikte, belirleyici olanın mesaj sayısı değil token miktarı olduğunu düşündürüyor.

**Paket boyutu** (ModernBERT base): 4 kelimede %82, 8 kelimede %74, 12 kelimede %63. Ama küçük pakette daha çok paket kaybolur: %5 kayıpta beklemeden tamamlanan mesaj 4 kelimede %74, 8 kelimede %80, 12 kelimede %81 (hesap).

**Kısa mesajlar** (ModernBERT large, agent, kelime dağıtımı, 1.000 deneme): 8 kelimelik pakette 15-30 kelimelik mesajlarda %57, 60-100 kelimeliklerde %81.

## 7. FEC ile karşılaştırma (hesap)

> Buradaki FEC, CART ile aynı küçük paketleri kullanıyor ve metin gönderiyor. Çerçeveyi dolduran daha güçlü rakip [KARARLAR.md](../KARARLAR.md) 7. bölümde.

Varsayımlar [KARARLAR.md](../KARARLAR.md) 7. bölümdeki tabloyla aynı, ama CART sütununda ölçülen çoklu kayıp oranları, model süresi ve tarama süresi var. 25 paket, 2 yedek, RTT 600 ms. 4 ve 5'ten fazla kayıp için değerler tahmindir.

| Kayıp | Beklemeden tamamlanan: XOR | Reed-Solomon | CART | Ortalama süre: XOR | Reed-Solomon | CART |
|---|---|---|---|---|---|---|
| %1 | %98 | %100 | %99 | 309 ms | **301 ms** | 314 ms |
| %2 | %94 | %98 | %98 | 334 ms | **310 ms** | 327 ms |
| %5 | %73 | %85 | %95 | 461 ms | 390 ms | **358 ms** |
| %10 | %36 | %48 | %90 | 682 ms | 609 ms | **396 ms** |

## 8. Sınırlar

- Token dağıtımı yalnızca 3 mesajlık geçmiş, 8 kelimelik paket ve ModernBERT large ile ölçüldü.
- Veri setleri herkese açık; modeller eğitimde benzer metinler görmüş olabilir. RoBERTa (2019) bu veri setlerinden eski ve aynı boydaki ModernBERT'e yakın çıktı (base modellerde %72 ve %74), yani sonuç yalnızca ezberle açıklanamaz.
- CAMEL ve Bitext metinleri büyük ölçüde LLM veya kalıp üretimi. Mesajlarda JSON neredeyse yok, exact kelime oranı yalnızca %2-4.
- Digest'lerin ulaştığı varsayıldı; digest'i de kaybolan paket kurtarılamaz.
- Süreler T4'te ölçüldü. Mac'te veya demo bilgisayarında ölçülmedi.

## 9. Tekrar üretme

Kod deneme amaçlıdır. Parçalar aynı Colab oturumunda sırayla çalışır; 5'ten önce 2 yeniden çalıştırılmalı.

```bash
cd docs/deneyler/deney_2
colab new -s cart --gpu T4
for f in 1_veri 2_olcum 3_modeller_ve_gecmis 4_ornekler_ve_mesaj_boyu 2_olcum 5_burst 6_token_dagitimi; do
  colab exec -s cart -f $f.py --timeout 0
done
colab stop -s cart
python3 7_karsilastirma_hesabi.py
```

Ham çıktılar: `sonuc_3.txt` - `sonuc_6.txt` (numara, üreten dosyanın numarasıdır).
