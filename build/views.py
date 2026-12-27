# 27.12.2026 ВЗГЛЯД KAIROS (Shinobi_Di: «данные есть, а пользоваться ими в совокупности мы ещё не научились; при каждом анализе —
# 3 раза в день, за день и за неделю — сводить всё, чтобы понимать, насколько ошиблись и куда идём»; «подойди как аналитик»).
# Читает data/views.json (пишет Kairos перед каждым выпуском), через 24 часа сверяет каждый взгляд с ценой по закрытиям 4Ч спота
# Binance и кладёт итог в data.json → views. Наблюдение: на сигналы и счета не влияет.
# ПРАВИЛА ЗАЧЁТА (записаны до первых взглядов):
#  • цена взгляда — закрытие последней ЗАКРЫТОЙ свечи 4Ч на момент взгляда; итог — закрытие свечи 4Ч, закрытой не позже чем через 24 ч;
#  • исход: ▲ если ≥ +1%, ▼ если ≤ −1%, иначе ↔;
#  • вероятности p = {up, flat, down} в % (сумма 100) → многоклассовый Брайер: Σ(p_k − o_k)², 0 — идеально, 2 — хуже некуда;
#  • база («внешний взгляд», как у Тетлока): частоты ▲/↔/▼ за 24 ч по всем свечам 4Ч за последние 2 года; навык BSS = 1 − Брайер/Брайер базы
#    (> 0 — лучше, чем просто знать частоты; ≤ 0 — взгляд ничего не добавляет);
#  • голоса факторов f (−1/0/+1) — по каждому отдельно доля совпадений знака с исходом (без нулей и без исхода ↔): так видно,
#    какие данные что-то говорят. Свод = простое среднее голосов (равные веса: «загадка сложения прогнозов» — веса, подобранные
#    по малой выборке, обычно проигрывают простому среднему). Веса менять — не раньше 30 засчитанных взглядов и только по закону п.9.
import json, csv, datetime as dt
D = json.load(open('data.json'))
V = json.load(open('../data/views.json'))
R = [r for r in csv.reader(open('../data/binance_btc_4h.csv')) if r and r[0][:2] == '20']
C = {dt.datetime.strptime(r[0], '%Y-%m-%dT%H'): float(r[4]) for r in R}
K = sorted(C)
def close_at(t):
    best = None
    for o in K:
        if o + dt.timedelta(hours=4) <= t: best = o
        else: break
    return (best, C[best]) if best else (None, None)
def cls(ch): return 'up' if ch >= 1 else 'down' if ch <= -1 else 'flat'
# база: частоты исходов за 24 ч (6 свечей 4Ч) за последние 2 года
cut = K[-1] - dt.timedelta(days=730) if K else None
idx = [i for i, o in enumerate(K) if o >= cut and i + 6 < len(K)] if K else []
cnt = {'up': 0, 'flat': 0, 'down': 0}
for i in idx: cnt[cls((C[K[i + 6]] / C[K[i]] - 1) * 100)] += 1
tot = sum(cnt.values()) or 1; BASE = {k: v / tot for k, v in cnt.items()}
def brier(p, o): return sum((p.get(k, 0) - (1 if k == o else 0)) ** 2 for k in ('up', 'flat', 'down'))
out = []; n = hit = 0; bs = bb = 0.0; fac = {}
for it in V.get('items', []):
    t = dt.datetime.strptime(it['t'], '%Y-%m-%d %H:%M'); o0, p0 = close_at(t)
    pr = it.get('p') or {}; P = {k: (pr.get(k, 0) or 0) / 100 for k in ('up', 'flat', 'down')}
    call = it.get('call')
    if call is None and pr: call = {'up': 1, 'flat': 0, 'down': -1}[max(P, key=P.get)]
    r = {'id': it['id'], 'slot': it.get('slot'), 't': it['t'], 'call': call, 'p': pr, 'f': it.get('f'), 'p0': p0}
    o1, p1 = close_at(t + dt.timedelta(hours=24))
    if p0 and p1 and o1 and o1 + dt.timedelta(hours=4) > t + dt.timedelta(hours=20):
        ch = (p1 / p0 - 1) * 100; oc = cls(ch); ok = {1: 'up', 0: 'flat', -1: 'down'}.get(call) == oc
        r.update({'p1': p1, 'ch': round(ch, 2), 'out': oc, 'hit': ok}); n += 1; hit += ok
        if sum(P.values()) > 0.5: b = brier(P, oc); r['brier'] = round(b, 3); bs += b; bb += brier(BASE, oc)
        if oc != 'flat':
            for k, v in (it.get('f') or {}).items():
                if v:
                    a = fac.setdefault(k, [0, 0]); a[0] += 1; a[1] += (v > 0) == (oc == 'up')
    out.append(r)
nb = sum(1 for x in out if 'brier' in x)
# 27.12 (Shinobi_Di: «потом недельные сводки, потом месячные — сжимать всю информацию и смотреть, где мы ошиблись»):
# итоги по ISO-неделям и месяцам + три самых больших промаха периода (наибольший Брайер) — материал для «Недели» и «Месяца Kairos»
def agg(key):
    G = {}
    for x, it in zip(out, V.get('items', [])):
        if 'out' not in x: continue
        t = dt.datetime.strptime(x['t'], '%Y-%m-%d %H:%M'); k = key(t); g = G.setdefault(k, {'n': 0, 'hit': 0, 'bs': 0.0, 'bb': 0.0, 'nb': 0, 'miss': []})
        g['n'] += 1; g['hit'] += x['hit']
        if 'brier' in x:
            g['bs'] += x['brier']; g['bb'] += brier(BASE, x['out']); g['nb'] += 1
            g['miss'].append((x['brier'], x['id'], x['out'], x['ch'], x.get('p')))
    R = {}
    for k, g in sorted(G.items(), reverse=True)[:12]:
        R[k] = {'n': g['n'], 'hit': g['hit'], 'brier': round(g['bs'] / g['nb'], 3) if g['nb'] else None,
                'bss': round(1 - g['bs'] / g['bb'], 3) if g['nb'] and g['bb'] else None,
                'miss': [{'id': m[1], 'out': m[2], 'ch': m[3], 'p': m[4], 'brier': m[0]} for m in sorted(g['miss'], reverse=True)[:3]]}
    return R
D['views'] = {'rule': 'взгляд Kairos v1 — наблюдение, не сигнал; исход за 24 ч: ▲ ≥ +1%, ▼ ≤ −1%, иначе ↔; Брайер против базы частот за 2 года',
              'n': n, 'hit': hit, 'base': {k: round(v * 100) for k, v in BASE.items()},
              'brier': round(bs / nb, 3) if nb else None, 'brier_base': round(bb / nb, 3) if nb else None,
              'bss': round(1 - bs / bb, 3) if nb and bb else None,
              'factors': {k: {'n': a[0], 'ok': a[1]} for k, a in fac.items()},
              'weeks': agg(lambda t: t.strftime('%G-W%V')), 'months': agg(lambda t: t.strftime('%Y-%m')),
              'items': out[:40], 'last': V['items'][0] if V.get('items') else None, 'weekly': V.get('weekly'), 'monthly': V.get('monthly')}
json.dump(D, open('data.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(f"взгляды: всего {len(out)}, засчитано {n}, угадано {hit}; база ▲{D['views']['base']['up']}% ↔{D['views']['base']['flat']}% ▼{D['views']['base']['down']}%"
      + (f"; Брайер {D['views']['brier']} против базы {D['views']['brier_base']}, навык {D['views']['bss']}" if nb else ''))
