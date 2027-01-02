# «ТРЕНД ПО СТОЛБИКАМ ДЕЛЬТЫ» — ПОСЛЕДНЯЯ НЕДЕЛЯ, МИНУТКИ (02.01.2027, идея Shinobi_Di по его старым скриншотам 3м).
# ПРАВИЛА ЗАПИСАНЫ ДО ЗАПУСКА, после результата не меняются. Исследование: сайт, робот и правила не трогает.
#
# Данные: фьючерс Binance BTCUSDT (как на его скриншотах), минутные свечи 26.12.2026–01.01.2027 UTC; 3м собраны из них.
# Дельта d = 2 × покупки по рынку ($) − весь объём ($). Шум = медиана |d| за 60 свечей до текущей.
# ФОРМА (вверх; вниз — зеркало):
#  1. в последних 60 свечах три самых больших зелёных пика (максимум среди ±3 соседей, выше 2 × шум) идут по времени вниз,
#     каждый ≤ 85% предыдущего, между соседними ≥ 3 свечей;
#  2. сигнал: зелёный столбик текущей свечи выше линии через 1-й и 3-й пик и выше 2 × шум, не позже 20 свечей после 3-го пика.
#  А — только это. Б — плюс «красные в конце нарастают»: сумма красных за последнюю треть окна ≥ 1,3 × средней трети до неё.
#  После сигнала пауза 30 свечей на сторону. Уровень НЕ требуется (с уровнем было 16.12: −0,33R).
# БАЗА: такой же сильный столбик (> 2 × шум) той же стороны, но без формы А (та же пауза).
# СЧИТАЕМ от открытия следующей свечи: доля «в сторону сигнала» и средний ход через 20 и 60 свечей; «выстрел» — ход в сторону
#  сигнала за 60 свечей минус ход против; сделка: стоп за край 60 свечей −0,05%, цель 2R, срок 80 свечей, комиссия 0,055% × 2,
#  стоп и цель в одной свече = стоп, риск 0,05–1,5% цены.
# КРИТЕРИЙ: «есть смысл продолжать», если форма лучше базы по среднему ходу через 60 свечей И сделка после комиссий в плюсе.
#  Неделя — мало, поэтому тем же кодом рядом длинная история 3м 2023-01…2026-11: она главная, если они расходятся.
import os, sys, json, zipfile, urllib.request, time, datetime as dt
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
C = '/tmp/bnb1m'; os.makedirs(C, exist_ok=True); DAYS = [(dt.date(2026, 12, 26) + dt.timedelta(k)).isoformat() for k in range(7)]
W = 60

def week():
    rows = []; miss = []
    for d in DAYS:
        fn = f'{C}/{d}.zip'; u = f'https://data.binance.vision/data/futures/um/daily/klines/BTCUSDT/1m/BTCUSDT-1m-{d}.zip'
        for k in range(3):
            try:
                if not os.path.exists(fn): urllib.request.urlretrieve(u, fn)
                break
            except Exception as e: print('повтор', d, e); time.sleep(3)
        else: miss.append(d); continue
        z = zipfile.ZipFile(fn)
        for ln in z.read(z.namelist()[0]).decode().splitlines():
            if ln[:1].isdigit(): p = ln.split(','); rows.append((int(p[0]), *map(float, (p[1], p[2], p[3], p[4], p[7], p[10]))))
    a = np.array(rows); return a[np.argsort(a[:, 0])], miss

