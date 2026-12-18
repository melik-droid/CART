# CART: Claude için talimatlar

Bu depoda iki kişi (Alperen ve Melik) kendi Claude ajanlarıyla çalışıyor. Projenin özeti ve dosya haritası: @README.md

## İşe başlarken

1. `docs/IS_PLANI.md` dosyasını oku: güncel durum, açık sorular ve günlük orada.
2. Tasarımla ilgili bir işse `docs/KARARLAR.md` içindeki ilgili bölümü oku. Verilmiş kararı kullanıcıya sormadan değiştirme.
3. Yapacağın işin "bitti sayılır" koşuluna `docs/GOREV_DAGILIMI.md` içinden bak.

## İş bitince

- `docs/IS_PLANI.md` içinde işin durumunu güncelle, günlüğe tek satır ekle.
- Bir karar değiştiyse gerekçesiyle `docs/KARARLAR.md` dosyasına yaz.
- Yeni deney: rapor `docs/deneyler/DENEY_N.md`, kod ve ham çıktı `docs/deneyler/deney_N/`.

## Kurallar

- **Her bilgi tek yerde durur.** Başka dosyada gerekiyorsa kopyalama, bağlantı ver. Yeni `.md` açmadan önce mevcut dosyalardan birine sığıp sığmadığına bak.
- Biten deney raporlarının sonuçlarını değiştirme. Yeni bulgu yeni deney raporuna yazılır.
- Ölçüm, hesap ve varsayımı açıkça ayır. Ön deney sayıları final raporuna girmez.
- **Kod:** isimler ve yorumlar İngilizce. Her yeni davranış için test yazılır; iş bitmeden `pytest` geçmeli.
- `src/cart/core/` içinde `sleep`, socket veya sistem saati kullanılmaz; aynı kod hem simülatörde hem UDP'de çalışır.
- `src/cart/interface.py` iki tarafın ortak sözleşmesidir; değişiklik gerekiyorsa önce kullanıcıya söyle.
- Dışarıdan yeni veri eklerken lisansını kontrol et ve `data/README.md` dosyasına yaz.
- Belgeler sade Türkçe yazılır, teknik terimler İngilizce kalır.
- Diğer kişinin rolündeki bir dosyayı değiştireceksen önce kullanıcıya söyle.
