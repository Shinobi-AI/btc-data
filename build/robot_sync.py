"""
Синхронизация страницы с роботом-сборщиком (Kairos, 06.12.2026).
Берёт свежие файлы из репозитория Shinobi-AI/btc-data (папка data/) и переносит их в data.json страницы:
свечи (Bitstamp), 4ч, потоки ETF по фондам (Farside), макро помесячно (FRED), деривативы (OKX), стейблкоины (DefiLlama).
Запуск: python3 robot_sync.py /путь/к/btc-data  (из папки, где лежит data.json).
Правило: история ETF до последних 5 дней не переписывается — бэктесты не должны «плыть»; новое дописывается.
"""
import csv, json, sys, subprocess, statistics as st, datetime as dt
R = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/btc-data'
subprocess.run(['git', '-C', R, 'pull', '-q', '--ff-only'], check=False)
def rd(name):
    with open(f'{R}/data/{name}') as f:
        r = csv.reader(f); h = next(r); return h, [x for x in r if x]
D = json.load(open('data.json'))
log = []
# 1) дневные свечи: H/L/C по Bitstamp, объём — наш масштаб (млрд $), для новых дней пересчёт из объёма Bitstamp
_, bs = rd('btc_daily.csv'); B = {r[0]: r for r in bs}
ours = {r[0]: r for r in D['day']}
k = [ours[d][4] / (float(B[d][5]) * float(B[d][4]) / 1e9) for d in ours if d in B and ours[d][4] and float(B[d][5]) > 0]
kv = st.median(k) if k else 10
first = D['day'][0][0]
new = []
for d in sorted(B):
    if d < first: continue
    if d >= dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d'): continue  # незакрытый день не берём: сигналы только по закрытым свечам
    o, h, l, c, v = B[d][1:6]
    vol = ours[d][4] if d in ours and ours[d][4] else round(float(v) * float(c) / 1e9 * kv, 2)
    new.append([d, round(float(h)), round(float(l)), round(float(c)), vol])
added = [r[0] for r in new if r[0] not in ours]
D['day'] = new; log.append(f'свечи: {len(new)} дн., новые {added}, последняя {new[-1]}')
# 2) 4-часовые
_, h4 = rd('btc_4h.csv')
D['h4'] = [[r[0], round(float(r[2])), round(float(r[3])), round(float(r[4])), None] for r in h4][-540:]
# 3) потоки ETF (Farside): дописываем новые дни и переписываем последние 5
hdr, fl = rd('etf_flows_farside.csv'); ix = {n: i for i, n in enumerate(hdr)}
E = {d: v for d, v in D['etf']}; I = {d: v for d, v in D['ibit']}
last_old = max(E); cut = sorted(E)[-5]
for r in fl:
    d = r[0]
    if d < '2024-01-11' or r[ix['Total']] == '': continue
    if d < cut: continue   # прошлое не трогаем (Farside включает праздники США с нулём — они исказили бы сглаживание)
    if d not in E and d <= last_old: continue
    tot = float(r[ix['Total']]); E[d] = tot
    if r[ix.get('IBIT', 1)] != '': I[d] = float(r[ix['IBIT']])
    D['funds'][d] = {n: float(r[ix[n]]) for n in hdr[1:-1] if r[ix[n]] not in ('', '0.0', '0')}
    fe = next((x for x in D['flows'] if x['d'] == d), None)
    if fe is None: D['flows'].append({'d': d, 'etf_m': tot, 'etf_ytd_b': None, 'stable30_b': None, 'src': 'Farside (робот btc-data)'})
    else: fe['etf_m'] = tot
