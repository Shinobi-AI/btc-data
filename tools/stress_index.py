"""Индекс принудительных продаж (Kairos, 06.12.2026) — «Игра на понижение» для BTC.
Три части, каждая — доля прошлых значений (без заглядывания вперёд, история ≥ 365 дней):
  MVRV (цена к средней цене входа сети; высоко = риск), NFCI (дешёвый кредит = риск), пособия по безработице от минимума за 26 нед. (низко = риск).
Индекс = (среднее − 0,5) × 200 → от −100 до +100.
ПЕРЕБОР 06.12.2026 (7 составов × 25 пар быстрая/медленная × 3 порога, устойчиво в 2016–19 и 2020–26):
  лучший состав — КРЕДИТ + ПОСОБИЯ (N+L) без MVRV; быстрая EMA7, медленная EMA45.
  Медленная > +40: обвал ≥30% за 90 дн. ×2,6 / ×3,0 от базы; < −40: ×0,4 / ×0,06.
  Сигнал «риск разворачивается» (быстрая вниз через медленную при медленной > +30): 12 случаев, 8 из 12 — минус за 90 дн.,
  2017-12, 2018-02, 2018-09, 2020-02, 2021-04, 2021-11, 2025-12, 2026-01. MVRV рисуем отдельной линией «оценка».
Счёт S: держать BTC, но на 90 дн. после медвежьего сигнала — в кэш: 2016–19 $11,5K (просадка 45%) против просто держать $13,3K (83%);
  2020–26 $8,5K (71%) против $6,0K (77%). Шорт вместо кэша хуже — не берём.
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
    hm, hn, hl = [], [], []; idx = [None] * n; val = [None] * n
    def pr(v, h): return None if v is None or len(h) < 365 else bisect.bisect_right(h, v) / len(h)
    for i in range(n):
        a, b, e = pr(mv[i], hm), pr(nf[i], hn), pr(ic26[i], hl)
        if None not in (b, e): idx[i] = (((1 - b) + (1 - e)) / 2 - 0.5) * 200
        if a is not None: val[i] = (a - 0.5) * 200
        if mv[i] is not None: bisect.insort(hm, mv[i])
        if nf[i] is not None: bisect.insort(hn, nf[i])
        if ic26[i] is not None: bisect.insort(hl, ic26[i])
    def ema(a, k):
        o = [None] * n; e = None; al = 2 / (k + 1)
        for i, v in enumerate(a):
            if v is None: continue
            e = v if e is None else e + al * (v - e); o[i] = e
        return o
    fa, sl = ema(idx, 7), ema(idx, 45)
    k0 = next(i for i in range(n) if sl[i] is not None)
    out = {'d0': d[k0], 'd': d[k0:], 'f': [round(v, 1) if v is not None else None for v in fa[k0:]], 's': [round(v, 1) if v is not None else None for v in sl[k0:]],
           'v': [round(v) if v is not None else None for v in val[k0:]], 'set': 'кредит+пособия, EMA7/EMA45',
           'parts': {'mvrv': mv[-1], 'nfci': nf[-1], 'icsa26': ic26[-1]}}
    # события: пересечение подтверждено, если держится и на следующий день; не чаще раза в 30 дней
    ev = []; last = -99
    for i in range(max(1, k0), n - 1):
        if None in (fa[i], sl[i], fa[i-1], sl[i-1], fa[i+1], sl[i+1]): continue
        dn = fa[i-1] >= sl[i-1] and fa[i] < sl[i] and fa[i+1] < sl[i+1]
        if dn and i - last >= 30 and (sl[i] >= 30 or sl[i] <= -30):
            ev.append([d[i], 'bear' if sl[i] >= 30 else 'bull', round(sl[i])]); last = i
    out['ev'] = ev
    # теневой счёт S: держать BTC, на 90 дн. после медвежьего сигнала — в кэш (без шорта)
    S = D.get('paper_s') or {}
    S = {'start': S.get('start', '2026-12-07'), 'rule': 'держать BTC; после сигнала «риск разворачивается» — 90 дн. в кэше; шорта нет',
         'bt': '2016–19: $1000 → $11,5K, просадка 45% (просто держать $13,3K, 83%) · 2020–26: $8,5K, 71% (держать $6,0K, 77%)'}
    bears = [e[0] for e in ev if e[1] == 'bear']
    def cash(day):
        q = dt.date.fromisoformat(day)
        return any(0 <= (q - dt.date.fromisoformat(b)).days < 90 for b in bears)
    bal = 1000.0; pos = None
    for i in range(n - 1):
        if d[i] < S['start']: continue
        p = 0 if cash(d[i]) else 1
        bal *= 1 + p * (c[i+1] / c[i] - 1); pos = p
    S.update({'bal': round(bal, 2), 'pos': 'BTC' if pos != 0 else 'кэш', 'checked': d[-1]}); D['paper_s'] = S
    # реплей S с начала индекса: отрезки «держим BTC» — сделки (спот, без плеча; комиссия 0,1% вход+выход)
    tr = []; b = 1000.0; st = None; opn = None
    for i in range(k0, n):
        p = 0 if cash(d[i]) else 1
        if p == 1 and st is None: st = i
        if (p == 0 or i == n - 1) and st is not None:
            if p == 0 or i < n - 1 or True:
                if p == 0:
                    e, x = c[st], c[i]; pnl = b * (x / e - 1) - b * 0.001; b += pnl
                    tr.append({'d': d[st], 'dir': 1, 'why': 'держим BTC (стресс)', 'e': round(e), 'x': round(x), 'xd': d[i], 'how': '▼ риск разворачивается → кэш 90 дн.', 'pnl': round(pnl, 2), 'bal': round(b, 2), 'stp': round(e * 0.75), 'mg': 1})
                    st = None
                else:
                    opn = {'d': d[st], 'dir': 1, 'why': 'держим BTC (стресс)', 'e': round(c[st]), 'stop': None}
                    e, x = c[st], c[i]; pnl = b * (x / e - 1) - b * 0.001; b += pnl; st = None
                    tr.append({'d': opn['d'], 'dir': 1, 'why': 'держим BTC (стресс)', 'e': round(e), 'x': round(x), 'xd': d[i], 'how': 'ещё держим (оценка на последнюю свечу)', 'pnl': round(pnl, 2), 'bal': round(b, 2), 'stp': round(e * 0.75), 'mg': 1})
    D.setdefault('replay', {})['S'] = {'trades': tr, 'open': opn, 'bal': round(b, 2), 'from': d[k0], 'margin': 1, 'note': 'спот: держать BTC, после ▼ — 90 дн. кэш'}
    return out
