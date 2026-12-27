"""27.12.2026 — Гипотеза: НАКЛОННАЯ ПО СТОЛБИКАМ ETF, как «скрытый покупатель» на дельте (Shinobi_Di: «наклонная по столбикам ETF, так как
у нас на MACD — скрытый покупатель»; «бэктест — проверка, а не внедрение»). Песочница: на сайт ничего. ПРАВИЛА ЗАПИСАНЫ ДО ПРОГОНА,
это перенос правила hidden_buyer2.py (17.12) с 4Ч-дельты на дневные столбики потока ETF:
- d — чистый поток во все спот-ETF за день ($ млн, data/etf_flows_farside.csv, Total, дни торгов);
- шум — медиана |d| за 24 дня до текущего; всплеск — локальный максимум зелёного столбика (не ниже 2 соседей слева и тех соседей
  справа, что уже были до текущего дня — без заглядывания) и d > 2 × шум;
- формация ко дню j: в окне [j−24, j−1] три самых больших всплеска, по времени каждый НИЖЕ предыдущего; наклонная — через первый и третий;
- ритм: промежутки между всплесками ≥3 дней и короткий ÷ длинный ≥ 0,6 (отдельно — без условия ритма);
- сигнал LONG в день j: после третьего всплеска прошло ≤6 дней, d[j] выше наклонной, выше третьего всплеска и > 2 × шум; пауза 12 дней;
- вход — закрытие BTC на следующий календарный день; итог через 7 / 14 / 30 дней. Победа — цена выше.
- базы: «просто большой приток» (d > 2 × шум и выше всех зелёных за 24 дня) и все дни. p — случайные дни того же числа, 4000 повторов.
- зеркало справочно: «скрытый продавец» — красные столбики (отток), каждый всплеск по модулю меньше... (то же правило на −d) → SHORT."""
import csv, random, statistics as st, datetime as dt, os
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
E = [(r['date'], float(r['Total'])) for r in csv.DictReader(open(R + '/data/etf_flows_farside.csv')) if r['Total'] not in ('', None)]
B = {r['date']: float(r['close']) for r in csv.DictReader(open(R + '/data/btc_daily.csv'))}
D = [d for d, _ in E]; X = [v for _, v in E]
def nxt(d, k=1): return (dt.date.fromisoformat(d) + dt.timedelta(days=k)).isoformat()
def ret(d, h, dr):
    e = B.get(nxt(d)); x = B.get(nxt(d, 1 + h))
    return None if e is None or x is None else dr * (x / e - 1)
def run(v, rhythm=True):
    S = []; last = -99
    for j in range(26, len(v)):
        nz = st.median(abs(x) for x in v[j - 24:j])
        sp = []
        for i in range(j - 24, j):
            if v[i] <= 2 * nz: continue
            L = v[max(0, i - 2):i]; Rr = v[i + 1:min(j, i + 3)]
            if all(v[i] >= u for u in L + Rr): sp.append(i)
        if len(sp) < 3: continue
        top = sorted(sorted(sp, key=lambda i: -v[i])[:3])
        a, b, c = top
        if not (v[a] > v[b] > v[c]): continue
        if rhythm:
            g1, g2 = b - a, c - b
            if min(g1, g2) < 3 or min(g1, g2) / max(g1, g2) < 0.6: continue
        if j - c > 6 or j - last < 12: continue
        ln = v[a] + (v[c] - v[a]) * (j - a) / (c - a)
        if v[j] > ln and v[j] > v[c] and v[j] > 2 * nz: S.append(D[j]); last = j
    return S
def bigbase(v):
    out = []
    for j in range(26, len(v)):
        nz = st.median(abs(x) for x in v[j - 24:j])
        if v[j] > 2 * nz and v[j] > max([0] + [x for x in v[j - 24:j] if x > 0]): out.append(D[j])
    return out
def show(name, S, dr):
    print(f'\n== {name}: сигналов {len(S)}' + (f" ({' '.join(s[2:] for s in S)})" if S else ''))
    if not S: return
    allr = {h: [x for x in (ret(d, h, dr) for d in D) if x is not None] for h in (7, 14, 30)}
    bb = bigbase(X if dr > 0 else [-x for x in X])
    for h in (7, 14, 30):
        r = [x for x in (ret(d, h, dr) for d in S) if x is not None]
        if not r: continue
        b2 = [x for x in (ret(d, h, dr) for d in bb) if x is not None]; ba = allr[h]
        random.seed(3); p = sum(sum(random.sample(ba, len(r))) / len(r) >= sum(r) / len(r) for _ in range(4000)) / 4000
        print(f'  {h:2d} дн.: n={len(r)} побед {sum(x>0 for x in r)*100/len(r):3.0f}% ср.{sum(r)/len(r)*100:+5.1f}% | «большой приток/отток» n={len(b2)} {sum(x>0 for x in b2)*100/len(b2):3.0f}% ср.{sum(b2)/len(b2)*100:+5.1f}% | все дни {sum(x>0 for x in ba)*100/len(ba):3.0f}% ср.{sum(ba)/len(ba)*100:+5.1f}% | p={p:.3f}')
print(f'данные ETF: {D[0]} … {D[-1]}, {len(D)} дней торгов')
show('ОСНОВНАЯ: скрытый покупатель по столбикам ETF (с ритмом) → LONG', run(X, True), 1)
show('без условия ритма → LONG', run(X, False), 1)
show('ЗЕРКАЛО: скрытый продавец по красным столбикам (с ритмом) → SHORT', run([-x for x in X], True), -1)
show('зеркало без ритма → SHORT', run([-x for x in X], False), -1)
