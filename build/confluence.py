# 17.12.2026 — СОВОКУПНОСТЬ ФАКТОРОВ (идея Shinobi_Di: «дешёвые деньги попутного ветра пойдут в ETF — брать совокупность в анализ»).
# НАБЛЮДЕНИЕ, НЕ ФИЛЬТР: на сигналы, вход, риск и состав фаворита не влияет (закон, З1).
# Проверка 17.12 на данных с 2024: после ▲ компаса приток ETF за 30 дней не выше обычного (+1,3 млрд против базы +2,1);
# у ★-сделок реплея «ветер и ETF по направлению» +0,69R (n 20) против +0,56R у остальных — интервалы пересекаются.
# Поэтому ведём журнал наперёд: каждая живая ★-сделка с 17.12 получает метки (ветер, ETF за 5 дней, отпечаток 4Ч)
# на день сигнала, без заглядывания вперёд. Решение — после 10–15 живых сделок, только новой версией правил.
import json, csv, bisect

FROM = '2026-12-17'

def load_etf(path='../data/etf_flows_farside.csv'):
    F = {}
    for r in csv.DictReader(open(path)):
        try: F[r['date']] = float(r['Total'])
        except (ValueError, TypeError, KeyError): pass
    return F

def etf5(F, fd, d):
    # сумма потоков за 5 торговых дней СТРОГО до дня d ($ млн); пустые дни (0.0 — ещё не опубликовано) пропускаем
    i = bisect.bisect_left(fd, d); xs = [F[x] for x in fd[:i] if F[x] != 0.0][-5:]
    return round(sum(xs), 1) if len(xs) == 5 else None

def wind_at(H, d):
    dates = [r[0] for r in H]; i = bisect.bisect_right(dates, d) - 1
    return H[i][5] if i >= 0 else None

def zone_at(H, d):
    # 17.12 (38): зона «лёгкости денег» на день d: 1 — выше нуля (деньги дешёвые), −1 — ниже нуля (дорогие)
    dates = [r[0] for r in H]; i = bisect.bisect_right(dates, d) - 1
    if i < 0 or H[i][1] is None: return None
    return 1 if H[i][1] > 0 else -1

def print_at(P, d):
    # последний отпечаток 4Ч, найденный до конца дня d (по UTC), и его статус на тот момент не важен — важна сторона и ср. цена
    I = [z for z in P if z['t'][:10] <= d]
    if not I: return None
    z = I[-1]; return {'t': z['t'], 'side': z['side'], 'avg': z.get('avg'), 'status': z.get('status')}

def tag(dr, w, e, p):
    # совпадает ли фактор с направлением сделки: 1 — по направлению, −1 — против, 0 — нейтрально/нет данных
    s = lambda v: 0 if not v else (1 if v > 0 else -1)
    pw = s(w) * dr; pe = s(e) * dr
    pp = 0 if not p else ((1 if p['side'] == 'покупатель' else -1) * dr)
    return {'ветер': pw, 'etf': pe, 'отпечаток': pp, 'за': sum(x > 0 for x in (pw, pe, pp)), 'против': sum(x < 0 for x in (pw, pe, pp))}

def flow_at(D, d):
    # 28.12 (268): «течение» — годовой горизонт двух осей макро (build/fedx.py: ставка ФРС за 12 мес. и баланс ФРС 50/100 недель).
    # Обе оси за рост → 1, обе против → −1, разошлись → 0. Метка в журнал наперёд — в «за/против» не входит, решение после 10–15 сделок.
    P = ((D.get('macro2') or {}).get('fedx') or {}).get('periods') or []
    xs = [x for x in P if x['a'] <= d]
    if not xs: return None
    x = xs[-1]; return x['p'] if x['p'] == x['q'] and x['p'] != 0 else 0

def cycles(H):
    # 17.12 (37): периоды наблюдения = макро-ЦИКЛЫ (колонка 8 истории компаса: 1 — деньги дешевеют, −1 — дорожают), а не дневной
    # «ветер»: ветер с 2024 переключался 113 раз (дрожит), цикл — 16 раз (~раз в 2 месяца). Цикл сменился — период закрыт, итог.
    out = []
    for r in H:
        c = r[8] if len(r) > 8 else None
        if c is None: continue
        if not out or out[-1]['dir'] != c:
            if out: out[-1]['to'] = r[0]
            out.append({'dir': c, 'from': r[0], 'to': None})
    return out

