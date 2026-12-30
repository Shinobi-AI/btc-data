"""22.12.2026: ТЕНЬ СТОПА (Shinobi_Di: «конечно, добавь»). Наблюдение, на сигналы и правила не влияет (З1).
Каждую сделку, закрытую по стопу, досматриваем до конца её окна (C/E/T3 — 14 дней, O — 7 дней от входа)
и пишем, чем бы она кончилась без стопа: итог на закрытии последнего дня окна и худшую просадку по пути.
Живые: сделки робота (★PF). История: бэктест тех же систем (replay), чтобы сразу было с чем сравнить.
Вывод о стопах — не раньше 10–15 живых теней (правило З5)."""
import json, os
D = json.load(open(os.path.join(os.path.dirname(__file__), 'data.json')))
# те же дневные свечи, что у робота и в аудите стопов: (макс, мин, закрытие)
OH = {}
for r in D.get('hist', []): OH[r[0]] = (r[1], r[2], r[3])
for r in D.get('dayx', []) + D['day']: OH[r[0]] = (r[1], r[2], r[3])
DAYS = sorted(OH)
from datetime import date, timedelta
def term(t): return 7 if (t.get('src') or t.get('_sys')) == 'O' else 14
def plus(d, n): return (date.fromisoformat(d) + timedelta(days=n)).isoformat()

def shade(t):
    """тень одной сделки по стопу: None, если не стоп или нет свечей"""
    if t.get('how') != 'стоп' or not t.get('d') or not t.get('e'): return None
    end = plus(t['d'], term(t)); e = t['e']; dr = t['dir']
    path = [d for d in DAYS if t['d'] < d <= end]
    if not path: return None
    worst = min(dr * ((OH[d][1] if dr > 0 else OH[d][0]) / e - 1) for d in path)   # худшее по пути без стопа
    last = path[-1]; done = last >= end
    return {'id': t.get('id') or t['d'], 'sys': t.get('src') or t.get('_sys'), 'dir': dr, 'e': e, 'stp': t.get('stp'), 'xd': t.get('xd'),
            'r_stop': round(dr * (t['x'] / e - 1), 4), 'end': end, 'done': done, 'c': OH[last][2], 'cd': last,
            'r_shadow': round(dr * (OH[last][2] / e - 1), 4), 'worst': round(worst, 4)}

live = [s for s in (shade(t) for t in ((D.get('paper_pf_pre') or {}).get('trades') or []) + ((D.get('paper_pf') or {}).get('trades') or [])) if s]   # 30.12: и тестовая сделка до альфы
hist = {}
for k in ('PF', 'C', 'E', 'O', 'T3'):
    T = (D['replay'].get(k) or {}).get('trades', [])
    S = [s for s in (shade(dict(t, _sys=t.get('src') or k)) for t in T) if s and s['done']]
    if not S: continue
    n = len(S); pl = sum(s['r_shadow'] > 0 for s in S)
    hist[k] = {'n': n, 'plus': pl, 'stop': round(sum(s['r_stop'] for s in S) / n, 4), 'shadow': round(sum(s['r_shadow'] for s in S) / n, 4),
               'worst': round(min(s['worst'] for s in S), 4), 'from': min(t['d'] for t in T)}
D['shadow'] = {'live': live, 'hist': hist, 'built': DAYS[-1],
               'rule': 'наблюдение: сделку, выбитую стопом, досматриваем до конца окна (C/E/T3 — 14 дн., O — 7 дн.); вывод о стопах — не раньше 10–15 живых теней'}
json.dump(D, open(os.path.join(os.path.dirname(__file__), 'data.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
for s in live: print('тень', s['id'], 'стоп', f"{s['r_stop']:+.1%}", 'без стопа', f"{s['r_shadow']:+.1%}", '(итог)' if s['done'] else f"(идёт до {s['end']})", 'худшее', f"{s['worst']:+.1%}")
for k, h in hist.items(): print('история', k, h['n'], 'стопов: к сроку в плюс', h['plus'], '| средн. со стопом', f"{h['stop']:+.1%}", 'без', f"{h['shadow']:+.1%}", 'худшее', f"{h['worst']:+.1%}")
