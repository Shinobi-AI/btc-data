#!/usr/bin/env python3
# 21.12.2026 — ЖУРНАЛ 4Ч (Shinobi_Di: «толчки по нашим таймфреймам — для твоего анализа, в Телеграм не надо;
# вкладка анализа за неделю, а итог недели — в журнал»).
# После каждой ЗАКРЫТОЙ 4-часовой свечи сборка сама пишет строку: цена, дельта, где цена относительно
# авто-наклонных и блока, события (пробой по закрытию, прокол без закрытия, выход из блока, отпечаток дельты).
# У каждого события потом сами дописываются исходы через 6 / 18 / 42 свечи (сутки / 3 дня / неделя) —
# это живая статистика вперёд по времени, а не по истории. Наблюдение, НЕ сигнал: на ★ и риск не влияет (З1).
# Раз в неделю (первая свеча новой недели, пн 01:00 по Гааге) сырые строки сжимаются в одну итоговую,
# итог уходит в дневник Kairos, сырьё удаляется — файл и страница не распухают.
import json, csv, os, datetime as dt

ROOT = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(ROOT, '..', 'data', 'watch4h.json')
DJ = os.path.join(ROOT, 'data.json')
D = json.load(open(DJ))
try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo('Europe/Amsterdam')
except Exception:
    TZ = dt.timezone(dt.timedelta(hours=1))
UTC = dt.timezone.utc
NOW = dt.datetime.now(UTC)
BUF = 0.003                     # тот же порог пробоя, что у авто-наклонных 4Ч (trendlines.py)
HOR = (6, 18, 42)               # исходы: сутки, 3 дня, неделя
WD = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
import re
M = lambda v: f"${v:,.0f}".replace(',', ' ')   # $45 840

rows = []
for r in csv.DictReader(open(os.path.join(ROOT, '..', 'data', 'binance_btc_4h.csv'))):
    T = dt.datetime.strptime(r['time_utc'], '%Y-%m-%dT%H').replace(tzinfo=UTC)
    if T + dt.timedelta(hours=4) > NOW:
        continue                # только закрытые свечи
    v, tb = float(r['quote_vol_usd']), float(r['taker_buy_quote_usd'])
    rows.append(dict(t=r['time_utc'], T=T, o=float(r['open']), h=float(r['high']), l=float(r['low']),
                     c=float(r['close']), dl=(2 * tb - v) / 1e6))
idx = {r['t']: i for i, r in enumerate(rows)}

S = json.load(open(F)) if os.path.exists(F) else {}
S.setdefault('rule', 'журнал 4Ч v1 — наблюдение, не сигнал')
S.setdefault('from', None); S.setdefault('last', None)
S.setdefault('week', []); S.setdefault('ev', []); S.setdefault('weeks', [])

TL = (D.get('tl') or {}).get('4h') or {}
BOX = [b for b in ((D.get('rng') or {}).get('4h') or {}).get('boxes', []) if b.get('brk') is None]
BOX = BOX[-1] if BOX else None
PR = {p['t']: p for p in (D.get('prints') or {}).get('items', [])}
CN = (D.get('conf') or {}).get('now') or {}


def line(x):
    if not x:
        return None
    (ta, pa), (tb, pb) = x['a'], x['b']
    k = (pb - pa) / ((tb - ta) or 1)
    return lambda T: pa + k * (T.timestamp() * 1000 - ta)


def brk_t(x):
    return x['brk'][2] if x and x.get('brk') else None


def lab(T):
    z = (T + dt.timedelta(hours=4)).astimezone(TZ)          # время закрытия свечи по Гааге
    return f"{WD[z.weekday()]} {z:%d.%m %H:%M}"


def wk(T):
    y, w, _ = T.isocalendar()
    return f"{y}-W{w:02d}"


def box_pos(c):
    if not BOX:
        return None
    return 'над блоком' if c > BOX['hi'] else 'под блоком' if c < BOX['lo'] else 'в блоке'


def week_close(W):
    """сжать сырые строки недели в одну итоговую + запись в дневник Kairos"""
    a, b = W[0], W[-1]
    o = rows[idx[a['t']]]['o'] if a['t'] in idx else a['c']
    hi = max(rows[idx[x['t']]]['h'] for x in W if x['t'] in idx)
    lo = min(rows[idx[x['t']]]['l'] for x in W if x['t'] in idx)
    cnt = {}
    for e in S['ev']:
        if e.get('wk') == a['wk']:
            k = re.split(r' \$| \(|,', e['txt'])[0]
            cnt[k] = cnt.get(k, 0) + 1
    res = [e for e in S['ev'] if e.get('wk') == a['wk'] and e.get('r6') is not None]
    ok = sum(1 for e in res if e['r6'] * e['dir'] > 0)
    sm = {'wk': a['wk'], 'from': a['lab'], 'to': b['lab'], 'bars': len(W), 'o': round(o, 1), 'c': b['c'],
          'chg': round(b['c'] / o - 1, 4), 'hi': round(hi, 1), 'lo': round(lo, 1),
          'dsum': round(sum(x['dl'] for x in W), 1), 'ev': cnt, 'res6': [ok, len(res)]}
    S['weeks'].insert(0, sm)
    del S['weeks'][26:]
    evs = ', '.join(f"{k} ×{v}" for k, v in cnt.items()) or 'событий не было'
    z = NOW.astimezone(TZ)
    D.setdefault('kairos_log', []).append({
        't': f"{z:%Y-%m-%d %H:%M}",
        'what': f"Итог недели 4Ч (авто): {sm['chg']*100:+.1f}% · {M(lo)}–{M(hi)}",
        'why': (f"Неделя {a['lab']} – {b['lab']}: закрытых свечей 4Ч — {len(W)}, цена {M(o)} → {M(b['c'])}, "
                f"дельта за неделю {sm['dsum']:+.0f}M. События: {evs}. "
                + (f"Через сутки событие сработало в сторону ожидания {ok} из {len(res)}. " if res else '')
                + "Сырые строки недели сжаты в эту запись; подробности — вкладка «Журнал 4Ч». Наблюдение, не сигнал.")})