def cyc_at(H, d):
    dates = [r[0] for r in H]; i = bisect.bisect_right(dates, d) - 1
    return H[i][8] if i >= 0 and len(H[i]) > 8 else None

def periods(H, J, P):
    # только циклы, пересекающиеся с журналом (с FROM); в каждом — ★-сделки и отпечатки этого цикла и итог
    out = []
    for c in cycles(H):
        if c['to'] and c['to'] <= FROM: continue
        inn = lambda d: d >= c['from'] and (c['to'] is None or d < c['to'])
        tr = [x for x in J if inn(x['sd'])]; pr = [{**z, 'zone': zone_at(H, z['t'][:10])} for z in P if inn(z['t'][:10]) and z['t'][:10] >= '2026-12-16']
        done = [x for x in tr if x.get('pnl') is not None and x['how'] != 'открыта']; pd = [z for z in pr if z.get('r') is not None]
        # внутри цикла — разбивка по зоне (выше/ниже нуля): 4 состояния ▲/▼ × выше/ниже 0
        zs = {}
        for x in done:
            k = 'выше 0' if x.get('zone') == 1 else 'ниже 0'; zs.setdefault(k, [0, 0.0]); zs[k][0] += 1; zs[k][1] = round(zs[k][1] + x['pnl'], 2)
        out.append({**c, 'zones': zs, 'trades': len(tr), 'trades_closed': len(done), 'pnl': round(sum(x['pnl'] for x in done), 2) if done else None,
                    'за_больше': sum(1 for x in done if x['за'] > x['против']), 'prints': len(pr), 'prints_closed': len(pd),
                    'printsR': round(sum(z['r'] for z in pd), 2) if pd else None,
                    'prints_zone': {k: sum(1 for z in pr if (z['zone'] == 1) == (k == 'выше 0')) for k in ('выше 0', 'ниже 0')}})
    return out

def run(D):
    H = D['compass']['hist']; F = load_etf(); fd = sorted(F); P = (D.get('prints') or {}).get('items', [])
    last = max(r[0] for r in H); w = wind_at(H, '9999'); e = etf5(F, fd, '9999-12-31'); p = print_at(P, '9999-12-31')
    PF = D.get('paper_pf') or {}
    stars = [{'sd': x.get('sd'), 'src': x.get('src'), 'dir': x.get('dir')} for x in (PF.get('pending') or []) + (PF.get('open_all') or [])]
    now = {'d': last, 'wind': w, 'zone': zone_at(H, '9999'), 'P': D['compass'].get('P'), 'etf5': e, 'etf_last': fd[-1] if fd else None, 'print': p, 'stars': stars}
    now['flow'] = flow_at(D, '9999')
    J = []
    for t in (PF.get('trades') or []) + (PF.get('open_all') or []):
        sd = t.get('sd')
        if not sd or sd < FROM: continue
        ww, ee, pp = wind_at(H, sd), etf5(F, fd, sd), print_at(P, sd)
        J.append({'id': t.get('id'), 'sd': sd, 'src': t.get('src'), 'dir': t.get('dir'), 'wind': ww, 'zone': zone_at(H, sd), 'cycle': cyc_at(H, sd), 'etf5': ee,
                  'print': pp and pp['side'], **tag(t.get('dir') or 0, ww, ee, pp),
                  'flow': flow_at(D, sd), 'течение': (lambda f, dr: 0 if not f or not dr else (1 if f * dr > 0 else -1))(flow_at(D, sd), t.get('dir') or 0),
                  'pnl': t.get('pnl'), 'how': t.get('how') or 'открыта'})
    PR = periods(H, J, P); now['cycle'] = PR[-1] if PR else None
    return {'note': 'наблюдение, не фильтр: на сигналы и риск не влияет; периоды — макро-циклы; решение после 10–15 живых ★-сделок', 'from': FROM, 'now': now, 'journal': J, 'periods': PR}

if __name__ == '__main__':
    D = json.load(open('data.json'))
    try: D['conf'] = run(D)
    except Exception as ex: print('совокупность: не посчитана —', ex); D.setdefault('conf', {'now': None, 'journal': []})
    json.dump(D, open('data.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    C = D['conf']; print('совокупность:', (C.get('now') or {}).get('wind'), (C.get('now') or {}).get('etf5'), '| журнал', len(C.get('journal', [])))
