# МАКРО-КОМПАС (13.12.2026, по просьбе Shinobi_Di). Только фон и пометки — на входы и выходы НЕ влияет (закон п.10).
# Считает из FRED (../data/fred_*.csv), без pandas — работает в автосборке GitHub.
#   P  — индекс «цены денег»: −(z реальной доходности 10л + z доллара + z NFCI)/3, где z — изменение за 126 дн.,
#        делённое на его стандартное отклонение. Выше нуля = деньги дешевеют.
#   S  — сигнальная линия EMA40 от P. Пересечения P/S: «откат над нулём» — бычье, «перегрев» и «спуск под нулём» — медвежье.
#   Q  — чистая ликвидность ФРС (баланс − TGA − обратное РЕПО), изменение за 90 дн., %.
#   Ветер (с 28.12, 275): знак быстрой линии EMA20(P), держится 7 дней — выше нуля попутный, ниже встречный. Q на ветер не влияет.
#   (до 28.12: попутный при P>0 и Q>−1%, встречный при P<0 и Q<+1%, иначе смешанный)
# Вероятности по типам сигналов — из реплея (эпоха ETF, 2024+), с n. Меньше 10 случаев — «мало данных».
import csv, json, math, datetime as dt, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); DD = os.path.join(HERE, '..', 'data')
D = json.load(open(os.path.join(HERE, 'data.json')))
days = [r[0] for r in D['day']]
d0, d1 = dt.date(2013, 1, 1), dt.date.fromisoformat(days[-1])   # с 2013: z-оценки по всей истории
CAL = [d0 + dt.timedelta(days=i) for i in range((d1 - d0).days + 1)]


def series(name, lag):
    p = os.path.join(DD, f'fred_{name}.csv')
    if not os.path.exists(p): return None
    obs = []
    for r in csv.reader(open(p)):
        try: obs.append((dt.date.fromisoformat(r[0]), float(r[1])))
        except Exception: pass
    obs.sort(); out = []; j = -1
    for d in CAL:
        t = d - dt.timedelta(days=lag)            # данные известны с запаздыванием
        while j + 1 < len(obs) and obs[j + 1][0] <= t: j += 1
        out.append(obs[j][1] if j >= 0 else None)
    return out


def chg(a, n, log=False):
    o = [None] * len(a)
    for i in range(n, len(a)):
        if a[i] is not None and a[i - n] is not None and (not log or (a[i] > 0 and a[i - n] > 0)):
            o[i] = (math.log(a[i]) - math.log(a[i - n])) if log else a[i] - a[i - n]
    return o


def zs(a):
    """13.12: без заглядывания вперёд — делим на стандартное отклонение, известное НА ТОТ ДЕНЬ (растущее окно, ≥1 год)."""
    o = [None] * len(a); n = 0; s1 = 0.0; s2 = 0.0
    for i, x in enumerate(a):
        if x is None: continue
        n += 1; s1 += x; s2 += x * x
        if n >= 365:
            m = s1 / n; sd = max((s2 / n - m * m), 1e-12) ** .5; o[i] = x / sd
    return o


def first_release(name):
    """13.12: NFCI ФРС Чикаго задним числом пересматривает. Берём ПЕРВУЮ публикацию и считаем её известной только с даты выхода —
    так робот видит ровно то, что видел рынок в тот день (без подглядывания в поздние пересмотры)."""
    p = os.path.join(DD, f'fred_{name}_first.csv')
    if not os.path.exists(p): return None
    obs = []
    for r in csv.DictReader(open(p)):
        try: obs.append((dt.date.fromisoformat(r['published']), float(r[name])))
        except Exception: pass
    obs.sort(); out = []; j = -1
    for d in CAL:
        while j + 1 < len(obs) and obs[j + 1][0] <= d: j += 1
        out.append(obs[j][1] if j >= 0 else None)
    return out


