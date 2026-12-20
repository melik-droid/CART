# Veri

## `deney_2/`

| Dosya | İçinde ne var? |
|---|---|
| `items.json` | 450 mesaj ve konuşma geçmişleri. `docs/deneyler/deney_2/1_veri.py` ile üretildi |
| `res.json` | Model, paket boyutu ve geçmiş denemeleri (metin yok) |
| `burst.json` | Art arda kayıp ve gönderme sırası denemeleri (metin yok) |
| `token.json` | Token dağıtımı denemeleri (metin yok) |

## `deney_3/`

| Dosya | İçinde ne var? |
|---|---|
| `deney_3.json` | Paket boyu ve geçmiş denemeleri (metin yok). Mesajlar `deney_2/items.json` dosyasından |

## `b2/`

Ana deneylerin konuşmaları (B2). Tasarım ve istatistik: `docs/GOREV_DAGILIMI.md`, B2 bölümü.

| Dosya | İçinde ne var? |
|---|---|
| `conversations.jsonl` | 80 konuşma × 12 mesaj. Her satır: `id`, `src` (`camel` veya `iot`), `split` (`tune` veya `final`), `messages`. Kurulum: `uv run --extra dev --with huggingface_hub python -m cart.recovery.build_dataset data/b2/conversations.jsonl data/b2/iot.jsonl` |
| `iot.jsonl` | 20 uydu IoT konuşması (`scenario`, `messages`). Bu proje için Claude tarafından yazıldı (19 Aralık 2026); senaryolar, isimler ve değerler kurgudur. Depoda henüz bir lisans dosyası yok; lisansını ekip belirleyecek. Raporda "LLM ile yazıldı" diye belirtilmeli. |

- `camel` konuşmaları [CAMEL AI Society](https://huggingface.co/datasets/camel-ai/ai_society) veri setinden (CC BY-NC 4.0, aşağıdaki tablo). En az 12 mesajlı ve ilk 12 mesajı ASCII olan konuşmalardan `random.Random(476)` ile 60 tanesi seçildi, ilk 12 mesajı alındı, boşluklar teke indirildi.

## `sionna/`

Uydu kanalı kayıp listeleri (A6), Sionna 2 ve OpenNTN ile üretildi. Nasıl: [DENEY_5.md](../docs/deneyler/DENEY_5.md).

- Dosya adı `hat_ortam_hız_sinyal.txt`. Baştaki `#` satırları ayarlar, sonrası zaman sırasıyla çerçeveler: `1` kayboldu, `0` geldi.
- Kullanım: `channel, link = load_trace("data/sionna/robust_rural_3kmh_-2dB.txt")` (`cart.sim.satellite`), ikisi birlikte `run(...)`'a verilir. Sionna kurulu olması gerekmez.

## `exact_etiketli.jsonl`

B3'ün (exact tespiti) ölçüm seti, 100 mesaj. Her satır: `src`, `text`, `exact` (metinde exact olması gereken farklı alt metinler; her bağımsız geçişi sayılır). Etiketler kurala bakılmadan, metin okunarak kondu.

- İlk 50 satır `deney_2/items.json` içinden seçildi (`random.Random(476)`, agent 17, serbest 17, destek 16); lisansları aşağıdaki tablodaki gibidir.
- Son 50 satır (`src = handwritten`) bu proje için elle yazıldı.

## Kaynaklar ve lisanslar

`items.json` aşağıdaki veri setlerinden seçilmiş 150'şer mesajdan oluşur. Değişiklikler: yalnızca 100-200 kelimelik İngilizce mesajlar seçildi, boşluklar teke indirildi, kelimelere bölünüp exact alanlar işaretlendi. Her parça kendi lisansıyla paylaşılır.

| `src` | Veri seti | Lisans |
|---|---|---|
| `agent` | [CAMEL AI Society](https://huggingface.co/datasets/camel-ai/ai_society) | CC BY-NC 4.0: kaynak gösterilir, ticari kullanım yok, araştırma amaçlı |
| `free` | [OpenAssistant OASST1](https://huggingface.co/datasets/OpenAssistant/oasst1) | Apache 2.0 |
| `support` | [Bitext Customer Support](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset) | CDLA-Sharing 1.0: aynı lisansla paylaşılır |

Final raporunda üç kaynağa da atıf verilmeli.