D['etf'] = sorted([[d, v] for d, v in E.items()]); D['ibit'] = sorted([[d, v] for d, v in I.items()])
D['flows'].sort(key=lambda x: x['d'])
log.append(f'ETF: последний {D["etf"][-1]}, IBIT {D["ibit"][-1]}')
# 4) стейблкоины: изменение за 30 дней, млрд $
_, sc = rd('stablecoins_total.csv'); S = {r[0]: float(r[1]) for r in sc}; ks = sorted(S)
s30 = round((S[ks[-1]] - S[ks[-31]]) / 1e9, 2)
D['flows'][-1]['stable30_b'] = s30
# 5) макро помесячно (среднее по дням, как GS10/TWEXBGSMTH) + решения ФРС по DFF
def monthly(name, col):
    _, rows = rd(name); m = {}
    for d, v in rows: m.setdefault(d[:7], []).append(float(v))
    return {k: round(sum(v) / len(v), 2) for k, v in m.items()}
y = monthly('fred_DGS10.csv', 'DGS10'); u = monthly('fred_DTWEXBGS.csv', 'DTWEXBGS')
this_m = dt.date.today().strftime('%Y-%m')
for k_, v in y.items():
    if k_ >= '2023-06' and k_ < this_m: D['macro2']['y10'][k_] = v
for k_, v in u.items():
    if k_ >= '2023-06' and k_ < this_m: D['macro2']['usd'][k_] = v
_, ff = rd('fred_DFF.csv'); prev = None
for d, v in ff:
    v = float(v)
    lastf = dt.date.fromisoformat(D['macro2']['fed'][-1][0])
    if prev is not None and abs(v - prev) >= 0.2 and dt.date.fromisoformat(d) > lastf + dt.timedelta(days=5):
        D['macro2']['fed'].append([d, round(D['macro2']['fed'][-1][1] + (0.25 if v > prev else -0.25), 3)])
    prev = v
_, g = rd('fred_DGS10.csv'); _, ti = rd('fred_DFII10.csv')
D['macro2']['daily'] = {'y10': g[-1], 'real10': ti[-1], 'usd': rd('fred_DTWEXBGS.csv')[1][-1], 'dff': ff[-1]}
log.append(f'макро: 10л {g[-1]}, реальная {ti[-1]}, доллар {D["macro2"]["daily"]["usd"]}')
# 5б) 28.12 (266): баланс ФРС — крест 50/100 недель для вкладки «Макро» (build/fedx.py)
try:
    import fedx; D['macro2']['fedx'] = fedx.build(R); log.append(f'ФРС: {D["macro2"]["fedx"]["w"][-1]}, кресты {[(x["d"], x["dir"]) for x in D["macro2"]["fedx"]["x"]][-2:]}')
except Exception as e: log.append(f'ФРС: не собран ({e})')
# 5в) 28.12 (270): параллели макро ↔ BTC по неделям с 2016 — фоны графика «Экономика → BTC» и вывод на плашке (build/macpar.py)
try:
    import macpar; D['macro2']['par'] = macpar.build(D, R); log.append(f'параллели: {len(D["macro2"]["par"]["w"])} нед., сейчас {D["macro2"]["par"]["w"][-1][:5]}')
except Exception as e: log.append(f'параллели: не собраны ({e})')
# 6) деривативы (OKX)
_, fu = rd('funding_okx.csv'); _, oi = rd('oi_okx_daily.csv'); _, ls = rd('long_short_okx_daily.csv')
fr = [float(r[1]) for r in fu]
D['deriv'] = {'d': oi[-1][0], 'funding_last': fr[-1], 'funding_7d': round(sum(fr[-21:]) / len(fr[-21:]), 8),
              'oi_usd': float(oi[-1][1]), 'oi_chg7d': round(float(oi[-1][1]) / float(oi[-8][1]) - 1, 4),
              'ls': float(ls[-1][1]), 'ls_30d': round(sum(float(r[1]) for r in ls[-30:]) / 30, 2), 'src': 'OKX (робот btc-data)'}
log.append(f'деривативы: {D["deriv"]} · стейблкоины 30д {s30} млрд $')