def to3(a):
    k = (a[:, 0] // 180000).astype(np.int64); _, s = np.unique(k, return_index=True); e = np.r_[s[1:], len(a)]
    return np.array([(a[i, 0], a[i, 1], a[i:j, 2].max(), a[i:j, 3].min(), a[j - 1, 4], a[i:j, 5].sum(), a[i:j, 6].sum()) for i, j in zip(s, e) if j - i == 3])

def signals(A, side):
    t, o, h, l, c, q, b = A.T; x = (2 * b - q) * side; n = len(x); ab = np.abs(x); N = np.full(n, np.nan); S = sw(ab, W)
    for i in range(0, n - W, 20000): m = S[i:min(i + 20000, n - W)]; N[W + i:W + i + len(m)] = np.median(m, 1)
    pk = np.zeros(n, bool); p = sw(np.pad(x, 3, constant_values=-np.inf), 7); pk = (x > 0) & (x >= p.max(1))
    A_, B_, Z = [], [], []; ca = cb = cz = -1
    for i in np.where(x > 2 * N)[0]:
        if i + 82 >= n: break
        g = np.arange(i - W, i - 2)[pk[i - W:i - 2]]   # пик подтверждён тремя свечами справа — будущего не видим
        g = g[x[g] > 2 * N[i]]; ok = False
        if len(g) >= 3:
            g = np.sort(g[np.argsort(x[g])[-3:]]); v = x[g]
            ok = v[1] <= .85 * v[0] and v[2] <= .85 * v[1] and min(g[1] - g[0], g[2] - g[1]) >= 3 and i - g[2] <= 20 and x[i] > v[0] + (v[2] - v[0]) * (i - g[0]) / (g[2] - g[0])
        if ok:
            if i >= ca: A_.append(i); ca = i + 30
            r = -np.minimum(x[i - W:i], 0)
            if r[40:].sum() >= 1.3 * r[:40].sum() / 2 and i >= cb: B_.append(i); cb = i + 30
        elif i >= cz: Z.append(i); cz = i + 30
    return A_, B_, Z

def outcome(A, i, side):
    t, o, h, l, c, q, b = A.T; e = o[i + 1]; r = {'t': time.strftime('%d.%m %H:%M', time.gmtime(t[i] / 1000)), 's': side}
    for k in (20, 60): r[f'm{k}'] = (c[i + k] / e - 1) * 100 * side
    H, L = h[i + 1:i + 61].max(), l[i + 1:i + 61].min(); up, dn = (H / e - 1) * 100, (1 - L / e) * 100
    r['shot'] = (up - dn) * side; s = (l[i - W + 1:i + 1].min() * .9995) if side > 0 else (h[i - W + 1:i + 1].max() * 1.0005); R = (e - s) * side
    if .0005 * e < R < .015 * e:
        tp = e + 2 * R * side; z = (c[i + 80] - e) / R * side
        for j in range(i + 1, i + 81):
            if (l[j] <= s) if side > 0 else (h[j] >= s): z = -1.; break
            if (h[j] >= tp) if side > 0 else (l[j] <= tp): z = 2.; break
        r['g'] = z; r['R'] = z - .0011 * e / R
    return r

def summ(L):
    if not L: return {'n': 0}
    f = lambda k: np.array([x[k] for x in L if k in x]); m = f('m60'); g = np.random.default_rng(17)
    ci = [round(float(v), 3) for v in np.percentile([g.choice(m, len(m)).mean() for _ in range(2000)], [2.5, 97.5])]
    R = f('R'); return {'n': len(L), 'в_сторону_20': round(float((f('m20') > 0).mean()), 2), 'в_сторону_60': round(float((m > 0).mean()), 2), 'ход60_%': round(float(m.mean()), 3), 'ci': ci,
        'выстрел_%': round(float(f('shot').mean()), 3), 'сделок': len(R), 'R_до_комиссии': round(float(f('g').mean()), 2) if len(R) else None, 'R': round(float(R.mean()), 2) if len(R) else None, 'в_плюс': round(float((R > 0).mean()), 2) if len(R) else None}

def block(A, name, keep=False):
    res = {'имя': name, 'свечей': len(A)}; al = {k: [] for k in 'АБ'}; al['база'] = []
    for side in (1, -1):
        for k, ix in zip(('А', 'Б', 'база'), signals(A, side)):
            L = [outcome(A, i, side) for i in ix]; al[k] += L; res[f"{k} {'вверх' if side > 0 else 'вниз'}"] = summ(L)
    for k, L in al.items(): res[f'{k} вместе'] = summ(L)
    if keep: res['случаи'] = [{k: round(v, 3) if isinstance(v, float) else v for k, v in x.items()} for x in sorted(al['А'], key=lambda z: (z['t'][3:5] != '12', z['t'][:2], z['t']))]
    for k, v in res.items():
        if k != 'случаи': print(name, '|', k, '|', json.dumps(v, ensure_ascii=False))
    return res

if __name__ == '__main__':
    W1, miss = week(); print('минуток', len(W1), 'нет дней', miss); O = {'дни': DAYS, 'нет_дней': miss, 'блоки': [block(W1, '1м неделя', True), block(to3(W1), '3м неделя', True)]}
    for x in O['блоки'][1]['случаи']: print(x)
    from delta_squeeze import load
    O['блоки'].append(block(load(), '3м 2023–2026'))
    os.makedirs('data/research', exist_ok=True); json.dump(O, open('data/research/delta_trend_week.json', 'w'), ensure_ascii=False, indent=1)
