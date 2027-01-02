"""02.01.2027: НАКЛОННЫЕ 1Д — v1 против «трёх касаний» (Shinobi_Di: «можешь дневные проверить теперь?»). ЗАПИСАНО ДО ЗАПУСКА.
Код правила тот же, что tools/research/tl_4h_touch.py; допуски под дневную свечу: фрактал 5, закрытие за линией 1% (как в v1), вершины за 200 дней,
касание ≤ 1,5% от линии, наклон ≤ 0,5% в день, линия ближе 15% к цене (порог показа на сайте), последнее касание ≤ 40 дней назад.
«Держит»: цена подошла ближе 1% за 30 дней — что раньше за 30 дней: откат 5% или закрытие за линией > 1%. Плацебо: та же линия, сдвинутая на 4% к цене.
КРИТЕРИЙ замены рисунка тот же: ближе к цене, касаний больше, «держит» не хуже v1 (точность 3 п.п.). Сравниваем и на ОДНИХ И ТЕХ ЖЕ днях."""
import csv, json, sys, os
import numpy as np
K, BUF, AGE, TOL, SL, NEAR, LIVE, AP, BACK, SH = 5, .01, 200, .015, .005, .15, 40, .01, .05, .04
def piv(A, s): return [i for i in range(K, len(A) - K) if A[i] * s == max(x * s for x in A[i - K:i + K + 1])]
def tch(P, A, a, k, n): return [p for p in P if a <= p <= n - K and abs(A[p] / (A[a] + k * (p - a)) - 1) <= TOL]
def v2(P, A, C, n, s):
    Q = [p for p in P if n - AGE <= p <= n - K]; best = None
    for i, a in enumerate(Q):
        for b in Q[i + 1:]:
            if b - a < K: continue
            k = (A[b] - A[a]) / (b - a); f = A[a] + k * (n - a)
            if abs(k) / A[a] > SL or f <= 0 or abs(C[n] / f - 1) > NEAR: continue
            t = tch(Q, A, a, k, n)
            if len(t) < 3 or n - t[-1] > LIVE: continue
            x = np.arange(a + 1, t[-1] + 1)
            if ((C[x] / (A[a] + k * (x - a)) - 1) * s > BUF).any(): continue
            q = (len(t), t[-1], t[-1] - a)
            if best is None or q > best[0]: best = (q, a, b, k, t)
    return best and best[1:]
def v1(P, A, C, n, s):
    Q = [p for p in P if p <= n - K]
    for j in range(len(Q) - 1, 0, -1):
        b = Q[j]
        for a in reversed(Q[:j]):
            if b - a < K or n - a > AGE: break
            if (A[b] - A[a]) * s < 0:
                k = (A[b] - A[a]) / (b - a); x = np.arange(a + 1, b + 1)
                if ((C[x] / (A[a] + k * (x - a)) - 1) * s > BUF).any(): continue
                return a, b, k, tch(Q, A, a, k, n)
def holds(H, L, C, n, s, f):
    if f(n) <= 0 or (C[n] / f(n) - 1) * s > -AP: return None
    for i in range(n + 1, min(n + 31, len(C) - 31)):
        if f(i) <= 0: return None
        if ((H if s > 0 else L)[i] / f(i) - 1) * s >= -AP:
            for j in range(i, i + 31):
                if f(j) <= 0: return None
                if (C[j] / f(j) - 1) * s > BUF: return 0
                if ((L if s > 0 else H)[j] / f(j) - 1) * s < -BACK: return 1
            return None
def main():
    R = [r for r in csv.DictReader(open('data/btc_daily.csv')) if r['date'] >= '2015-01-01' and r['date'] < '2027-01-02']
    T = [r['date'] for r in R]; H, L, C = (np.array([float(r[x]) for r in R]) for x in ('high', 'low', 'close')); N = len(C)
    S = {m: {'d': [], 't': [], 'h': [], 'y': []} for m in ('v1', 'v1 где есть v2', 'v2', 'плацебо')}; tot = 0
    for s, A in ((1, H), (-1, L)):
        P = piv(A, s); seen = {}
        for n in range(AGE, N - 1):
            tot += 1; r2 = v2(P, A, C, n, s); r1 = v1(P, A, C, n, s)
            for m, r in (('v1', r1), ('v1 где есть v2', r1 if r2 else None), ('v2', r2)):
                if not r: continue
                a, b, k, t = r; f = lambda x, a=a, k=k: A[a] + k * (x - a)
                S[m]['d'].append(abs(C[n] / f(n) - 1) * 100 if f(n) > 0 else 999); S[m]['t'].append(len(t))
                if n - seen.get((m, a, b), -99) < 15: continue
                h = holds(H, L, C, n, s, f)
                if h is not None: S[m]['h'].append(h); S[m]['y'].append(T[n][:4]); seen[(m, a, b)] = n
                if m == 'v2':
                    h = holds(H, L, C, n, s, lambda x: f(x) * (1 - SH * s))
                    if h is not None: S['плацебо']['h'].append(h)
    out = {'с': T[0], 'по': T[-1], 'точек': tot}
    for m, x in S.items():
        g = np.random.default_rng(17); h = np.array(x['h']); ci = [round(float(v), 2) for v in np.percentile([g.choice(h, len(h)).mean() for _ in range(3000)], [2.5, 97.5])] if len(h) else None
        out[m] = {'линий_дней': len(x['d']), 'расст_%': round(float(np.median(x['d'])), 2) if x['d'] else None, 'касаний≥3': round(float(np.mean(np.array(x['t']) >= 3)), 2) if x['t'] else None, 'подходов': len(h), 'держит': round(float(h.mean()), 3) if len(h) else None, 'ci': ci}
        print(m, out[m])
    for s, A, nm in ((1, H, 'сопр'), (-1, L, 'подд')):
        for m, fn in (('v1', v1), ('v2', v2)):
            r = fn(piv(A, s), A, C, N - 1, s)
            if r: a, b, k, t = r; print('сейчас', nm, m, T[a], round(A[a]), '→', T[b], round(A[b]), 'касания', [(T[x][5:], round(A[x])) for x in t], 'линия', round(A[a] + k * (N - 1 - a)))
            else: print('сейчас', nm, m, 'нет')
        print('вершины' if s > 0 else 'донышки', [(T[p][5:], round(A[p])) for p in piv(A, s) if p > N - 120])
    json.dump(out, open('data/research/tl_1d_touch.json', 'w'), ensure_ascii=False, indent=1)
if __name__ == '__main__': main()
