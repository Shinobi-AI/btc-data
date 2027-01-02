"""02.01.2027: НАКЛОННЫЕ 4Ч — v1 против v2 (Shinobi_Di: «на 4 часах я бы не так нарисовал… взял бы вершину 9–10 декабря и провёл по верхним»).
ПРАВИЛА ЗАПИСАНЫ ДО ЗАПУСКА. Это проверка рисунка линии, не сигнала.
v1 (сейчас): самая свежая вершина + ближайшая более высокая слева; число касаний не смотрит → может зацепиться за чужой уровень месяц назад.
v2: пары вершин (фрактал 6) за 240 свечей, между ними ≥ 6 свечей, ни одного закрытия за линией > 0,3% от a до последнего касания;
    касание = вершина в пределах 0,6% от линии (вместе с a и b). Берём линию с ≥ 3 касаниями, ближе 8% к цене, наклон не круче 0,1% за
    свечу; из них — больше касаний, потом свежее последнее касание, потом длиннее. Нет такой — линии v2 нет, остаётся v1, если она ближе 8%.
    Линия живёт, пока после последнего касания прошло ≤ 60 свечей.
СРАВНЕНИЕ (каждые 6 свечей): медиана расстояния до цены; доля линий с ≥ 3 касаниями; «держит»: цена подошла к линии ближе 0,3% в
    следующие 30 свечей — что раньше за 30 свечей: откат 1,5% от линии или закрытие за ней > 0,3%. ПЛАЦЕБО: линия v2, сдвинутая на ±1,5% в ту же сторону от цены.
КРИТЕРИЙ замены рисунка: v2 ближе к цене, касаний больше и «держит» не хуже v1 (с точностью 3 п.п.). Если «держит» не выше плацебо — так и пишем:
    линия красивее, но преимущества не даёт."""
import csv, json, sys
import numpy as np
LONG = 'long' in sys.argv or bool(__import__('os').environ.get('GITHUB_ACTIONS'))
K, BUF, AGE, TOL = 6, .003, 240, .006
def piv(A, s): return [i for i in range(K, len(A) - K) if A[i] * s == max(x * s for x in A[i - K:i + K + 1])]
def touches(P, A, a, k, n, s):
    return [p for p in P if a <= p <= n - K and abs(A[p] / (A[a] + k * (p - a)) - 1) <= TOL]
def v2(P, A, C, n, s):
    """линия, известная к концу свечи n; s=+1 сопротивление, −1 поддержка"""
    Q = [p for p in P if n - AGE <= p <= n - K]; best = None
    for i, a in enumerate(Q):
        for b in Q[i + 1:]:
            if b - a < K: continue
            k = (A[b] - A[a]) / (b - a)
            if abs(k) / A[a] > .001: continue
            f = A[a] + k * (n - a)
            if f <= 0 or abs(C[n] / f - 1) > .08: continue
            t = touches(Q, A, a, k, n, s)
            if len(t) < 3 or n - t[-1] > 60: continue
            x = np.arange(a + 1, t[-1] + 1); L = A[a] + k * (x - a)
            if ((C[x] / L - 1) * s > BUF).any(): continue
            key = (len(t), t[-1], t[-1] - a)
            if best is None or key > best[0]: best = (key, a, b, k, t)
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
                return a, b, k, touches(Q, A, a, k, n, s)
def holds(H, L, C, n, s, f):
    if (C[n] / f(n) - 1) * s > -.003: return None      # линия уже пробита или цена на ней
    for i in range(n + 1, min(n + 31, len(C) - 31)):
        e = (H if s > 0 else L)[i]
        if (e / f(i) - 1) * s >= -.003:
            for j in range(i, i + 31):
                if (C[j] / f(j) - 1) * s > BUF: return 0
                if ((L if s > 0 else H)[j] / f(j) - 1) * s < -.015: return 1
            return None
def main():
    # 02.01: на файле репозитория (с 07.2026) вышло всего 22 подхода — то же правило без правок на архиве с 2020 (ключ long)
    if LONG:
        import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from delta_template import load, ts
        Z = load(); T = [ts(x).replace(' ', 'T')[:13] for x in Z[:, 0]]; H, L, C = Z[:, 2], Z[:, 3], Z[:, 4]
    else:
        R = [r for r in csv.reader(open('data/binance_btc_4h.csv')) if r and r[0][:2] == '20']
        T = [r[0] for r in R]; H, L, C = (np.array([float(r[i]) for r in R]) for i in (2, 3, 4))
    N = len(C)
    S = {m: {'d': [], 't': [], 'h': []} for m in ('v1', 'v2', 'плацебо')}; tot = 0
    for s, A in ((1, H), (-1, L)):
        P = piv(A, s); seen = {'v1': {}, 'v2': {}}
        for n in range(AGE, N - 1, 6):
            tot += 1
            for m, fn in (('v1', v1), ('v2', v2)):
                r = fn(P, A, C, n, s)
                if not r: continue
                a, b, k, t = r; f = lambda x, a=a, k=k: A[a] + k * (x - a)
                S[m]['d'].append(abs(C[n] / f(n) - 1) * 100); S[m]['t'].append(len(t))
                if n - seen[m].get((a, b), -99) < 30: continue
                h = holds(H, L, C, n, s, f)
                if h is not None: S[m]['h'].append(h); seen[m][(a, b)] = n
                if m == 'v2':
                    g = lambda x: f(x) * (1 - .015 * s); h = holds(H, L, C, n, s, g)
                    if h is not None: S['плацебо']['h'].append(h)
    out = {'с': T[0], 'по': T[-1], 'точек': tot}
    for m, x in S.items():
        out[m] = {'линий': len(x['d']), 'расстояние_%_медиана': round(float(np.median(x['d'])), 2) if x['d'] else None, 'касаний≥3': round(float(np.mean(np.array(x['t']) >= 3)), 2) if x['t'] else None, 'подходов': len(x['h']), 'держит': round(float(np.mean(x['h'])), 3) if x['h'] else None}
        print(m, out[m])
    for s, A, nm in ((1, H, 'сопр'), (-1, L, 'подд')):
        for m, fn in (('v1', v1), ('v2', v2)):
            r = fn(piv(A, s), A, C, N - 1, s)
            if r: a, b, k, t = r; print('сейчас', nm, m, T[a], round(A[a]), '→', T[b], round(A[b]), 'касания', [T[x][5:] for x in t], 'сейчас', round(A[a] + k * (N - 1 - a)))
    print(out['с'], out['по'], tot); json.dump(out, open(f"data/research/tl_4h_touch{'_2020' if LONG else ''}.json", 'w'), ensure_ascii=False, indent=1)
if __name__ == '__main__': main()