RY, USD, NF = series('DFII10', 1), series('DTWEXBGS', 7), (first_release('NFCI') or series('NFCI', 7))   # доллар ФРС публикует раз в неделю → запаздывание 7 дн.
W, T, R = series('WALCL', 2), series('WTREGEN', 2), series('RRPONTSYD', 1)
if not (RY and USD and NF):
    print('макро: нет рядов FRED — пропускаю'); sys.exit(0)
a, b, c = zs(chg(RY, 126)), zs(chg(USD, 126, True)), zs(chg(NF, 126))
# 28.12.2026 (274): индекс без NFCI (Shinobi_Di: «нет времени ждать — переделать индикатор и отслеживать по нему сейчас»).
# Проверка (tools/research/macro_zero_deep.py): сигнал «деньги дешевеют» несут реальная доходность и доллар (каждая отдельно: BTC через
# 4 мес. выше в 13 из 15), NFCI сам по себе — шум (10 из 18) и отчасти повторяет сам рынок (спреды, волатильность). Без NFCI проявилась
# и сторона «дорогих денег»: после пересечения нуля вниз BTC ниже в 10 из 15. Прежний индекс с NFCI считаем тенью (P3) для сравнения.
P3 = [None if None in (x, y, z) else -(x + y + z) / 3 for x, y, z in zip(a, b, c)]
P = [None if None in (x, y) else -(x + y) / 2 for x, y in zip(a, b)]
S = [None] * len(P); e = None; k = 2 / 41
for i, x in enumerate(P):
    if x is None: continue
    e = x if e is None else x * k + e * (1 - k); S[i] = e
NL = [None if None in (w, t) else w / 1000 - t / 1000 - (r or 0) for w, t, r in zip(W or [None] * len(CAL), T or [None] * len(CAL), R or [None] * len(CAL))]
Q = chg(NL, 90, True)

# пересечения P/S
X = []; prev = None
for i, (p, s) in enumerate(zip(P, S)):
    if p is None or s is None: continue
    sg = 1 if p > s else -1
    if prev is not None and sg != prev:
        zone = 1 if p > 0 else -1
        kind = 1 if (sg == -1 and zone == 1) else (-1 if ((sg == 1 and zone == 1) or (sg == -1 and zone == -1)) else 0)
        X.append({'d': CAL[i].isoformat(), 'dir': sg, 'zone': zone, 'kind': kind, 'p': round(p, 2)})
    prev = sg
idx = {d.isoformat(): i for i, d in enumerate(CAL)}


def last_kind(day, n=60):
    """тип последнего пересечения за n дней до даты (вкл.): 1 бычье, −1 медвежье, 0 нет/нейтр."""
    lo = (dt.date.fromisoformat(day) - dt.timedelta(days=n)).isoformat(); r = 0
    for x in X:
        if lo <= x['d'] <= day: r = x['kind']
    return r


def wind_at(i):
    p, q = P[i], Q[i]
    if p is None: return 0
    if p > 0 and (q is None or q > -0.01): return 1
    if p < 0 and (q is None or q < 0.01): return -1
    return 0


# вероятности по типам сигналов фаворита (реплей)
RP = D.get('replay', {}); prob = {}
for acc in ('C', 'E'):
    for t in RP.get(acc, {}).get('trades', []):
        if t.get('d') not in idx: continue
        key = f"{acc} {'LONG' if t['dir'] > 0 else 'SHORT'}"
        k_ = last_kind(t['d']) * (1 if t['dir'] > 0 else -1)
        m = 'попутное' if k_ == 1 else ('встречное' if k_ == -1 else 'нет')
        for kk in ('все', m):
            s_ = prob.setdefault(key, {}).setdefault(kk, [0, 0]); s_[0] += t['pnl'] > 0; s_[1] += 1
prob = {k: {kk: {'win': v[0], 'n': v[1], 'p': round(v[0] / v[1] * 100) if v[1] else None} for kk, v in g.items()} for k, g in prob.items()}

i = len(CAL) - 1
while i > 0 and P[i] is None: i -= 1
# цена BTC для проверки стрелок глазами + счёт угаданных значимых стрелок (90 дн.)
BTC = {}
for r in csv.reader(open(os.path.join(DD, 'btc_daily.csv'))):
    try: BTC[r[0]] = float(r[4])
    except Exception: pass
