# btc-data

Робот-сборщик данных для «BTC Карта Цикла» (Shinobi_Di + Kairos).

Каждую ночь (01:20 UTC) GitHub сам запускает `collect.py` и складывает свежие данные в папку `data/`:

| Файл | Что | Источник |
|---|---|---|
| `btc_daily.csv` | дневные свечи BTC с 2014 года | Bitstamp |
| `btc_4h.csv` | 4-часовые свечи за ~120 дней | Bitstamp |
| `funding_okx.csv` | фандинг бессрочного фьючерса | OKX |
| `oi_okx_daily.csv` | открытый интерес и объём | OKX |
| `long_short_okx_daily.csv` | соотношение лонг/шорт аккаунтов | OKX |
| `fred_*.csv` | доходности, реальная ставка, доллар, ставка ФРС | FRED |
| `stablecoins_total.csv` | капитализация стейблкоинов | DefiLlama |
| `etf_flows_farside.csv` | потоки спотовых BTC-ETF по фондам | Farside |
| `delta_binance_daily.csv` | настоящая дельта спота и фьючерсов (taker buy), $ | Binance архив |
| `status.json` | что сработало в последнем запуске, что нет | — |

Ключ FRED лежит только в секретах репозитория (`FRED_KEY`), в коде его нет.
Запустить вручную: вкладка **Actions** → «Сбор данных BTC» → **Run workflow**.
