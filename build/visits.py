#!/usr/bin/env python3
"""Заходы на сайт по дням для крошечного графика у счётчика (01.01.2027, Shinobi_Di).
GoatCounter отдаёт открыто только общее число; раз в сборку пишем его в data.json → visits = [["ГГГГ-ММ-ДД", всего к концу дня], …].
Без ключей и личных данных. Не ответил — оставляем прежнее."""
import json, re, datetime, urllib.request, urllib.error
from zoneinfo import ZoneInfo
U = 'https://shinobi-btc.goatcounter.com/counter/%2Fbtc-data%2F.json'
try:
    try: raw = urllib.request.urlopen(urllib.request.Request(U, headers={'User-Agent': 'btc-data robot'}), timeout=20).read()
    except urllib.error.HTTPError as e:
        if e.code != 404: raise
        raw = e.read()                       # 404 — счётчик включён, заходов ещё нет
    n = int(re.sub(r'\D', '', str(json.loads(raw)['count'])) or 0)
except Exception as e: print('заходы: счётчик не ответил', type(e).__name__, getattr(e, 'code', '')); raise SystemExit(0)
D = json.load(open('data.json')); V = D.get('visits') or []; d = datetime.datetime.now(ZoneInfo('Europe/Amsterdam')).strftime('%Y-%m-%d')
if V and V[-1][0] == d: V[-1][1] = max(n, V[-1][1])
else: V.append([d, max(n, V[-1][1] if V else 0)])
D['visits'] = V[-120:]; json.dump(D, open('data.json', 'w'), ensure_ascii=False, separators=(',', ':')); print('заходы:', V[-1])