for r in D['day']: BTC[r[0]] = float(r[3])
bk = sorted(BTC)
def px(d):
    import bisect; j = bisect.bisect_left(bk, d); return BTC[bk[min(j, len(bk) - 1)]]
SIG = []; last = '2000-01-01'
for x in X:
    if x['kind'] == 0 or abs(x['p']) < 0.3: continue
    if (dt.date.fromisoformat(x['d']) - dt.date.fromisoformat(last)).days < 15: continue
    last = x['d']; d90 = (dt.date.fromisoformat(x['d']) + dt.timedelta(days=90)).isoformat()
    y = dict(x); y['n'] = (SIG[-1]['n'] + 1) if SIG and SIG[-1]['zone'] == x['zone'] else 1   # номер по счёту в зоне
    if d90 <= bk[-1]:
        r_ = px(d90) / px(x['d']) - 1; y['r90'] = round(r_ * 100, 1); y['hit'] = (r_ > 0) == (x['kind'] > 0)
    SIG.append(y)
# 13.12 (после замечания Shinobi_Di): «трейдерское» сглаживание — EMA20 кривой против EMA60, как MACD.
# Тест (research/macro_smooth.py): разворот самой экономики продолжается в 65% случаев (сырые пересечения — 51%),
# а вот BTC по стрелкам угадывается ≈ как монетка (40–60% при базе 59%) — поэтому прогнозных стрелок для BTC больше нет.
def ema(a, n):
    o = [None] * len(a); e = None; k = 2 / (n + 1)
    for i, x in enumerate(a):
        if x is None: continue
        e = x if e is None else x * k + e * (1 - k); o[i] = e
    return o
A20, B60 = ema(P, 20), ema(P, 60); TR = []; run = 0; prev_sg = None; cur = None; ST = [0] * len(CAL)   # ST — фаза цикла на каждый день
for i, (x, y) in enumerate(zip(A20, B60)):
    ST[i] = cur or 0
    if x is None or y is None: continue
    sg = 1 if x > y else -1
    run = run + 1 if sg == prev_sg else 1; prev_sg = sg
    # разворот засчитываем, когда новое направление держится 7 дней подряд (без заглядывания вперёд) и отличается от прошлого
    if run == 7 and sg != cur:
        if cur is not None: TR.append({'d': CAL[i].isoformat(), 'dir': sg, 'p': round(x, 2)})
        cur = sg
# 28.12.2026 (275): ОДНО СОСТОЯНИЕ ДЛЯ ВСЕЙ ВКЛАДКИ (Shinobi_Di: «деньги дорожают и смешанный ветер — путает; объединить или правильно
# обозначить»). Раньше было три разные мерки: ветер (знак P и количество денег Q), плашка «Сейчас» (последнее пересечение P и сигнальной)
# и вертикальные линии (быстрая через 0). Теперь одна: знак БЫСТРОЙ линии (EMA20 цены денег), засчитан, когда держится 7 дней подряд.
# Выше нуля — деньги дешёвые (ветер попутный), ниже — дорогие (встречный). Количество денег (Q) показываем отдельно, на вывод не влияет:
# проверка 28.12 — его пересечения дают ~61%, как обычные дни. Смены состояния (ZC) — вертикальные линии; итог — цена BTC через 120 дн.
WS = [0] * len(CAL); _st = 0; _run = 0; _prev = None; ZC = []
for i, x in enumerate(A20):
    if x is not None:
        sg = 1 if x > 0 else -1; _run = _run + 1 if sg == _prev else 1; _prev = sg
        if _run == 7 and sg != _st:
            if _st != 0: ZC.append({'d': CAL[i].isoformat(), 'dir': sg, 'f': round(x, 2)})
            _st = sg
    WS[i] = _st
