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
        rows.setdefault(r[0], r)
    d = sorted(rows); c = [rows[s][3] for s in d]; Hh = [rows[s][1] for s in d]; Lw = [rows[s][2] for s in d]; n = len(d)
    def ser(f, lag):
        _, x = rd(f); p = sorted((dt.date.fromisoformat(a[0]) + dt.timedelta(days=lag), float(a[1])) for a in x if a[1] not in ('', '.')); ks = [q[0] for q in p]
        o = []
        for s in d:
            j = bisect.bisect_right(ks, dt.date.fromisoformat(s)) - 1; o.append(p[j][1] if j >= 0 else None)
        return o
    import os
    def ser_pit(f):   # точка во времени: значение доступно с даты ПЕРВОЙ публикации (ALFRED), без поздних пересмотров
        _, x = rd(f); p = sorted((dt.date.fromisoformat(a[2]), float(a[1])) for a in x if len(a) > 2 and a[2] and a[1] not in ('', '.')); ks = [q[0] for q in p]
        o = []
        for s_ in d:
            j = bisect.bisect_right(ks, dt.date.fromisoformat(s_)) - 1; o.append(p[j][1] if j >= 0 else None)
        return o
    PIT = os.path.exists(f'{R}/data/fred_NFCI_first.csv') and os.path.exists(f'{R}/data/fred_ICSA_first.csv') and not globals().get('NO_PIT')
    if PIT: nf = ser_pit('fred_NFCI_first.csv'); ic = ser_pit('fred_ICSA_first.csv')
    else: nf = ser('fred_NFCI.csv', 7); ic = ser('fred_ICSA.csv', 5)
    mv = [MV.get(s) for s in d]
    ic26 = [None if i < 182 or ic[i] is None else ic[i] / min(v for v in ic[i-182:i+1] if v) - 1 for i in range(n)]
    hm, hn, hl = [], [], []; idx = [None] * n; val = [None] * n
    def pr(v, h): return None if v is None or len(h) < 365 else bisect.bisect_right(h, v) / len(h)
    for i in range(n):
        a, b, e = pr(mv[i], hm), pr(nf[i], hn), pr(ic26[i], hl)
        _cmp = globals().get('COMP', 'NL')
        if _cmp == 'NL' and None not in (b, e): idx[i] = (((1 - b) + (1 - e)) / 2 - 0.5) * 200
        elif _cmp == 'L' and e is not None: idx[i] = ((1 - e) - 0.5) * 200
        elif _cmp == 'N' and b is not None: idx[i] = ((1 - b) - 0.5) * 200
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
            ev.append([d[i+1], 'bear' if sl[i] >= 30 else 'bull', round(sl[i])]); last = i   # дата = день подтверждения (известно только на его закрытии)
    out['ev'] = ev
    # СЧЁТ S (06.12.2026, проверено перебором 270 вариантов шорта; 22 лучше кэша в обеих половинах; выбран устойчивый по третям 2016–18/2019–22/2023–26):
    #  вне сигнала — держим BTC (спот); после ▼ — окно 120 дн.: кэш, а если цена ниже 50-дн. средней — шорт ×1;
    #  выход из шорта: закрытие выше максимума 20 дн. или стоп +15%; после выхода снова можно в шорт, если условие вернулось; по окончании окна — в BTC.
    #  06.12 (Shinobi_Di: «не закрылись при максимуме»): вне окна BTC держим только выше 200-дн. средней — классика без подбора параметров.
    #  2016–19: $23,5K/38% (было $32,3K/46%), 2020–26: $35,7K/32% (было $20,0K/67%), 2016–26: $867K/40% (было $647K/67%).
    #  Шорт держим без ежедневной перебалансировки (как на бирже). 2016–19: $32,3K, просадка 46% (только кэш $11,5K/45%, держать $13,3K/83%);
    #  2020–26: $20,0K, 67% (кэш $8,5K/71%, держать $6,0K/77%). Окно 90 дн. устойчиво НЕ было (1 из 3 третей) — честно помним, берём 120.
    bears = set(e[0] for e in ev if e[1] == 'bear')
    sm200 = [None] * n; acc2 = 0
    for i in range(n):
        acc2 += c[i]
        if i >= 200: acc2 -= c[i-200]
        if i >= 199: sm200[i] = acc2 / 200
    sm50 = [None] * n; acc = 0
    for i in range(n):
        acc += c[i]
        if i >= 50: acc -= c[i-50]
        if i >= 49: sm50[i] = acc / 50
    def run_s(start, short=False):
        bal = 1000.0; state = 1; until = -1; entry = None; seg0 = None; segp = None; tr = []
        pend = None; why = ''
        for i in range(n):
            if d[i] < start: continue
            if seg0 is None: seg0 = i; segp = c[i]
            # исполнение решения ВЧЕРАШНЕГО закрытия по сегодняшнему закрытию (без заглядывания)
            if pend is not None and pend != state:
                if state != 0:
                    e = segp; days = i - seg0; fund = (0.0003 * days if state < 0 else 0)   # шорт: фандинг/займ ~11% годовых
                    pnl = bal * state * (c[i] / e - 1) - bal * 0.001 - bal * fund; bal += pnl
                    tr.append({'d': d[seg0], 'dir': state, 'why': 'держим BTC' if state > 0 else ('шорт: медвежий тренд, пробой 20-дн. минимума' if short else 'шорт после ▼ (цена < 50 дн.)'), 'e': round(e), 'x': round(c[i]), 'xd': d[i], 'how': why,
                               'pnl': round(pnl, 2), 'bal': round(bal, 2), 'stp': round(e * (0.75 if state > 0 else (1.10 if short else 1.15))), 'mg': 1})
                state = pend; seg0 = i; segp = c[i]; entry = c[i] if pend == -1 else None
            if d[i] in bears and globals().get('USE_STRESS_IN_S', False): until = i + 120   # 06.12: на данных реального времени стресс вредит — в S выключен
            if i < until:
                want = state if state == -1 else 0
                if state != -1 and sm50[i] is not None and c[i] < sm50[i]: want = -1
                if state == -1:
                    if c[i] >= entry * 1.15: want = 0
                    elif i >= 20 and c[i] > max(Hh[i-20:i]): want = 0
            else: want = 1 if (sm200[i] is None or (c[i] > sm200[i] * 1.02 if state != 1 else c[i] > sm200[i] * 0.98)) else 0
            if short and i >= 20 and want == 0 and not (i < until):
                # S2 (06.12, без заглядывания, 6 заранее заданных вариантов, принят №2): шорт ×1 в медвежьем тренде —
                # цена и 50-дн. ниже 200-дн., 200-дн. падает (ниже, чем 20 дн. назад), вход на пробое 20-дн. минимума;
                # выход: закрытие выше 20-дн. максимума или стоп +10%
                bear_tr = sm200[i] and sm50[i] and sm200[i-20] and c[i] < sm200[i] and sm50[i] < sm200[i] and sm200[i] < sm200[i-20]
                if state == -1: want = 0 if (c[i] > entry * 1.10 or c[i] > max(Hh[i-20:i])) else -1
                elif bear_tr and c[i] < min(Lw[i-20:i]): want = -1   # вне окна: BTC только выше 200-дн. средней; полоса ±2% против дёрганья (41 → 32 сделки, результат тот же)
            if want != state:
                why = (('▼ риск разворачивается' if i < until else ('цена ниже 200-дн. средней' if want == 0 else 'цена ниже 200-дн. → шорт' if want == -1 else '')) if state > 0 else ('стоп' if want == 0 and entry and c[i] >= entry * (1.10 if short else 1.15) else ('пробой 20-дн. максимума' if (i < until or short) else 'окно 120 дн. кончилось')) if want != 1 else 'цена снова выше 200-дн. → BTC') + ' (сигнал ' + d[i] + ', исполнение на следующем закрытии)'
            pend = want
        if state != 0 and seg0 is not None and seg0 < n - 1:
            e = segp; pnl = bal * state * (c[-1] / e - 1) - (bal * 0.0003 * (n - 1 - seg0) if state < 0 else 0); bal += pnl
            tr.append({'d': d[seg0], 'dir': state, 'why': ('держим BTC' if state > 0 else 'шорт после ▼'), 'e': round(e), 'x': round(c[-1]), 'xd': d[-1], 'how': 'ещё в позиции (оценка на последнюю свечу)', 'pnl': round(pnl, 2), 'bal': round(bal, 2), 'stp': round(e * (0.75 if state > 0 else (1.10 if short else 1.15))), 'mg': 1})
        return bal, tr, state
    bal, trs, st = run_s(d[k0])
    D.setdefault('replay', {})['S'] = {'trades': trs, 'open': None, 'bal': round(bal, 2), 'from': d[k0], 'margin': 1, 'note': '×1: BTC выше 200-дн. средней (±2%), иначе кэш; исполнение назавтра'}
    b2, t2, st2 = run_s(d[k0], short=True)
    D['replay']['S2'] = {'trades': t2, 'open': None, 'bal': round(b2, 2), 'from': d[k0], 'margin': 1, 'note': 'как S + шорт ×1 в медвежьем тренде на пробое 20-дн. минимума'}
    S2 = D.get('paper_s2') or {}
    S2 = {'start': S2.get('start', '2026-12-07'), 'rule': 'как S, плюс шорт ×1: цена и 50-дн. ниже падающей 200-дн., вход на пробое 20-дн. минимума; выход выше 20-дн. максимума или стоп +10%',
          'bt': 'без заглядывания: 2015–19 $41,3K, просадка 73% (S $44,1K, 64%) · 2020–26 $10,9K, 50% (S $6,2K, 49%) · 2015–26 $389K (S $273K) · лучше S в 2 из 3 третей'}
    l2b, l2t, l2s = run_s(S2['start'], short=True) if d[-1] >= S2['start'] else (1000.0, [], st2)
    S2.update({'bal': round(l2b, 2), 'pos': {1: 'BTC', 0: 'кэш', -1: 'шорт'}[l2s], 'trades': l2t, 'checked': d[-1]}); D['paper_s2'] = S2
    S = D.get('paper_s') or {}
    S = {'start': S.get('start', '2026-12-07'), 'rule': 'BTC, пока цена выше 200-дн. средней (вход при +2% над ней, выход при −2% под ней), иначе кэш; решение по закрытию, исполнение на следующем закрытии. Сигналы стресса в счёт НЕ входят: на данных реального времени (ALFRED) они вредили',
         'bt': 'честный бэктест (исполнение назавтра, комиссии): 2016–19 $20,6K, просадка 64% (держать $13,4K, 83%) · 2020–26 $6,1K, 49% (держать $6,0K, 77%) · 2016–26 $130K, 64% (держать $80K, 83%)'}
    lb, lt, ls = run_s(S['start']) if d[-1] >= S['start'] else (1000.0, [], st)
    S.update({'bal': round(lb, 2), 'pos': {1: 'BTC', 0: 'кэш', -1: 'шорт'}[ls], 'trades': lt, 'checked': d[-1]}); D['paper_s'] = S
    return out
