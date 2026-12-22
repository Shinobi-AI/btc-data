"""22.12.2026 · ТЕСТ для плана слияния «Зеркала дисциплины» (v7) с картой. Только исследование, сайт не трогает.
Вопрос: улучшает ли правило Зеркала «на цели закрыть 50% и перенести стоп в безубыток +0,3%» наши сигналы ★?
Сделки — бэктест систем (replay: PF, C, E, O, T3): тот же вход, тот же стоп, тот же срок (14 дн., O — 7 дн.).
Варианты: V0 — наши правила как есть; V1/V2/V3 — 50% на +1R / +2R / +3,4R (3,4R = цель дня v7 2,56% баланса
при риске 1,5% на половине позиции), после этого стоп остатка → вход ±0,3%.
Свечи дневные: в один день сначала стоп, потом тейк (осторожно, в пользу худшего). Комиссия 0,11% номинала за круг
считается в R (R = риск до стопа). Фандинг не считаем (одинаков для всех вариантов)."""
import json, os, sys
D = json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', 'build', 'data.json')))
OH = {}
for r in D.get('hist', []): OH[r[0]] = (r[1], r[2], r[3])
for r in D.get('dayx', []) + D['day']: OH[r[0]] = (r[1], r[2], r[3])
DAYS = sorted(OH)
from datetime import date, timedelta
def plus(d, n): return (date.fromisoformat(d) + timedelta(days=n)).isoformat()
FEE = 0.0011
def sim(t, sys_, k):
    e, dr = t['e'], t['dir']; sd = abs(t['stp'] / e - 1) if sys_ != 'T3' else 0.05
    stp = e * (1 - dr * sd); end = plus(t['d'], 7 if sys_ == 'O' else 14)
    fee_r = FEE / sd                                   # комиссия в долях R
    half = False; got = 0.0; st = stp; tp = e * (1 + dr * k * sd) if k else None
    for d in DAYS:
        if d <= t['d'] or d > end: continue
        h, l, c = OH[d]
        worst = l if dr > 0 else h; best = h if dr > 0 else l
        if (dr > 0 and worst <= st) or (dr < 0 and worst >= st):          # стоп раньше тейка
            r = dr * (st / e - 1) / sd
            return got + (0.5 if half else 1.0) * r - fee_r
        if tp and not half and ((dr > 0 and best >= tp) or (dr < 0 and best <= tp)):
            got = 0.5 * k; half = True; st = e * (1 + dr * 0.003)
        last = c
    r = dr * (last / e - 1) / sd
    return got + (0.5 if half else 1.0) * r - fee_r
def dd(rs):
    eq = pk = m = 0.0
    for r in rs: eq += r; pk = max(pk, eq); m = max(m, pk - eq)
    return m
out = {}
for s in ('PF', 'C', 'E', 'O', 'T3'):
    T = [t for t in D['replay'][s]['trades'] if t.get('xd')]
    row = {}
    for nm, k in (('V0 как есть', 0), ('V1 50% на +1R', 1), ('V2 50% на +2R', 2), ('V3 50% на +3,4R (цель дня v7)', 3.41)):
        rs = [sim(t, t.get('src') or s, k) for t in T]
        row[nm] = {'n': len(rs), 'sumR': round(sum(rs), 1), 'avgR': round(sum(rs) / len(rs), 3), 'win': round(sum(r > 0 for r in rs) / len(rs), 2), 'ddR': round(dd(rs), 1)}
    out[s] = row
    print('\n', s, f"(сделок {len(T)}, {T[0]['d']} … {T[-1]['d']})")
    for nm, v in row.items(): print(f"  {nm:32s} сумма {v['sumR']:+6.1f}R  средн. {v['avgR']:+.3f}R  в плюс {v['win']:.0%}  просадка {v['ddR']:.1f}R")
os.makedirs(os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'research'), exist_ok=True)
json.dump(out, open(os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'research', 'mirror_test.json'), 'w'), ensure_ascii=False, indent=1)