# ---- 1в. Принудительные продавцы («Игра на понижение»): реализованная цена, майнеры, держатели ETF, кредитные условия ----
def _stress():
    import csv as _c
    def rows(n):
        with open(f'{R}/data/{n}') as f:
            r = _c.reader(f); hd = next(r); return hd, [x for x in r if x]
    hd, cm = rows('coinmetrics_btc.csv'); I = {k: i for i, k in enumerate(hd)}
    last = cm[-1]; px = float(last[I['PriceUSD']]); mv = float(last[I['CapMVRVCur']]); rp = px / mv
    hr = [float(x[I['HashRate']]) for x in cm[-60:]]; rib = sum(hr[-30:]) / 30 < sum(hr) / 60
    hp_now = float(last[I['IssTotUSD']]) / float(last[I['HashRate']]); y = cm[-366]; hp_y = float(y[I['IssTotUSD']]) / float(y[I['HashRate']])
    # первый день ниже реализованной цены в текущем эпизоде
    k = len(cm) - 1
    while k > 0 and float(cm[k][I['CapMVRVCur']]) < 1: k -= 1
    below_since = cm[k + 1][0] if mv < 1 else None
    _, ef = rows('etf_flows_farside.csv'); _, bd = rows('btc_daily.csv'); pr = {x[0]: float(x[4]) for x in bd}
    usd = btc = 0; peak = 0
    for x in ef:
        t = x[-1]
        if t in ('', '-') or x[0] not in pr: continue
        v = float(t) * 1e6; usd += v; btc += v / pr[x[0]]; peak = max(peak, btc)
    _, nf = rows('fred_NFCI.csv'); _, ic = rows('fred_ICSA.csv')
    icv = [float(x[1]) for x in ic[-27:]]
    return {'d': last[0], 'px': round(px), 'rp': round(rp), 'mvrv': round(mv, 3), 'below_since': below_since,
            'ribbon': bool(rib), 'hp365': round(hp_now / hp_y - 1, 3),
            'etf_cost': round(usd / btc), 'etf_pl_b': round((pr[ef[-1][0]] * btc - usd) / 1e9, 1), 'etf_btc': round(btc), 'etf_btc_off_peak': round(peak - btc),
            'nfci': float(nf[-1][1]), 'nfci_d': nf[-1][0], 'icsa_vs_min26': round(icv[-1] / min(icv) - 1, 3), 'icsa_d': ic[-1][0]}
try:
    D['stress'] = _stress(); print('стресс:', D['stress'])
except Exception as e:
    print('стресс: ошибка', e)

try:
    import stress_index; D['stress_idx'] = stress_index.build(R, D)
    print('индекс стресса:', D['stress_idx']['d'][-1], 'быстрая', D['stress_idx']['f'][-1], 'медленная', D['stress_idx']['s'][-1])
except Exception as e:
    print('индекс стресса: ошибка', e)

# ФАНДИНГ ПО ДНЯМ (06.12.2026, счёт E — лонг-сторона капитуляции): Binance (data.binance.vision, сумма трёх ставок за UTC-день)
# с 2020 года; последние дни, которых ещё нет в архиве Binance, — из OKX (только полные дни с тремя ставками). Знак совпадает в 81 из 89 общих дней.
try:
    import csv as _c
    fb = {r[0]: float(r[1]) for r in _c.reader(open(f'{R}/data/binance_funding_daily.csv')) if r[0][:1] == '2'}
    fo = {}
    for r in _c.reader(open(f'{R}/data/funding_okx.csv')):
        if r[0][:1] == '2': fo.setdefault(r[0][:10], []).append(float(r[1]))
    today = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d')
    for k, v in fo.items():
        if k not in fb and len(v) == 3 and k < today: fb[k] = sum(v)
    D['funding'] = [[k, round(fb[k], 7)] for k in sorted(fb) if k < today]
    print('фандинг:', len(D['funding']), 'дней, последний', D['funding'][-1])
except Exception as e:
    print('фандинг: ошибка', e)

D['robot'] = {'synced': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC'), 'status': json.load(open(f'{R}/data/status.json'))}
json.dump(D, open('data.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('\n'.join(log))
