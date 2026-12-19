# CART: İş Planı

Projenin nerede olduğunu ve işlerin sırasını gösteren tek yer burasıdır. İşlerin ayrıntısı ve "bitti sayılır" koşulları [GOREV_DAGILIMI.md](GOREV_DAGILIMI.md) dosyasında, tasarım gerekçeleri [KARARLAR.md](KARARLAR.md) dosyasındadır.

**Roller:** A (protokol ve ağ) Alperen, B (kurtarma ve veri) Melik.

## Nasıl kullanılır?

- Herkes kendi listesini yukarıdan aşağıya yapar. Sıradaki iş bir şey bekliyorsa bir sonrakine geçer.
- Başlayınca durumu 🔄, "bitti sayılır" koşulu sağlanınca ✅ yap ve günlüğe tek satır ekle.
- Bir karar değişirse önce `KARARLAR.md` güncellenir.

Durumlar: ⬜ başlamadı · 🔄 sürüyor · ✅ bitti · ⛔ bekliyor

## Başlamadan önce (birlikte)

| Sıra | İş | Durum |
|---|---|---|
| 1 | Rolleri paylaşmak | ✅ |
| 2 | `recover` arayüzü | ✅ |
| 3 | Paket içeriği: token numarası | ✅ |
| 4 | Teslim ve bonus koşullarını öğrenmek (`KARARLAR.md` 14. bölüm) | ✅ |

## Alperen (A)

| Sıra | İş | Ne gerekir? | Durum |
|---|---|---|---|
| 1 | Kod iskeleti: klasörler, testler, bağımlılıklar | | ✅ |
| 2 | A1. Simülatör | Kod iskeleti | ✅ |
| 3 | A2. Packetizer ve paket formatı | Kod iskeleti | ⬜ |
| 4 | A3. Gönderici ve alıcı mantığı (sahte `recover` ile) | A1, A2 | ⬜ |
| 5 | A5. Ölçüm kaydı | A3 | ⬜ |
| 6 | A4. Rakipler: TCP tarzı, FEC, tek büyük paket | A3 | ⬜ |
| 7 | A6. Sionna kayıp listeleri (30 puanın parçası) | A1 | ⬜ |
| 8 | A7. CART + FEC | A4 | ⬜ |

## Melik (B)

| Sıra | İş | Ne gerekir? | Durum |
|---|---|---|---|
| 1 | B1c. Daha büyük paketlerin ölçümü: 8, 16, 24 token | | ✅ |
| 2 | B3. Exact alan tespiti | | ✅ |
| 3 | B4. LM modülü | | ⬜ |
| 4 | B5. Aday arama ve digest kontrolü | B4 | ⬜ |
| 5 | B2. Mesaj veri seti | B3 | ⬜ |
| 6 | B8. UDP sürücüsü ve demo | A3 | ⬜ |
| 7 | B7. Analiz ve grafik kodu | A5 | ⬜ |

## Buluşma noktaları (birlikte)

| Sıra | İş | Ne gerekir? | Durum |
|---|---|---|---|
| 1 | **Sunumun hikâyesi:** problem, fikir, gelecek vizyonu ve slayt sırası | | ⬜ |
| 2 | **Entegrasyon:** sahte `recover` yerine gerçeği takılır, CART uçtan uca çalışır | A3, B5 | ⬜ |
| 3 | **Ana deneyler:** CART, rakipler ve CART + FEC; sonuç grafikleri | Entegrasyon, A4-A7, B2, B7 | ⬜ |
| 4 | **Rapor:** Overleaf'te, IEEE LaTeX formatında | Ana deneyler | ⬜ |
| 5 | **Sunumun son hali ve prova** (25 dakika, demo dahil) | Ana deneyler, B8 | ⬜ |
| 6 | **MS Teams'e yükleme:** sunum, belgeler, kod | Hepsi | ⬜ |

**Zaman kalırsa:** B6 confidence eşiği, uyarlamalı akış.

## Biten işler

- Proposal ve tasarım kararları
- B1. Ön deney: model, paket boyutu, geçmiş (Melik)
- B1b. İkinci deney: çoklu kayıp, burst, gönderme sırası, token dağıtımı (Alperen)

## Açık sorular

Cevaplanınca buradan silinir; sonuç bir kararsa `KARARLAR.md` dosyasına yazılır.

- Sunum ve rapor hangi dilde olacak?
- Mesajların dili (öneri: İngilizce) ve asıl deneylerin veri kaynağı.
- Ana senaryonun veri hızı kaç olacak? Düşük hızda küçük paketin ek süresi CART'ın kazancını silebilir (`KARARLAR.md` 8. bölüm).
- Bir çerçeveye, her birinin digest'i ayrı 3 küçük paket konsun mu? Hesapla çerçeve sayısı 20'den 7'ye iner; kurtarma oranı ölçülmedi.
- Uydu çerçeve boyutunun (85 B) 3GPP standardından doğrulanması.

## Günlük

En yeni kayıt en üstte.

| Tarih | Kim | Ne oldu? |
|---|---|---|
| 19 Aralık 2026 | Alperen | A1 simülatörü bitti (`src/cart/sim/`). Küçük paketlerin düşük veri hızında çok süre tuttuğu görüldü, iki açık soru eklendi. |
| 19 Aralık 2026 | Melik | B3 bitti: `ModernBertTokenizer` (`tokenize_message`, `decode`) ve exact kuralları `src/cart/recovery/` içinde. 100 mesajlık elle etiketlenmiş sette exact karakterlerin %0,4'ü kaçırıldı (yalnızca rakamsız ID). Arayüz bölümü `tokenize_message` ve `decode` ile güncellendi. |
| 18 Aralık 2026 | Alperen | Kod iskeleti kuruldu: `src/cart/`, testler, arayüz (`interface.py`) ve sahte tokenizer ile `recover` (`fakes.py`). |
| 18 Aralık 2026 | Melik | Üçüncü deney (paket boyu ve geçmiş) ölçüldü: [DENEY_3.md](deneyler/DENEY_3.md). 8 token'lık paket seçildi. |
| 17 Aralık 2026 | Alperen, Melik | Pakete metin yerine token numarası konmasına karar verildi, paket formatının ilk hali yazıldı. |
| 17 Aralık 2026 | Alperen | Teslim ve bonus koşulları netleşti: asıl iş 25 dakikalık konsept sunumu, Sionna ve implementasyon 30, IEEE LaTeX formatında rapor 20 puan. Konferansa katılınmayacak. |
| 17 Aralık 2026 | Alperen, Melik | Roller paylaşıldı (A Alperen, B Melik). Dolu çerçeveli rakip ve CART + FEC ana plana alındı, `recover` arayüzü onaylandı. |
| 17 Aralık 2026 | Alperen | UDP ve demonun B rolüne geçmesi onaylandı. Bu plan oluşturuldu. |
| 17 Aralık 2026 | Alperen | İkinci deney bitti, kararlar güncellendi: [DENEY_2.md](deneyler/DENEY_2.md) |
| 17 Aralık 2026 | Melik | Ön deney bitti, ModernBERT large seçildi: [DENEY_1.md](deneyler/DENEY_1.md) |
