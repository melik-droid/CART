# CART: Context-Aware Recovery Transport for AI Agents

AI agent'lar arasındaki metin mesajları için bir transport protokolü. Paket kaybolunca hemen yeniden istemek yerine, alıcıdaki küçük bir dil modeli eksik metni tahmin eder. Tahmin, göndericinin yolladığı kısa hash ile tutarsa kabul edilir, tutmazsa paket yeniden istenir.

CSE 476/575, Fall 2026. Ekip: Yusuf Alperen Çelik, Melik Ahmet Caymazoğlu.

## Nereye bakmalı?

| Sorun | Dosya |
|---|---|
| **Şu an neredeyiz, sırada ne var?** | [docs/IS_PLANI.md](docs/IS_PLANI.md) |
| Neye, neden karar verdik? | [docs/KARARLAR.md](docs/KARARLAR.md) |
| Bir işin ayrıntısı ne, ne zaman bitmiş sayılır? | [docs/GOREV_DAGILIMI.md](docs/GOREV_DAGILIMI.md) |
| Deneylerde ne bulduk? | [docs/deneyler/](docs/deneyler/): [1](docs/deneyler/DENEY_1.md), [2](docs/deneyler/DENEY_2.md), [3](docs/deneyler/DENEY_3.md), [4](docs/deneyler/DENEY_4.md), [5](docs/deneyler/DENEY_5.md), [6](docs/deneyler/DENEY_6.md), [7](docs/deneyler/DENEY_7.md) |
| Sunumda ve raporda ne anlatacağız? | [docs/SUNUM.md](docs/SUNUM.md) |
| Hocaya verilen öneri | [CSE476_CART_Team_Proposal.pdf](CSE476_CART_Team_Proposal.pdf) |

Projeye yeni bakan biri önce bu sayfayı, sonra `IS_PLANI.md` dosyasını okumalı.

## Klasörler

- `docs/`: yaşayan belgeler. Değiştikçe güncellenir.
- `docs/deneyler/`: biten deneylerin raporu, kodu ve ham çıktıları. Sonradan değiştirilmez.
- `data/`: veri setleri ve ham sonuçlar. Kaynaklar ve lisanslar: [data/README.md](data/README.md).
- `sunum/`: slaytlar (`.pptx`, `.pdf`) ve konuşmacı notları. `kaynak/` slaytları üreten koddur.
- `report/`: final raporu (İngilizce, IEEE LaTeX). Açılacak dosya `main.tex`.
- `src/cart/`: kod. `tests/`: testler.

## Kod

| Klasör | İçinde ne var? | Kim? |
|---|---|---|
| `src/cart/interface.py` | A ile B arasındaki arayüz ve digest fonksiyonları | Birlikte |
| `src/cart/fakes.py` | B'nin kodu hazır olana kadar kullanılan sahte tokenizer ve `recover` | Alperen |
| `src/cart/sim/` | Simülatör (A1), çekirdeği simülatörde çalıştıran sürücü, deney koşucusu ve ölçüm kaydı (A5), Sionna ile uydu kayıp listeleri (A6) | Alperen |
| `src/cart/core/` | Paket formatı, packetizer, gönderici ve alıcı (A2, A3) | Alperen |
| `src/cart/baselines/` | TCP tarzı, FEC, tek büyük paket, CART + FEC (A4, A7) | Alperen |
| `src/cart/recovery/` | Tokenizer, exact alanlar, LM, aday arama (B3-B5) | Melik |
| `src/cart/udp/` | UDP sürücüsü ve demo (B8) | Melik |

Kurulum ve testler (Python 3.11 veya üstü):

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"   # LM de gerekiyorsa: ".[dev,lm]"
.venv/bin/pytest
```

`uv` kullanan için: `uv run --extra dev pytest`.

Demo (üç terminalde, UDP üzerinden; ayrıntı `docs/GOREV_DAGILIMI.md` B8):

```bash
.venv/bin/python -m cart.udp.proxy --loss 0.1 --rtt 600
.venv/bin/python -m cart.udp.agent B --lm none --script iot-00
.venv/bin/python -m cart.udp.agent A --lm none --script iot-00   # CART + FEC varsayılan; gerçek LM: --lm real --cache lm.sqlite (iki agent aynı --method ve --lm ile)
```

Sunum demosu, tek komutla: `.venv/bin/python -m cart.udp.demo`, sonra `http://127.0.0.1:8080/` (gerçek model için `.[lm]` kurulu olmalı; ayrıntı `docs/GOREV_DAGILIMI.md` B11). Aynısı elle (B8b): `python -m cart.udp.web`, proxy'ye `--mode selected --viewer 9100 --control 9102`, agent'lara `--step --viewer 9100 --control 9101` (A) ve `9103` (B) eklenir; sayfa `http://127.0.0.1:8080/`.