def wind_at(i): return WS[i]
import bisect as _bs
def _seg(d0, d1):
    a = _bs.bisect_left(bk, d0); b = _bs.bisect_right(bk, d1); return [BTC[k] for k in bk[a:b]]
for z in ZC:
    e = (dt.date.fromisoformat(z['d']) + dt.timedelta(days=120)).isoformat(); z['p'] = px(z['d'])
    if e <= bk[-1]: z['r'] = round(px(e) / z['p'] - 1, 4)
def _zs(dr):
    v = sorted(z['r'] for z in ZC if z['dir'] == dr and z['d'] >= '2016-01-01' and 'r' in z)
    return {'n': len(v), 'up': sum(x > 0 for x in v), 'med': v[len(v) // 2] if v else 0}
ZCS = {'up': _zs(1), 'dn': _zs(-1), 'from': '2016-01-01'}
_g = {1: [], -1: []}
for j in range(0, len(CAL), 3):
    d = CAL[j].isoformat(); e = (CAL[j] + dt.timedelta(days=120)).isoformat()
    if d < '2016-01-01' or e > bk[-1] or WS[j] == 0: continue
    p0 = px(d); sg_ = _seg(d, e); _g[WS[j]].append((px(e) / p0 - 1, min(sg_) / p0 - 1))
ZREG = {str(k): {'n': len(v), 'up': round(sum(a > 0 for a, b in v) / len(v) * 100), 'dd': round(sorted(b for a, b in v)[len(v) // 2] * 100)} for k, v in _g.items() if v}
ST_TURN = ST; ST = WS   # фон, «цикл» у сигналов и таблица фаворита — то же состояние; повороты быстрой/медленной (TR) — только в «подробнее»
# ПРОВЕРКА ТОЧНОГО АЛГОРИТМА СТРЕЛОК (то, что на странице): продолжила ли экономика поворот через 30/60 дн. и что сделал BTC за 90 дн.
TS = {'n': 0, 'c30': 0, 'c60': 0, 'b90': 0, 'nb': 0, 'up_b': [0, 0], 'dn_b': [0, 0]}
for x in TR:
    i0 = idx.get(x['d'])
    if i0 is None or i0 + 60 >= len(CAL): continue
    TS['n'] += 1
    TS['c30'] += (A20[i0 + 30] - A20[i0]) * x['dir'] > 0
    TS['c60'] += (A20[i0 + 60] - A20[i0]) * x['dir'] > 0
    d90 = (CAL[i0] + dt.timedelta(days=90)).isoformat()
    if d90 <= bk[-1]:
        up = px(d90) > px(x['d']); TS['nb'] += 1; TS['b90'] += up == (x['dir'] > 0)
        k_ = 'up_b' if x['dir'] > 0 else 'dn_b'; TS[k_][0] += up; TS[k_][1] += 1
base_up = [0, 0]
for j in range(len(CAL) - 90):
    d = CAL[j].isoformat()
    if d >= '2014-01-01' and d in BTC:
        base_up[0] += px((CAL[j] + dt.timedelta(days=90)).isoformat()) > BTC[d]; base_up[1] += 1
TS['base'] = round(base_up[0] / base_up[1] * 100) if base_up[1] else None
# с 2024 года (эпоха ETF) — то, что Shinobi_Di берёт за основу
T24 = {'up': [0, 0], 'dn': [0, 0], 'from': '2024-01-01'}
for x in TR:
    if x['d'] < '2024-01-01': continue
    i0 = idx.get(x['d']); d90 = (CAL[i0] + dt.timedelta(days=90)).isoformat()
    if d90 > bk[-1]: continue
    up = px(d90) > px(x['d'])
    if x['dir'] > 0: T24['up'][0] += up; T24['up'][1] += 1
    else: T24['dn'][0] += (not up); T24['dn'][1] += 1
# по зонам (13.12, вопрос Shinobi_Di): где был поворот — над нулём (>0,2), у нуля, под нулём (<−0,2)
ZN = {}
for x in TR:
    i0 = idx.get(x['d']); d90 = (CAL[i0] + dt.timedelta(days=90)).isoformat()
    x['z'] = 1 if A20[i0] > 0.2 else (-1 if A20[i0] < -0.2 else 0)
    if d90 > bk[-1]: continue
    ok = (px(d90) > px(x['d'])) == (x['dir'] > 0)
    for per in ('2014', '2024'):
        if x['d'] >= per + '-01-01':
            k = f"{per}|{'up' if x['dir'] > 0 else 'dn'}|{x['z']}"; ZN.setdefault(k, [0, 0]); ZN[k][0] += ok; ZN[k][1] += 1
done = [y for y in SIG if 'hit' in y]
first = [y for y in done if y['n'] == 1]
step = 7  # история по неделям (компактно), последние 3 года — по дням
F3 = ema(P3, 20)   # 28.12 (274): тень — быстрая линия прежнего индекса с NFCI, колонка 9
hist = [[CAL[j].isoformat(), round(P[j], 3), round(S[j], 3), None if Q[j] is None else round(Q[j] * 100, 2), BTC.get(CAL[j].isoformat()), wind_at(j), None if A20[j] is None else round(A20[j], 3), None if B60[j] is None else round(B60[j], 3), ST[j], None if F3[j] is None else round(F3[j], 3)]
        for j in range(len(CAL)) if P[j] is not None and S[j] is not None and (j % step == 0 or j > len(CAL) - 1100)]
# 13.12: фон для фаворита — ЦИКЛ экономики (▲…▼) на дату входа; доля сделок в плюсе по реплею
probc = {}
for acc in ('C', 'E'):
    for t in RP.get(acc, {}).get('trades', []):
        j = idx.get(t.get('d'))
        if j is None: continue
        key = f"{acc} {'LONG' if t['dir'] > 0 else 'SHORT'}"; m = {1: 'дешевеют', -1: 'дорожают'}.get(ST[j], 'нет')
        for kk in ('все', m):
            s_ = probc.setdefault(key, {}).setdefault(kk, [0, 0]); s_[0] += t['pnl'] > 0; s_[1] += 1
probc = {k: {kk: {'win': v[0], 'n': v[1], 'p': round(v[0] / v[1] * 100) if v[1] else None} for kk, v in g.items()} for k, g in probc.items()}
D['compass'] = {
    'upd': CAL[i].isoformat(), 'P': round(P[i], 3), 'S': round(S[i], 3),
    'Q': None if Q[i] is None else round(Q[i] * 100, 2), 'NL': None if NL[i] is None else round(NL[i] / 1000, 3),
    'wind': wind_at(i), 'last': X[-1] if X else None, 'kind60': last_kind(CAL[i].isoformat()),
    'hist': hist, 'cross': X[-120:], 'sig': SIG, 'trend': TR[-80:], 'tstat': TS, 't24': T24, 'zn': ZN, 'probc': probc, 'cyc': WS[i], 'cyc_from': ZC[-1]['d'] if ZC else None, 'zc': ZC, 'zcs': ZCS, 'zreg': ZREG, 'hits': [sum(y['hit'] for y in done), len(done)], 'hits1': [sum(y['hit'] for y in first), len(first)], 'prob': prob,
    'shadow': {'name': 'с NFCI (до 28.12)', 'P': None if P3[i] is None else round(P3[i], 3), 'fast': None if F3[i] is None else round(F3[i], 3)},
    'note': 'Фон, не сигнал. Метка и вероятности — эпоха ETF (2024+); на 12 годах эффект не подтверждён. В правила — после 15+ живых случаев.',
}
json.dump(D, open(os.path.join(HERE, 'data.json'), 'w'), ensure_ascii=False)
w = {1: 'попутный', -1: 'встречный', 0: 'смешанный'}[D['compass']['wind']]
print(f"макро: {CAL[i]} P={P[i]:+.2f} S={S[i]:+.2f} Q={D['compass']['Q']}% ветер {w}; пересечений {len(X)}; вероятности {json.dumps({k: v['все'] for k, v in prob.items()}, ensure_ascii=False)}")
