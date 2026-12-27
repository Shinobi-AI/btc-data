"""27.12.2026 (259): проверка азов рынка на дневках BTC для главы «Язык рынка» (Shinobi_Di: «азы рынка рассказать»).
Не правило и не сигнал — проверка: работает ли на нашей истории то, что пишут в учебниках.
1) Дивергенция MACD (12/26): два соседних минимума (максимума) цены, второй ниже (выше), а линия MACD на втором выше (ниже).
   Минимум подтверждается только через K=5 дней после него — сигнал в день подтверждения, без заглядывания вперёд.
2) Сбор стопов / «пружина»: тень ушла ниже минимума прошлых 20 дней, а закрытие вернулось выше него (и зеркально сверху).
Итог — средний ход цены через 10 и 30 дней после сигнала против обычного дня того же периода (у BTC сильный рост, «обычный
день» — тоже плюс, поэтому сравниваем с ним, а не с нулём). Запуск: python3 tools/research/market_language.py"""
import csv, json, os, statistics as S
R = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(R, '..', '..')
rows = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'btc_daily.csv'))))
D = [r['date'] for r in rows]; H = [float(r['high']) for r in rows]; L = [float(r['low']) for r in rows]; C = [float(r['close']) for r in rows]
n = len(C)
def ema(x, p):
    k = 2 / (p + 1); o = [x[0]]
    for v in x[1:]: o.append(o[-1] + k * (v - o[-1]))
    return o
M = [a - b for a, b in zip(ema(C, 12), ema(C, 26))]
K = 5; START = 60                                   # первые 60 дней — разгон EMA
def fwd(i, h): return C[i + h] / C[i] - 1 if i + h < n else None
def stat(idx, h):
    v = [fwd(i, h) for i in idx if fwd(i, h) is not None]
    if not v: return None
    return {'n': len(v), 'avg': round(S.mean(v) * 100, 2), 'med': round(S.median(v) * 100, 2), 'plus': round(sum(x > 0 for x in v) / len(v) * 100)}
base = {h: stat(range(START, n), h) for h in (10, 30)}
# 1) дивергенции
lows = [i for i in range(START, n - K) if L[i] == min(L[i - K:i + K + 1])]
highs = [i for i in range(START, n - K) if H[i] == max(H[i - K:i + K + 1])]
bull, bear = [], []
for a, b in zip(lows, lows[1:]):
    if 10 <= b - a <= 60 and L[b] < L[a] and M[b] > M[a] and M[b] < 0: bull.append(b + K)
for a, b in zip(highs, highs[1:]):
    if 10 <= b - a <= 60 and H[b] > H[a] and M[b] < M[a] and M[b] > 0: bear.append(b + K)
# 2) сбор стопов (пружина / ложный пробой) по 20 дням
sweep_dn = [i for i in range(START, n) if L[i] < min(L[i - 20:i]) and C[i] > min(L[i - 20:i])]
sweep_up = [i for i in range(START, n) if H[i] > max(H[i - 20:i]) and C[i] < max(H[i - 20:i])]
brk_dn = [i for i in range(START, n) if C[i] < min(L[i - 20:i])]          # настоящий пробой вниз — для сравнения
brk_up = [i for i in range(START, n) if C[i] > max(H[i - 20:i])]
def block(idx):
    halves = {'до 2021': [i for i in idx if D[i] < '2021-01-01'], 'с 2021': [i for i in idx if D[i] >= '2021-01-01']}
    return {'всего': {h: stat(idx, h) for h in (10, 30)}, **{k: {h: stat(v, h) for h in (10, 30)} for k, v in halves.items()}}
# 3) точное правило «выдох» робота (система C, шорт; tools/paper.py): максимум по закрытию ±3 дня, 5–60 дней от прошлого,
#    цена выше, MACD ниже и > 0, |MACD| ≥ 0,5σ за 100 дней; вход на закрытии следующего дня, ход за 14 дней (срок сделки)
import statistics as _st
sh, Hp = [], []
for i in range(40, n):
    p = i - 3
    if p - 3 < 35: continue
    sd = _st.pstdev(M[max(0, p - 100):p + 1]) or 1
    if C[p] == max(C[p - 3:p + 4]):
        if Hp and 5 <= p - Hp[-1] <= 60 and C[p] > C[Hp[-1]] and M[p] < M[Hp[-1]] and M[p] > 0 and abs(M[p]) >= 0.5 * sd: sh.append(i)
        Hp.append(p)
def ex(idx):
    v = [C[i + 15] / C[i + 1] - 1 for i in idx if i + 15 < n]
    return {'n': len(v), 'ниже через 14 дн': sum(x < 0 for x in v), 'avg': round(S.mean(v) * 100, 1)} if v else None
out_vyd = {'до 2024': ex([i for i in sh if D[i] < '2024-01-11']), 'с 2024 (отрезок выбора фаворита)': ex([i for i in sh if D[i] >= '2024-01-11'])}
out = {'период': [D[START], D[-1]], 'обычный день': base,
       'бычья дивергенция': block(bull), 'медвежья дивергенция': block(bear),
       'сбор стопов снизу (тень ниже 20-дн. минимума, закрытие выше)': block(sweep_dn),
       'пробой вниз (закрытие ниже 20-дн. минимума)': block(brk_dn),
       'сбор стопов сверху (тень выше 20-дн. максимума, закрытие ниже)': block(sweep_up),
       'пробой вверх (закрытие выше 20-дн. максимума)': block(brk_up),
       'выдох робота (система C, шорт)': out_vyd,
       'base_halves': {k: {h: stat([i for i in range(START, n) if (D[i] < '2021-01-01') == (k == 'до 2021')], h) for h in (10, 30)} for k in ('до 2021', 'с 2021')}}
os.makedirs(os.path.join(ROOT, 'data', 'research'), exist_ok=True)
json.dump(out, open(os.path.join(ROOT, 'data', 'research', 'market_language.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, v in out.items():
    if k == 'период': print(k, v); continue
    print(k); print('  ', json.dumps(v, ensure_ascii=False))
