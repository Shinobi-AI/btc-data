#!/usr/bin/env python3
"""Заходы на сайт для счётчика и таблички под ним (01.01.2027, Shinobi_Di). Запускается раз в сборку.
data.json → visits = [["ГГГГ-ММ-ДД", всего к концу дня], …] и visitx = {t, tabs, stay, refs, loc, dev}.
Открытые числа GoatCounter берём без ключа. Откуда пришли, страны и устройства — только с ключом GC_TOKEN (секрет GitHub,
право «Read statistics»); нет ключа — этих строк просто нет. Только суммы: ни имён, ни адресов. Не ответил — оставляем прежнее."""
import json, os, re, time, datetime, urllib.request, urllib.error, urllib.parse
from zoneinfo import ZoneInfo
B = 'https://shinobi-btc.goatcounter.com'; K = os.environ.get('GC_TOKEN', '').strip()
TABS = ['map', 'sim', 'mac', 'kai', 'how', 'sig', 'book', 'rp', 'fc', 'news', 'w4']

def get(u, key=False):
    h = {'User-Agent': 'btc-data robot', 'Content-Type': 'application/json'}
    if key: h['Authorization'] = 'Bearer ' + K
    time.sleep(.4)
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(B + u, headers=h), timeout=20).read())
    except urllib.error.HTTPError as e:
        if e.code == 404 and not key: return {'count': '0'}      # счётчик включён, такой страницы ещё не открывали
        raise
# 01.01 (324): общее число застряло на самом первом ответе «0». Ответы у GoatCounter хранятся отдельно для каждой даты начала,
# поэтому раз в полчаса просим с другой даты до открытия сайта: сумма та же, а старый ответ не мешает. Чаще не дёргаем.
def since(): return (datetime.date(2020, 1, 1) + datetime.timedelta(days=int(time.time() // 1800) % 2000)).isoformat()
def num(p): return int(re.sub(r'\D', '', str(get('/counter/' + urllib.parse.quote(p, safe='') + '.json?start=' + since())['count'])) or 0)

try: n = num('/btc-data/')
except Exception as e: print('заходы: счётчик не ответил', type(e).__name__, getattr(e, 'code', '')); raise SystemExit(0)
now = datetime.datetime.now(ZoneInfo('Europe/Amsterdam')); d = now.strftime('%Y-%m-%d')
D = json.load(open('data.json')); V = D.get('visits') or []; X = D.get('visitx') or {}
if V and V[-1][0] == d: V[-1][1] = max(n, V[-1][1])
else: V.append([d, max(n, V[-1][1] if V else 0)])
try: X['tabs'] = {k: v for k in TABS if (v := num('tab/' + k))}; X['stay'] = num('stay/1m'); X['from'] = {k: v for k in ('telegram', 'tiktok', 'search', 'site', 'direct') if (v := num('from/' + k))}; X['t'] = now.strftime('%d.%m %H:%M')
except Exception as e: print('вкладки: не ответил', type(e).__name__, getattr(e, 'code', ''))
if K:
    for f, page in (('loc', 'locations'), ('dev', 'sizes')):
        try: X[f] = [[str((s.get('id') if f == 'loc' and len(s.get('id') or '') == 2 else s.get('name')) or '')[:40], int(s['count'])] for s in get(f'/api/v0/stats/{page}?start=2027-01-01&limit=6', True)['stats'] if s.get('count')]
        except Exception as e: print(f, 'не получено:', type(e).__name__, getattr(e, 'code', ''))
D['visits'] = V[-120:]; D['visitx'] = X; json.dump(D, open('data.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('заходы:', V[-1], '| вкладок:', len(X.get('tabs') or {}), '| ключ:', 'есть' if K else 'нет')
