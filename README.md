# CART: Context-Aware Recovery Transport for AI Agents

AI agent'lar arasındaki metin mesajları için bir transport protokolü. Paket kaybolunca hemen yeniden istemek yerine, alıcıdaki küçük bir dil modeli eksik metni tahmin eder. Tahmin, göndericinin yolladığı kısa hash ile tutarsa kabul edilir, tutmazsa paket yeniden istenir.

CSE 476/575, Fall 2026. Ekip: Yusuf Alperen Çelik, Melik Ahmet Caymazoğlu.

## Nereye bakmalı?

| Sorun | Dosya |
|---|---|
| **Şu an neredeyiz, sırada ne var?** | [docs/IS_PLANI.md](docs/IS_PLANI.md) |
| Neye, neden karar verdik? | [docs/KARARLAR.md](docs/KARARLAR.md) |
| Bir işin ayrıntısı ne, ne zaman bitmiş sayılır? | [docs/GOREV_DAGILIMI.md](docs/GOREV_DAGILIMI.md) |
| Deneylerde ne bulduk? | [docs/deneyler/](docs/deneyler/): [1](docs/deneyler/DENEY_1.md), [2](docs/deneyler/DENEY_2.md), [3](docs/deneyler/DENEY_3.md) |
| Hocaya verilen öneri | [CSE476_CART_Team_Proposal.pdf](CSE476_CART_Team_Proposal.pdf) |

Projeye yeni bakan biri önce bu sayfayı, sonra `IS_PLANI.md` dosyasını okumalı.

## Klasörler

- `docs/`: yaşayan belgeler. Değiştikçe güncellenir.
- `docs/deneyler/`: biten deneylerin raporu, kodu ve ham çıktıları. Sonradan değiştirilmez.
- `data/`: veri setleri ve ham sonuçlar. Kaynaklar ve lisanslar: [data/README.md](data/README.md).