new = [r for r in rows if (S['last'] is None and wk(r['T']) == wk(rows[-1]['T'])) or (S['last'] is not None and r['t'] > S['last'])]
if S['last'] is None and new:
    S['from'] = new[0]['t']
new = new[-12:]                 # после долгого простоя не дописываем задним числом больше двух суток
fs, fr = line(TL.get('sup')), line(TL.get('res'))
sb, rb = brk_t(TL.get('sup')), brk_t(TL.get('res'))
prev_box = S['week'][-1]['box'] if S['week'] else None

for r in new:
    T, c, i = r['T'], r['c'], idx[r['t']]
    if S['week'] and S['week'][-1]['wk'] != wk(T):
        week_close(S['week'])
        S['week'] = []
    ev = []

    def add(text, kind, d):
        ev.append([text, d])
        S['ev'].append({'t': r['t'], 'wk': wk(T), 'lab': lab(T), 'k': kind, 'txt': text, 'dir': d, 'p': c})

    sup = res = None
    if fs and (sb is None or sb >= r['t']):
        f = fs(T); sup = round(c / f - 1, 4)
        if c < f * (1 - BUF):
            add("▼ пробой поддержки " + M(f), 'пробой', -1)
        elif r['l'] < f:
            add("прокол поддержки " + M(f) + (", закрылась выше" if c >= f else ", закрылась на линии (в пределах 0,3%)"), 'прокол', 1)
    if fr and (rb is None or rb >= r['t']):
        f = fr(T); res = round(c / f - 1, 4)
        if c > f * (1 + BUF):
            add("▲ пробой сопротивления " + M(f), 'пробой', 1)
        elif r['h'] > f:
            add("прокол сопротивления " + M(f) + (", закрылась ниже" if c <= f else ", закрылась на линии (в пределах 0,3%)"), 'прокол', -1)
    bp = box_pos(c)
    if prev_box and bp and bp != prev_box:
        if bp == 'в блоке':
            add('возврат в блок', 'блок', 1 if prev_box == 'под блоком' else -1)
        else:
            add('закрытие ' + bp, 'блок', 1 if bp == 'над блоком' else -1)
    prev_box = bp or prev_box
    p = PR.get(r['t'])
    if p:
        add(f"отпечаток: скрытый {p['side']} (ср. {M(p['avg'])})", 'отпечаток', 1 if p['side'] == 'покупатель' else -1)
    S['week'].append({'t': r['t'], 'wk': wk(T), 'lab': lab(T), 'c': round(c, 1),
                      'chg': round(c / r['o'] - 1, 4), 'dl': round(r['dl'], 1), 'sup': sup, 'res': res,
                      'box': bp, 'wind': CN.get('wind'), 'star': bool(CN.get('stars')), 'ev': ev})
    S['last'] = r['t']

# исходы событий: дописываются сами, когда проходят 6 / 18 / 42 свечи
for e in S['ev']:
    i0 = idx.get(e['t'])
    if i0 is None:
        continue
    for n in HOR:
        if e.get(f'r{n}') is None and i0 + n < len(rows):
            e[f'r{n}'] = round(rows[i0 + n]['c'] / e['p'] - 1, 4)
S['ev'] = [e for e in S['ev'] if e.get('r42') is None] + [e for e in S['ev'] if e.get('r42') is not None][-120:]
S['ev'].sort(key=lambda e: e['t'])

st = {}
for e in S['ev']:
    g = st.setdefault(e['k'], {'n': 0, 'n6': 0, 'ok6': 0, 'n18': 0, 'ok18': 0})
    g['n'] += 1
    for n in (6, 18):
        if e.get(f'r{n}') is not None:
            g[f'n{n}'] += 1
            g[f'ok{n}'] += e[f'r{n}'] * e['dir'] > 0

json.dump(S, open(F, 'w'), ensure_ascii=False, indent=0)
D['w4'] = {'rule': S['rule'], 'from': S['from'], 'last': S['last'], 'week': S['week'],
           'ev': S['ev'][-40:], 'stats': st, 'weeks': S['weeks'][:12]}
json.dump(D, open(DJ, 'w'), ensure_ascii=False, separators=(',', ':'))
print(f"журнал 4Ч: последняя свеча {S['last']}, строк за неделю {len(S['week'])}, событий {len(S['ev'])}, недель в итогах {len(S['weeks'])}")
