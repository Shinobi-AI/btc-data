"""28.12.2026 · Гипотеза Shinobi_Di: «дешёвые деньги — вкладывают в рисковое, дорогие — выводят; быстрая и медленная линия на макро,
по их пересечениям — кульминации BTC (вершины и дно)». Только исследование, на сайт и в правила не идёт (З6).
Кульминации — зигзаг по дневным закрытиям (разворот ≥30% и ≥40%). Сигналы:
 a) повороты экономики compass.trend (быстрая/медленная, засчитаны через 7 дн.)   a2) смены цвета E в macro2.par.w (держится 3 недели)
 b) быстрая линия экономики пересекает 0       c) ликвидность Q (90 дн.) — EMA 4 и 13 недель      d) баланс ФРС — EMA 13 и 26 недель
Попадание: ▼ → вершина в окне [0; +120 дн.], ▲ → дно в том же окне. Полнота: доля кульминаций, перед которой за 0–120 дн. был сигнал нужного знака.
База: те же сигналы, сдвинутые по кругу на случайный срок (сохраняет частоту и интервалы), 2000 раз; плюс случайные даты (перестановка)."""
import json, csv, bisect, random, datetime as dt, os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = json.load(open(R + '/build/data.json')); C = D['compass']
bd = [(r['date'], float(r['close'])) for r in csv.DictReader(open(R + '/data/btc_daily.csv'))]
BD = [x[0] for x in bd]; BV = [x[1] for x in bd]
day = lambda s: dt.date.fromisoformat(s).toordinal()
BO = [day(x) for x in BD]

def zigzag(th):
    # классический зигзаг по закрытиям
    piv = []; mode = None; hi = lo = 0
    for i in range(1, len(BV)):
        if mode in (None, 'up'):
            if BV[i] > BV[hi]: hi = i
            if BV[i] <= BV[hi] * (1 - th):
                if mode is None or mode == 'up': piv.append(('top', hi)); mode = 'down'; lo = i; continue
        if mode in (None, 'down'):
            if BV[i] < BV[lo]: lo = i
            if BV[i] >= BV[lo] * (1 + th):
                piv.append(('bot', lo)); mode = 'up'; hi = i
    # убираем возможные дубли одного типа подряд (оставляем экстремальный)
    out = []
    for k, i in piv:
        if out and out[-1][0] == k:
            j = out[-1][1]
            if (k == 'top' and BV[i] > BV[j]) or (k == 'bot' and BV[i] < BV[j]): out[-1] = (k, i)
        else: out.append((k, i))
    return [{'k': k, 'd': BD[i], 'o': BO[i], 'p': round(BV[i])} for k, i in out]

def ema(a, n):
    k = 2 / (n + 1); o = []; e = None
    for v in a:
        e = v if e is None else e + k * (v - e); o.append(e)
    return o

def crosses(ds, f, s, start=0):
    out = []
    for i in range(max(1, start), len(ds)):
        a, b = f[i - 1] - s[i - 1], f[i] - s[i]
        if a <= 0 < b: out.append((ds[i], 1))
        elif a >= 0 > b: out.append((ds[i], -1))
    return out

H = C['hist']
sig = {}
sig['a) повороты экономики (быстрая/медленная)'] = [(x['d'], x['dir']) for x in C['trend']]
W = D['macro2']['par']['w']
sig['a2) смены цвета экономики E (3 недели)'] = [(W[i][0], W[i][1]) for i in range(1, len(W)) if W[i][1] != W[i - 1][1] and W[i][1] in (1, -1)]
# b) быстрая линия пересекает 0
hf = [(r[0], r[6]) for r in H if r[6] is not None]
sig['b) быстрая линия экономики пересекает 0'] = crosses([x[0] for x in hf], [x[1] for x in hf], [0] * len(hf))
# c) ликвидность Q по неделям, EMA 4/13
qw = [(r[0], r[7]) for r in W if r[7] is not None]
qd = [x[0] for x in qw]; qv = [x[1] for x in qw]
sig['c) ликвидность ФРС 90 дн.: EMA 4 / 13 нед.'] = crosses(qd, ema(qv, 4), ema(qv, 13), start=13)
# d) баланс ФРС EMA 13/26
fw = D['macro2']['fedx']['w']; fd_ = [x[0] for x in fw]; fv = [x[1] for x in fw]
sig['d) баланс ФРС: EMA 13 / 26 нед.'] = crosses(fd_, ema(fv, 13), ema(fv, 26), start=26)

WIN = 120
LAST = BO[-1]

def evaluate(S, piv, win=WIN, lo=None, hi=None):
    S = [(o, d) for o, d in S if lo <= o <= hi - win]
    hit = 0
    tops = [p['o'] for p in piv if p['k'] == 'top']; bots = [p['o'] for p in piv if p['k'] == 'bot']
    for o, d in S:
        arr = tops if d < 0 else bots
        j = bisect.bisect_left(arr, o)
        if j < len(arr) and arr[j] - o <= win: hit += 1
    # полнота
    pv = [p for p in piv if lo + win <= p['o'] <= hi]
    dn = sorted(o for o, d in S if d < 0); up = sorted(o for o, d in S if d > 0)
    caught = 0
    for p in pv:
        arr = dn if p['k'] == 'top' else up
        j = bisect.bisect_right(arr, p['o']) - 1
        if j >= 0 and p['o'] - arr[j] <= win: caught += 1
    return {'n': len(S), 'hit': hit, 'prec': round(hit / len(S) * 100) if S else None, 'piv': len(pv), 'caught': caught,
            'rec': round(caught / len(pv) * 100) if pv else None}

