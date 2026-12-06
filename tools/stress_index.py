"""Индекс принудительных продаж (Kairos, 06.12.2026) — «Игра на понижение» для BTC.
Три части, каждая — доля прошлых значений (без заглядывания вперёд, история ≥ 365 дней):
  MVRV (цена к средней цене входа сети; высоко = риск), NFCI (дешёвый кредит = риск), пособия по безработице от минимума за 26 нед. (низко = риск).
Индекс = (среднее − 0,5) × 200 → от −100 до +100. Быстрая EMA7, медленная EMA30.
Проверка 2016–19 / 2020–26: медленная > +30 → обвал ≥30% за 90 дн. 52% / 33% (база 28% / 20%); < −30 → 0% / 5%, через 180 дн. +178% / +44%.
Как фильтр сделок тренда T2 — ХУЖЕ в обоих периодах (не используем). Как самостоятельный тайминг — хуже, чем просто держать (не используем).
Используем: термометр риска + теневой счёт накопления S (покупка $100 по понедельникам, только если медленная < −30)."""
import csv, bisect, datetime as dt
def build(R, D):
    def rd(f):
        with open(f'{R}/data/{f}') as h:
            r = csv.reader(h); hd = next(r); return hd, [x for x in r if x]
    hd, cm = rd('coinmetrics_btc.csv'); I = {k: i for i, k in enumerate(hd)}
    MV = {x[0]: float(x[I['CapMVRVCur']]) for x in cm if x[I['CapMVRVCur']]}
    rows = {}
    for r in (D.get('hist') or []) + (D.get('dayx') or []) + (D.get('day') or []):
        rows.setdefault(r[0], r[3])
    d = sorted(rows); c = [rows[s] for s in d]; n = len(d)
    def ser(f, lag):
        _, x = rd(f); p = sorted((dt.date.fromisoformat(a[0]) + dt.timedelta(days=lag), float(a[1])) for a in x if a[1] not in ('', '.')); ks = [q[0] for q in p]
        o = []
        for s in d:
            j = bisect.bisect_right(ks, dt.date.fromisoformat(s)) - 1; o.append(p[j][1] if j >= 0 else None)
        return o
    nf = ser('fred_NFCI.csv', 7); ic = ser('fred_ICSA.csv', 5); mv = [MV.get(s) for s in d]
    ic26 = [None if i < 182 or ic[i] is None else ic[i] / min(v for v in ic[i-182:i+1] if v) - 1 for i in range(n)]
    hm, hn, hl = [], [], []; idx = [None] * n
    def pr(v, h): return None if v is None or len(h) < 365 else bisect.bisect_right(h, v) / len(h)
    for i in range(n):
        a, b, e = pr(mv[i], hm), pr(nf[i], hn), pr(ic26[i], hl)
        if None not in (a, b, e): idx[i] = ((a + (1 - b) + (1 - e)) / 3 - 0.5) * 200
        if mv[i] is not None: bisect.insort(hm, mv[i])
        if nf[i] is not None: bisect.insort(hn, nf[i])
        if ic26[i] is not None: bisect.insort(hl, ic26[i])
    def ema(a, k):
        o = [None] * n; e = None; al = 2 / (k + 1)
        for i, v in enumerate(a):
            if v is None: continue
            e = v if e is None else e + al * (v - e); o[i] = e
        return o
    fa, sl = ema(idx, 7), ema(idx, 30)
    k0 = next(i for i in range(n) if sl[i] is not None)
    out = {'d0': d[k0], 'd': d[k0:], 'f': [round(v, 1) if v is not None else None for v in fa[k0:]], 's': [round(v, 1) if v is not None else None for v in sl[k0:]],
           'parts': {'mvrv': mv[-1], 'nfci': nf[-1], 'icsa26': ic26[-1]}}
    # теневой счёт накопления S: с 07.12.2026 каждый понедельник $100, если медленная < −30
    S = D.get('paper_s') or {'start': '2026-12-07', 'rule': 'каждый понедельник $100 в BTC, только если медленная линия индекса < −30; без продаж'}
    inv = btc = 0; buys = []
    for i in range(n):
        if d[i] < S['start'] or sl[i] is None: continue
        if dt.date.fromisoformat(d[i]).weekday() == 0 and sl[i] < -30:
            inv += 100; btc += 100 / c[i]; buys.append([d[i], c[i]])
    S.update({'inv': inv, 'btc': round(btc, 6), 'value': round(btc * c[-1], 2), 'buys': buys, 'checked': d[-1]}); D['paper_s'] = S
    return out
