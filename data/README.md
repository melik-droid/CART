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

## Kaynaklar ve lisanslar

`items.json` aşağıdaki veri setlerinden seçilmiş 150'şer mesajdan oluşur. Değişiklikler: yalnızca 100-200 kelimelik İngilizce mesajlar seçildi, boşluklar teke indirildi, kelimelere bölünüp exact alanlar işaretlendi. Her parça kendi lisansıyla paylaşılır.

| `src` | Veri seti | Lisans |
|---|---|---|
| `agent` | [CAMEL AI Society](https://huggingface.co/datasets/camel-ai/ai_society) | CC BY-NC 4.0: kaynak gösterilir, ticari kullanım yok, araştırma amaçlı |
| `free` | [OpenAssistant OASST1](https://huggingface.co/datasets/OpenAssistant/oasst1) | Apache 2.0 |
| `support` | [Bitext Customer Support](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset) | CDLA-Sharing 1.0: aynı lisansla paylaşılır |

Final raporunda üç kaynağa da atıf verilmeli.
