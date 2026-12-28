"""28.12.2026 (270) · ПАРАЛЛЕЛИ МАКРО ↔ BTC для вкладки «Макро» (просьба Shinobi_Di: «провести параллели между красными и зелёными фонами —
может, увидим закономерность… и сделать краткий, чёткий вывод»).
По неделям с 2016 (каждая среда + последний день): цвет четырёх полей графика и что BTC сделал ПОСЛЕ. Без подглядывания: цвет — на дату,
цена — через 13/26 недель. Цвет засчитан, когда держится 3 недели (как ветер — 3 дня), иначе полосы «мигают».
 ① E — цикл экономики (компас: 🟢 от ▲ до ▼ «деньги дешевеют»)      ② Q — чистая ликвидность ФРС за 90 дн. (🟢 > +1%, 🔴 < −1%, иначе без цвета)
 ③ B — баланс ФРС: средняя 50 нед. выше 100 нед. (build/fedx.py)     ④ T — BTC выше / ниже своей средней за 200 дней
Строка w: [дата, E, Q, B, T, эконом. быстрая, медленная, ликв.%, баланс $трлн, 50 нед., 100 нед., BTC, средняя 200 дн.]
Запуск отдельно: python3 macpar.py /путь/к/btc-data (из build/) — допишет data.json; робот зовёт build() в robot_sync, шаг 5в."""
import csv, json, bisect, datetime as dt, os, sys

def _hold(seq):
    out, cur, cand, n = [], seq[0], None, 0
    for v in seq:
        if v == cur: cand, n = None, 0
        elif v == cand:
            n += 1
            if n >= 3: cur, cand, n = v, None, 0
        else: cand, n = v, 1
        out.append(cur)
    return out

def _st(a):
    a = sorted(a)
    return {'n': len(a), 'med': round(a[len(a) // 2] * 100, 1), 'up': round(sum(x > 0 for x in a) / len(a) * 100)} if a else None

def build(D, R):
    with open(f'{R}/data/btc_daily.csv') as f:
        rr = csv.reader(f); h = next(rr); ic = h.index('close')
        bd = [(x[0], float(x[ic])) for x in rr if x]
    BD = [x[0] for x in bd]; BV = [x[1] for x in bd]
    def bi(d): return bisect.bisect_right(BD, d) - 1
    H = D['compass']['hist']; HD = [r[0] for r in H]
    W = D['macro2']['fedx']['w']; WD = [x[0] for x in W]; WV = [x[1] for x in W]
    days, d0 = [], dt.date(2016, 1, 6)
    last = max(HD[-1], BD[-1])
    while d0.isoformat() <= last: days.append(d0.isoformat()); d0 += dt.timedelta(days=7)
    if days[-1] < last: days.append(last)
    rows = []
    for d in days:
        j = bisect.bisect_right(HD, d) - 1; r = H[j] if j >= 0 else None
        i = bi(d); p = BV[i] if i >= 0 else None; s = sum(BV[i - 199:i + 1]) / 200 if i >= 199 else None
        k = bisect.bisect_right(WD, d) - 1
        s50 = sum(WV[k - 49:k + 1]) / 50 if k >= 49 else None; s100 = sum(WV[k - 99:k + 1]) / 100 if k >= 99 else None
        q = r[3] if r else None
        rows.append([d, r[8] if r else None, None if q is None else 1 if q > 1 else -1 if q < -1 else 0,
                     None if s100 is None else 1 if s50 > s100 else -1, None if s is None else 1 if p > s else -1,
                     r[6] if r else None, r[7] if r else None, q, WV[k] if k >= 0 else None,
                     None if s50 is None else round(s50, 3), None if s100 is None else round(s100, 3), round(p) if p else None, round(s) if s else None])
    for c in (1, 2, 3):
        hv = _hold([x[c] for x in rows])
        for x, v in zip(rows, hv): x[c] = v
    # статистика — только по полным неделям (последняя строка «сегодня» не в счёт)
    wk = rows[:-1] if rows[-1][0] not in days[:-1] and len(rows) > 1 and rows[-1][0] != rows[-2][0] and days[-1] == rows[-1][0] and (dt.date.fromisoformat(rows[-1][0]) - dt.date.fromisoformat(rows[-2][0])).days < 7 else rows
    st = {'base': {}, 'ind': {}}
    for lag, nm in ((13, '3м'), (26, '6м')):
        st['base'][nm] = _st([wk[i + lag][11] / x[11] - 1 for i, x in enumerate(wk[:-lag]) if x[11]])
    for c, key in ((1, 'E'), (2, 'Q'), (3, 'B'), (4, 'T')):
        o = {}
        for lag, nm in ((13, '3м'), (26, '6м')):
            g = {1: [], -1: []}
            for i, x in enumerate(wk[:-lag]):
                if x[c] in g and x[11]: g[x[c]].append(wk[i + lag][11] / x[11] - 1)
            o[nm] = {'g': _st(g[1]), 'r': _st(g[-1])}
        if key != 'T':   # совпадение цвета поля с цветом BTC через N недель (50% — монетка)
            m = []
            for lag in (0, 4, 8, 13, 17, 21, 26, 39, 52):
                a = b = 0
                for i, x in enumerate(wk[:len(wk) - lag]):
                    y = wk[i + lag][4]
                    if x[c] in (1, -1) and y in (1, -1): b += 1; a += x[c] == y
                m.append([lag, round(a / b * 100) if b else None])
            o['lag'] = m
        st['ind'][key] = o
    return {'w': rows, 'st': st, 'from': rows[0][0], 'upd': rows[-1][0],
            'src': 'FRED (WALCL, TGA, RRP, доходности, доллар, NFCI) · цены BTC — Bitstamp · по неделям'}

if __name__ == '__main__':
    R = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/btc-data'
    D = json.load(open('data.json')); P = build(D, R); D['macro2']['par'] = P
    json.dump(D, open('data.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(P['w']), P['w'][-2:], json.dumps(P['st'], ensure_ascii=False))
