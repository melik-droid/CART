# CART: Üçüncü Deney Sonuçları (B1c)

Tarih: 18 Aralık 2026. Ortam: Google Colab, Tesla T4 GPU, yaklaşık 13 dakika. Önceki deneyler: [DENEY_1.md](DENEY_1.md), [DENEY_2.md](DENEY_2.md). Kararlar: [KARARLAR.md](../KARARLAR.md).

> **Bu sonuçlar yön gösterir, rapora doğrudan girmemeli.** 3. ve 5. bölümdeki kurtarma oranları ve süreler ölçümdür. 4. bölümdeki mesaj tamamlanma oranları bu ölçümlerden yapılan hesaptır.

## 1. Kısa sonuç

1. **Paket büyüdükçe kurtarma hızla düşüyor.** Tek kayıpta 8 token'da paketlerin %97'si, 16'da %84'ü, 24'te %72'si, 36'da %46'sı kurtarıldı.
2. **Burst'te fark daha da büyüyor.** 3 paketlik burst'te bütün kayıplar 8 token'da %91, 16'da %67, 24'te %31, 36'da %5 oranında kurtarıldı.
3. **Mesaj düzeyinde de küçük paket kazanıyor.** Büyük paket daha az kaybolsa da kurtarma oranındaki düşüş bunu karşılamıyor (4. bölüm).
4. **Bedeli çerçeve ve byte.** 8 token'lık paketle bir mesaj yaklaşık 20 paket ve 561 B tutuyor, 36 token'la 5 paket ve 377 B.
5. **Geçmiş:** 125 token'dan sonrası az fark ediyor. 0 token'dan 125'e çıkmak 8 token'lık pakette tek kayıpta %89'u %96'ya taşıdı.

## 2. Yöntem

- **Veri:** ikinci deneyin 450 mesajı (`data/deney_2/items.json`): agent konuşması, serbest sohbet ve müşteri desteğinden 150'şer mesaj. Mesaj başına ortalama 173 token, bunun 159'u exact değil.
- **Model ve paketleme:** ModernBERT large, token dağıtımı, geniş adımlı gönderme sırası, en fazla 3.000 hash denemesi. Kurtarılan paketler yerine konup model en fazla 4 kez yeniden çalıştırıldı.
- **Paket boyu:** paket başına en fazla 8, 16, 24 ve 36 token. 36 token, 8 B header ve 4 B digest ile 84 B eder, yani 85 B'lık çerçeveyi dolduran en büyük paket.
- **Geçmiş:** 1. kısımda 250 token. 2. kısımda 8 ve 16 token'lık paketlerde 0, 125 ve 500 token da denendi.
- **Kayıp türleri:**
  - tek kayıp;
  - 2, 3 ve 5 paketlik burst (gönderme sırasında art arda);
  - paket başına bağımsız %2, %5 ve %10 kayıp;
  - Gilbert-Elliott modeli: %10 kayıp, ortalama 3 paketlik burst.
- **Kanal örnekleme:** kanal türlerinde kayıp görülene kadar yeni kayıp örneği çekildi; P(hit), mesajda en az bir kaybın görülme oranıdır.
- **Doğru sayılma koşulu:** ilk iki deneydeki gibi token'lar birebir aynı olmalı.

## 3. Paket boyu (ölçüm)

Tek geçişte kurtarılan paket oranı (3.000 deneme). Parantez içinde, model yeniden çalıştırılarak bütün kayıpların kurtarıldığı mesaj oranı var. Geçmiş 250 token.

| Kayıp | 8 token | 16 token | 24 token | 36 token |
|---|---|---|---|---|
| Tek | **%97** (%97) | %84 (%84) | %72 (%72) | %46 (%46) |
| Burst 2 | **%97** (%94) | %83 (%76) | %59 (%54) | %25 (%25) |
| Burst 3 | **%96** (%91) | %78 (%67) | %36 (%31) | %6 (%5) |
| Burst 5 | **%96** (%88) | %54 (%49) | %7 (%7) | %1 (%1) |

