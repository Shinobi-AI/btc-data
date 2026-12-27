"""27.12.2026 — Гипотеза: НАКЛОННЫЕ ПО ПОТОКАМ ETF (идея Shinobi_Di: «поэкспериментировать с наклонными по объёмам ETF, как с дельтой»;
«бэктест — это проверка, а не внедрение»). Песочница: на сайт ничего. Правило ЗАПИСАНО ДО ПРОГОНА:
- ряд: F = EMA10 чистого дневного потока во все спот-ETF (data/etf_flows_farside.csv, колонка Total, дни торгов) — та же быстрая линия,
  что в сигналах C★/E★;
- вершины/впадины: F[i] — максимум (минимум) F на окне i±5; вершина известна только через 5 дней (без заглядывания);
- сопротивление: две последние известные вершины, новая ниже старой (линия вниз). LONG — первое закрытие F выше линии;
- поддержка: две последние известные впадины, новая выше старой (линия вверх). SHORT — первое закрытие F ниже линии;
  одна линия — один сигнал;
- вход: закрытие BTC на следующий календарный день после сигнала (как у системы); итог через 14 дней (срок удержания системы),
  справочно 30 дней. Победа — цена ушла в сторону сделки.
- база: все дни того же периода (доля роста за 14 дней), p — случайные дни того же числа, 4000 повторов, по среднему доходу.
- устойчивость: первая и вторая половина сигналов. Справочно тот же ряд на сырой сумме потока за 5 дней (вторая проверка —
  поправка на множественность: верим, только если держится основная).
Запуск: python3 tools/research/etf_trend.py"""
import csv, random, datetime as dt, os
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
E = [(r['date'], float(r['Total'])) for r in csv.DictReader(open(R + '/data/etf_flows_farside.csv')) if r['Total'] not in ('', None)]
B = {r['date']: float(r['close']) for r in csv.DictReader(open(R + '/data/btc_daily.csv'))}
D = [d for d, _ in E]; X = [v for _, v in E]
def ema(v, n):
    k = 2 / (n + 1); o = []; m = None
    for x in v: m = x if m is None else m + k * (x - m); o.append(m)
    return o
def nxt(d, k=1): return (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
def ret(d, h, dr):
    e = B.get(nxt(d)); x = B.get(nxt(d, 1 + h))
    return None if e is None or x is None else dr * (x / e - 1)
def sigs(F, K=5):
    out = []; hi = []; lo = []; used = set()
    for t in range(len(F)):
        c = t - K   # вершина в c подтверждается в день t
        if c >= K:
            w = F[c - K:c + K + 1]
            if F[c] == max(w): hi.append(c)
            if F[c] == min(w): lo.append(c)
        if len(hi) >= 2:
            a, b = hi[-2], hi[-1]
            if F[b] < F[a] and ('H', a, b) not in used and t > b:
                ln = lambda i: F[a] + (F[b] - F[a]) * (i - a) / (b - a)
                if F[t] > ln(t) and F[t - 1] <= ln(t - 1): out.append((D[t], 1)); used.add(('H', a, b))
        if len(lo) >= 2:
            a, b = lo[-2], lo[-1]
            if F[b] > F[a] and ('L', a, b) not in used and t > b:
                ln = lambda i: F[a] + (F[b] - F[a]) * (i - a) / (b - a)
                if F[t] < ln(t) and F[t - 1] >= ln(t - 1): out.append((D[t], -1)); used.add(('L', a, b))
    return out
def base(h, dr):
    r = [ret(d, h, dr) for d in D]; return [x for x in r if x is not None]
def rep(name, S):
    print(f'\n== {name}: сигналов {len(S)} (LONG {sum(1 for _, d in S if d > 0)}, SHORT {sum(1 for _, d in S if d < 0)})')
    for h in (14, 30):
        for dr, nm in ((1, 'LONG'), (-1, 'SHORT')):
            r = [ret(d, h, dr) for d, x in S if x == dr]; r = [v for v in r if v is not None]
            if not r: continue
            bs = base(h, dr); w = sum(v > 0 for v in r) / len(r); bw = sum(v > 0 for v in bs) / len(bs); m = sum(r) / len(r); bm = sum(bs) / len(bs)
            random.seed(7); p = sum(sum(random.sample(bs, len(r))) / len(r) >= m for _ in range(4000)) / 4000
            print(f'  {nm} {h:2d} дн.: n={len(r):2d} побед {w*100:3.0f}% (база {bw*100:3.0f}%) · средний {m*100:+5.1f}% (база {bm*100:+5.1f}%) · p={p:.3f}')
    S2 = sorted(S); mid = len(S2) // 2
    for lab, part in (('1-я половина', S2[:mid]), ('2-я половина', S2[mid:])):
        txt = []
        for dr, nm in ((1, 'LONG'), (-1, 'SHORT')):
            r = [ret(d, 14, dr) for d, x in part if x == dr]; r = [v for v in r if v is not None]
            if r: txt.append(f'{nm} n={len(r)} побед {sum(v>0 for v in r)*100/len(r):.0f}% ср.{sum(r)/len(r)*100:+.1f}%')
        print(f'  {lab} (с {part[0][0]} по {part[-1][0]}): ' + ' | '.join(txt) if part else '')
    print('  сигналы:', ' '.join(f"{d[2:]}{'↑' if x > 0 else '↓'}" for d, x in S[-12:]))
print(f'данные ETF: {D[0]} … {D[-1]}, {len(D)} дней торгов')
rep('ОСНОВНАЯ: EMA10 потока, наклонные по вершинам/впадинам', sigs(ema(X, 10)))
rep('СПРАВОЧНО: сумма потока за 5 дней', sigs([sum(X[max(0, i - 4):i + 1]) for i in range(len(X))]))
