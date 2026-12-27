"""27.12.2026 (259) — картинки главы 3 «Язык рынка» в стиле «пергаментная карточка» (как charts.py).
Схемы честно подписаны «схема» (цикл рынка, накопление и распределение по Вайкоффу — учебные рисунки, нарисованы кодом заново);
пример на биткоине 2022–2023 — из настоящих дневных свечей data/btc_daily.csv (недельные свечи собраны из дневных).
Запуск: python3 book/img/ch3m.py"""
import os, csv, datetime as dt
from charts import svg, save, T, M, tags, candles, INK, MUT, GRID, GR, RD, GD, BL, PAPER, ROOT

def path(pts, X, Y, col=INK, w=2.2):
    d = ' '.join(f"{'M' if i == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for i, (x, y) in enumerate(pts))
    return f"<path d='{d}' fill='none' stroke='{col}' stroke-width='{w}' stroke-linejoin='round' stroke-linecap='round'/>"

def lab(x, y, s, col=INK, size=11, anchor='middle', weight='700', bg=True):
    w = len(s) * size * 0.56 + 8
    x0 = x - w / 2 if anchor == 'middle' else (x if anchor == 'start' else x - w)
    r = f"<rect x='{x0:.1f}' y='{y-size+1:.1f}' width='{w:.1f}' height='{size+5:.1f}' rx='3' fill='{PAPER}' fill-opacity='.92'/>" if bg else ''
    return r + T(x0 + w / 2, y + 1.5, s, size, col, 'middle', weight)

def mark(x, y, col):
    return f"<circle cx='{x:.1f}' cy='{y:.1f}' r='3.6' fill='{PAPER}' stroke='{col}' stroke-width='2'/>"

SCH = lambda W: T(W - 10, 18, 'схема', 10.5, MUT, 'end')


# ---------- 1. Четыре фазы цикла ----------
def cycle4():
    W, H = 360, 250; X = lambda x: 14 + x * (W - 28); Y = lambda y: 205 - y * 160
    P = [(0, .62), (.06, .40), (.10, .46), (.14, .14), (.18, .24), (.22, .12), (.26, .22), (.30, .10), (.34, .20),
         (.40, .34), (.43, .29), (.48, .50), (.51, .44), (.57, .70), (.60, .82), (.64, .90), (.67, .80), (.70, .93),
         (.74, .82), (.78, .95), (.82, .84), (.87, .62), (.90, .68), (.95, .40), (1, .30)]
    b = [SCH(W)]
    for x0, x1, y0, y1, col in ((.12, .36, .06, .27, GR), (.62, .84, .77, .99, RD)):
        b.append(f"<rect x='{X(x0):.1f}' y='{Y(y1):.1f}' width='{X(x1)-X(x0):.1f}' height='{Y(y0)-Y(y1):.1f}' rx='4' fill='{col}' fill-opacity='.08' stroke='{col}' stroke-opacity='.6' stroke-dasharray='4 3'/>")
    b.append(path(P, X, Y))
    for x, y, t, s, col in ((.24, -.10, 'Накопление', 'крупные покупают у паникующих', GR), (.40, .64, 'Рост', 'толпа догоняет', GR),
                            (.73, 1.12, 'Распределение', 'крупные продают жадным', RD), (.90, .16, 'Снижение', 'толпа продаёт', RD)):
        b.append(lab(X(x), Y(y), t, col, 12.5)); b.append(T(X(x), Y(y) + 14, s, 10, MUT, 'middle'))
    save('ch3m_cycle.svg', svg(W, H, 'Схема: четыре фазы цикла рынка — накопление, рост, распределение, снижение', b))


# ---------- 2–3. Схемы накопления и распределения ----------
def schema(fn, label, pts, box, events, phases, col):
    W, H = 360, 262; X = lambda x: 14 + x * (W - 28); Y = lambda y: 200 - y * 165
    b = [SCH(W)]
    y0, y1 = box
    b.append(f"<rect x='{X(.12):.1f}' y='{Y(y1):.1f}' width='{X(.80)-X(.12):.1f}' height='{Y(y0)-Y(y1):.1f}' fill='{col}' fill-opacity='.07' stroke='{col}' stroke-opacity='.5' stroke-dasharray='4 3'/>")
    b.append(path(pts, X, Y))
    for x, y, t, dy in events:
        b.append(mark(X(x), Y(y), col)); b.append(lab(X(x), Y(y) + dy, t, INK, 10.5))
    for x0, x1, t in phases:
        b.append(f"<line x1='{X(x0)+2:.1f}' x2='{X(x1)-2:.1f}' y1='{H-30}' y2='{H-30}' stroke='{GRID}' stroke-width='3'/>")
        b.append(T((X(x0) + X(x1)) / 2, H - 14, t, 11.5, MUT, 'middle', '700'))
    b.append(T(14, H - 4, 'фазы', 9.5, MUT))
    save(fn, svg(W, H, label, b))

def accum():
    P = [(0, .95), (.06, .70), (.08, .74), (.12, .30), (.16, .12), (.24, .66), (.31, .18), (.36, .50), (.42, .26), (.48, .58),
         (.54, .24), (.58, .03), (.62, .34), (.66, .20), (.74, .74), (.79, .55), (.84, .62), (.88, .58), (.94, .85), (1, .97)]
    ev = [(.08, .74, 'PS', -12), (.16, .12, 'SC', 16), (.24, .66, 'AR', -12), (.31, .18, 'ST', 16), (.58, .03, 'Пружина', 16),
          (.66, .20, 'Тест', 16), (.74, .74, 'SOS', -12), (.79, .55, 'LPS', 16)]
    ph = [(.04, .30, 'A'), (.30, .55, 'B'), (.55, .68, 'C'), (.68, .86, 'D'), (.86, 1, 'E')]
    schema('ch3m_accum.svg', 'Схема накопления по Вайкоффу: события и фазы A–E', P, (.12, .66), ev, ph, GR)

def distr():
    P = [(0, .05), (.06, .30), (.08, .26), (.12, .70), (.16, .88), (.24, .34), (.31, .82), (.36, .50), (.42, .74), (.48, .42),
         (.54, .76), (.58, .97), (.62, .66), (.66, .80), (.74, .26), (.79, .45), (.84, .38), (.88, .42), (.94, .15), (1, .03)]
    ev = [(.08, .26, 'PSY', 16), (.16, .88, 'BC', -12), (.24, .34, 'AR', 16), (.31, .82, 'ST', -12), (.58, .97, 'UTAD', -12),
          (.74, .26, 'SOW', 16), (.79, .45, 'LPSY', -12)]
    ph = [(.04, .30, 'A'), (.30, .55, 'B'), (.55, .68, 'C'), (.68, .86, 'D'), (.86, 1, 'E')]
    schema('ch3m_distr.svg', 'Схема распределения по Вайкоффу: события и фазы A–E', P, (.34, .88), ev, ph, RD)


# ---------- 4. Биткоин 2022–2023: накопление на настоящих свечах ----------
def btc22():
    rows = [r for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'btc_daily.csv'))) if '2022-05-30' <= r['date'] <= '2023-04-30']
    R, cur = [], None
    for r in rows:
        d = dt.date.fromisoformat(r['date']); wk = d - dt.timedelta(days=d.weekday())
        o, h, l, c = (float(r[k]) for k in ('open', 'high', 'low', 'close'))
        if cur is None or cur['w'] != wk:
            cur = dict(w=wk, o=o, h=h, l=l, c=c, d=[]); R.append(cur)
        cur['h'] = max(cur['h'], h); cur['l'] = min(cur['l'], l); cur['c'] = c; cur['d'].append(r['date'])
    W, H, L, Rm, Tp, B = 360, 262, 8, 76, 22, 24; n = len(R)
    hi, lo = 33500, 14500
    cw = (W - L - Rm) / n; X = lambda i: L + cw * (i + 0.5); Y = lambda p: Tp + (hi - p) / (hi - lo) * (H - Tp - B)
    wi = lambda day: next(i for i, r in enumerate(R) if day in r['d'])
    SC, AR = 17592.78, 25212.0
    b = [f"<rect x='{X(wi('2022-06-18'))-cw/2:.1f}' y='{Y(AR):.1f}' width='{X(wi('2023-03-17'))-X(wi('2022-06-18')):.1f}' height='{Y(SC)-Y(AR):.1f}' fill='{GR}' fill-opacity='.07' stroke='{GR}' stroke-opacity='.55' stroke-dasharray='4 3'/>"]
    b += candles(R, X, Y, cw)
    for day, p, t, dy in (('2022-06-18', SC, 'SC 18.06', 15), ('2022-08-15', AR, 'AR 15.08', -10), ('2022-09-21', 18157.0, 'ST 21.09', 15),
                          ('2022-11-21', 15479.0, 'Пружина 21.11', 15), ('2023-01-01', 16496.0, 'Тест', 15),
                          ('2023-03-10', 19569.0, 'откат 10.03', 15), ('2023-03-17', 27466.0, 'SOS 17.03', -12)):
        x = X(wi(day)); b.append(mark(x, Y(p), GR)); b.append(lab(max(x, 36), Y(p) + dy, t, INK, 10))
    RU = ['янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек']; seen = set()
    for i, r in enumerate(R):
        m = r['d'][0][:7]
        if m not in seen and int(m[5:]) % 2 == 1:
            seen.add(m); b.append(T(X(i), H - 7, RU[int(m[5:]) - 1] + (" '" + m[2:4] if m[5:] == '01' else ''), 10, MUT, 'middle'))
    b.append(T(L + 4, 15, 'BTC, недельные свечи, июнь 2022 — апрель 2023', 10.5, MUT))
    b += tags(W, Rm, [(Y(AR), GR, 'AR', M(AR)), (Y(SC), GR, 'SC', M(SC)), (Y(15479.0), RD, 'пружина', M(15479.0))])
    save('ch3m_btc22.svg', svg(W, H, 'Биткоин 2022–2023: накопление на настоящих недельных свечах', b))


if __name__ == '__main__':
    cycle4(); accum(); distr(); btc22(); print('картинки главы 3 готовы')