random.seed(13)
res = {'window_days': WIN, 'pivots': {}, 'signals': {}}
for th in (0.30, 0.40):
    piv = [p for p in zigzag(th)][:-1]   # последний разворот не подтверждён до конца
    res['pivots'][f'{int(th*100)}%'] = [(p['k'], p['d'], p['p']) for p in piv]
    for name, S0 in sig.items():
        S = [(day(d), v) for d, v in S0]
        lo = max(day('2015-01-01'), min(o for o, _ in S)); hi = LAST
        obs = evaluate(S, piv, lo=lo, hi=hi)
        span = hi - lo
        # база 1: круговой сдвиг всех сигналов на случайный срок
        P1 = []; R1 = []
        for _ in range(2000):
            sh = random.randint(60, span - 60)
            Ss = [((o - lo + sh) % span + lo, v) for o, v in S if lo <= o <= hi]
            e = evaluate(Ss, piv, lo=lo, hi=hi); P1.append(e['prec']); R1.append(e['rec'])
        # база 2: те же знаки, случайные даты
        P2 = []
        dirs = [v for o, v in S if lo <= o <= hi - WIN]
        for _ in range(2000):
            Ss = [(random.randint(lo, hi - WIN), v) for v in dirs]
            P2.append(evaluate(Ss, piv, lo=lo, hi=hi)['prec'])
        m = lambda a: round(sum(a) / len(a), 1)
        pv = lambda a, x: round(sum(1 for v in a if v is not None and v >= x) / len(a), 3)
        res['signals'].setdefault(name, {})[f'{int(th*100)}%'] = {**obs, 'base_shift_prec': m(P1), 'base_shift_rec': m(R1),
            'base_rand_prec': m(P2), 'p_prec_shift': pv(P1, obs['prec']), 'p_rec_shift': pv(R1, obs['rec']), 'p_prec_rand': pv(P2, obs['prec'])}

# сдвиг-проверка: доходность BTC через 120 дн. после ▼ и ▲ (для справки)
def fwd(o, k=120):
    i = bisect.bisect_left(BO, o); j = bisect.bisect_left(BO, o + k)
    return BV[j] / BV[i] - 1 if j < len(BV) and i < len(BV) else None
for name, S0 in sig.items():
    for d in (-1, 1):
        a = sorted(x for x in (fwd(day(s)) for s, v in S0 if v == d and s >= '2015-01-01') if x is not None)
        if a: res['signals'][name][('▼' if d < 0 else '▲') + ' BTC через 120 дн.'] = {'n': len(a), 'med': round(a[len(a)//2]*100, 1), 'up': round(sum(x > 0 for x in a)/len(a)*100)}
a = sorted(BV[j]/BV[i]-1 for i in range(len(BV)) for j in [bisect.bisect_left(BO, BO[i]+120)] if j < len(BV) and BD[i] >= '2015-01-01')
res['base_120d'] = {'n': len(a), 'med': round(a[len(a)//2]*100, 1), 'up': round(sum(x > 0 for x in a)/len(a)*100)}
# детально для a) при 30%: каждый поворот и ближайшая кульминация
piv = zigzag(0.30)[:-1]
det = []
for d, v in sig['a) повороты экономики (быстрая/медленная)']:
    if d < '2015-01-01': continue
    o = day(d); arr = [p for p in piv if p['k'] == ('top' if v < 0 else 'bot') and p['o'] >= o]
    nx = arr[0] if arr else None
    det.append((d, '▼' if v < 0 else '▲', nx['d'] if nx else None, (nx['o'] - o) if nx else None, nx['p'] if nx else None))
res['detail_a_30'] = det
# проверка с окном 180 дн. (опережение экономики 3–4 мес.) — только a, a2, b, база — круговой сдвиг
piv = zigzag(0.30)[:-1]; res['win180_30%'] = {}
for name in list(sig)[:3]:
    S = [(day(d), v) for d, v in sig[name]]; lo = max(day('2015-01-01'), min(o for o, _ in S)); hi = LAST; span = hi - lo
    obs = evaluate(S, piv, win=180, lo=lo, hi=hi); P1 = []
    for _ in range(1000):
        sh = random.randint(60, span - 60); P1.append(evaluate([((o - lo + sh) % span + lo, v) for o, v in S if lo <= o <= hi], piv, win=180, lo=lo, hi=hi)['prec'])
    res['win180_30%'][name] = {**obs, 'base_shift_prec': round(sum(P1) / len(P1), 1)}
res['zigzag30_full_tail'] = [(p['k'], p['d'], p['p']) for p in zigzag(0.30)[-4:]]
json.dump(res, open('/tmp/macro_culm.json', 'w'), ensure_ascii=False, indent=1)
for th, pv_ in res['pivots'].items(): print(th, len(pv_), pv_)
for name, v in res['signals'].items():
    print('\n' + name)
    for k, x in v.items(): print('  ', k, x)
print('\nбаза 120 дн.', res['base_120d'])
print('\nдеталь a) 30%:'); [print('  ', x) for x in det]