- Model süresi ortanca 28-36 ms; paket boyuyla pek değişmiyor. Hash taraması ortalama 0-8 ms.
- 100.000 denemeyle oranlar biraz yükseliyor (36 token'da tek kayıpta %63), ama sıralama değişmiyor.
- Tek kayıpta alanlara göre, 8 token: agent %99, serbest sohbet %95, destek %97. 16 token'da düşüş en çok serbest sohbet ve destekte (%75 ve %80).
- 36 token'da burst 5 yalnızca en az 5 paketlik 239 mesajda ölçüldü.

**Olası neden (ölçülmedi):** paket başına token sayısı arttıkça paketin bütün token'larının doğru adaylar arasında ve ilk 3.000 kombinasyonda olması zorlaşıyor. Ayrıca büyük pakette her kayıp, mesajın daha büyük bir kısmını götürüyor: 36 token'da her 5 token'dan biri.

## 4. Mesaj düzeyi (hesap)

Varsayım: **her paket ayrı bir çerçevede gider** ve kaybolma ihtimali paket boyundan bağımsızdır. Bu varsayım büyük paketin lehine: daha az paket, daha az kayıp demek. Byte: metin paketleri için paket başına 12 B (header ve digest) ve token başına 2 B. Exact paketler dahil değil.

"Beklemeden tamamlanan" = mesajda hiç kayıp olmaması veya bütün kayıpların CART ile kurtarılması. TCP tarzı sütunu aynı paket boyuyla, yalnızca retransmission.

| Paket | Kanal | Beklemeden tamamlanan: TCP tarzı | CART | Mesaj başına NACK'lenen paket: TCP tarzı | CART | Paket (çerçeve) / mesaj | Byte / mesaj |
|---|---|---|---|---|---|---|---|
| 8 | %2 | %66 | **%99** | 0,41 | 0,01 | 20,3 | 561 |
| 8 | %5 | %40 | **%98** | 0,96 | 0,02 | 20,3 | 561 |
| 8 | %10 | %14 | **%94** | 1,96 | 0,08 | 20,3 | 561 |
| 8 | %10 burst | %42 | **%94** | 2,08 | 0,12 | 20,3 | 561 |
| 16 | %2 | %81 | %97 | 0,20 | 0,03 | 10,4 | 442 |
| 16 | %5 | %60 | %93 | 0,50 | 0,08 | 10,4 | 442 |
| 16 | %10 | %31 | %85 | 1,07 | 0,19 | 10,4 | 442 |
| 16 | %10 burst | %65 | %86 | 0,99 | 0,37 | 10,4 | 442 |
| 24 | %2 | %88 | %96 | 0,13 | 0,04 | 7,1 | 403 |
| 24 | %5 | %70 | %90 | 0,35 | 0,11 | 7,1 | 403 |
| 24 | %10 | %49 | %80 | 0,69 | 0,26 | 7,1 | 403 |
| 24 | %10 burst | %70 | %82 | 0,79 | 0,53 | 7,1 | 403 |
| 36 | %2 | %91 | %95 | 0,09 | 0,05 | 4,9 | 377 |
| 36 | %5 | %77 | %87 | 0,25 | 0,15 | 4,9 | 377 |
| 36 | %10 | %61 | %76 | 0,48 | 0,31 | 4,9 | 377 |
| 36 | %10 burst | %79 | %85 | 0,45 | 0,36 | 4,9 | 377 |

**Okuma:**
- Her kanalda en çok mesajı beklemeden tamamlayan CART, 8 token'lık paketle.
- Çerçeveyi dolduran TCP tarzı rakip (36 token): %2 kayıpta %91, %10 kayıpta %61. 8 token'lık CART aynı kanallarda %99 ve %94.
- Bedeli: 8 token'lık CART, 36 token'lık rakibe göre yaklaşık 4 kat çerçeve ve %49 fazla byte kullanıyor. Uydu IoT'de çerçeve sayısı yayın süresi ve enerji demek; bu yüzden karşılaştırmada çerçeve sayısı ve byte ayrıca raporlanmalı.
- Birkaç küçük paketi aynı çerçeveye koymak çerçeve sayısını düşürür. Ama o zaman bir çerçeve kaybı birkaç paketi birden götürür ve sonuç büyük pakete yaklaşır. Belirleyici olan, bir çerçeve kaybında mesajın ne kadarının gittiği.

## 5. Geçmiş (ölçüm)

Tek geçişte kurtarılan paket oranı. Parantez içinde, bütün kayıpların kurtarıldığı mesaj oranı.

| Paket | Kayıp | 0 token | 125 token | 250 token | 500 token |
|---|---|---|---|---|---|
| 8 | Tek | %89 | %96 | %97 | %96 |
| 8 | Burst 3 | %92 (%80) | %96 (%92) | %96 (%91) | %97 (%93) |
| 16 | Tek | %69 | %84 | %84 | %83 |
| 16 | Burst 3 | %63 (%44) | %77 (%64) | %78 (%67) | %79 (%70) |

- 125 token sonrasında kazanç 1-3 puan, 500 token'da model süresi ortanca 28 ms'den 39-40 ms'ye çıktı.
- Geçmişsiz durumda agent konuşmaları en çok kaybeden alan (8 token, tek kayıp: %99'dan %83'e). Destek mesajlarının geçmişi zaten yalnızca müşterinin sorusu.
- Ortalama mevcut geçmiş 345 token; 500 token'lık sınır çoğu mesajda bütün geçmişi kapsıyor.

## 6. Sınırlar

- Her paketin ayrı çerçevede gittiği ve kayıp ihtimalinin paket boyundan bağımsız olduğu varsayıldı. Gerçek uydu çerçevesi ve Sionna kayıp listeleriyle yeniden bakılmalı.
- Digest'lerin ulaştığı varsayıldı; digest'i de kaybolan paket kurtarılamaz. Küçük pakette digest'ler daha çok pakete dağıldığı için bu etki ayrıca ölçülmeli.
- FEC hesaba katılmadı. FEC'in de çerçeveyi dolduran hali [KARARLAR.md](../KARARLAR.md) 7. bölümde.
- Veri setlerinin sınırları [DENEY_2.md](DENEY_2.md) 8. bölümdekiyle aynı.
- Süreler T4'te ölçüldü.

## 7. Tekrar üretme

```bash
cd docs/deneyler/deney_3
colab new -s b1c --gpu T4
colab upload -s b1c ../../../data/deney_2/items.json /content/items.json
colab exec -s b1c -f 1_paket_boyu_ve_gecmis.py --timeout 0
colab download -s b1c /content/deney_3.json ../../../data/deney_3/deney_3.json
colab stop -s b1c
uv run --with numpy python 2_mesaj_hesabi.py
```

Ham çıktılar: `deney_3/sonuc_1.txt` (ölçüm), `deney_3/sonuc_2.txt` (mesaj düzeyi hesap), `data/deney_3/deney_3.json` (bütün denemeler, metin yok).
