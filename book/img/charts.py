"""21.12.2026 — картинки к главам книги в едином стиле «пергаментная карточка»
(Shinobi_Di про график поединка №1: «очень красиво, нужно придерживаться»; «сделай подобные скрины для всего, что там описываешь»).
Графики — из настоящих данных репозитория (свечи Binance/Bitstamp, data.json); схемы честно подписаны «схема».
Запуск: python3 charts.py (из любой папки). Пишет book/img/ch*.svg.
ВАЖНО: это снимки на 21.12.2026 (ch7 — пробой 21.12, ch6 — цена декабря). В автосборку НЕ включать: книга описывает конкретные события, картинка не должна меняться сама."""
import os, json, csv, math, datetime as dt
H0 = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(H0, '..', '..')
J = json.load(open(os.path.join(ROOT, 'build', 'data.json')))
INK, MUT, GRID = '#3b2414', '#7a6248', '#cdb894'
GR, RD, GD, BL, PAPER = '#2f6b3a', '#8b1e1e', '#9a5f0e', '#2c4f7c', '#f3e6cc'
FONT = "font-family='Georgia,Times New Roman,serif'"


def svg(W, H, label, body):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' role='img' aria-label='{label}' {FONT}>"
            f"<rect width='{W}' height='{H}' rx='10' fill='{PAPER}' fill-opacity='.55' stroke='#a8835a' stroke-opacity='.6'/>"
            + ''.join(body) + '</svg>')


def save(name, s):
    open(os.path.join(H0, name), 'w', encoding='utf-8').write(s)


def M(v):
    return f"{v:,.0f}".replace(',', ' ')


def T(x, y, s, size=13, fill=INK, anchor='start', weight='400', extra=''):
    return f"<text x='{x:.1f}' y='{y:.1f}' font-size='{size}' fill='{fill}' text-anchor='{anchor}' font-weight='{weight}' {extra}>{s}</text>"


def tag(W, Rm, y, col, top, bot):
    """ярлык цены справа, как на бирже"""
    return (f"<rect x='{W-Rm+3}' y='{y-13:.1f}' width='{Rm-7}' height='27' rx='4' fill='{col}'/>"
            + T(W - Rm / 2, y - 2, top, 10.5, PAPER, 'middle') + T(W - Rm / 2, y + 10, bot, 11.5, PAPER, 'middle', '700'))


def tags(W, Rm, items):
    out, last = [], -99
    for y, col, top, bot in sorted(items):
        y = max(y, last + 30); last = y; out.append(tag(W, Rm, y, col, top, bot))
    return out


def box(x, y, w, h, col, title, lines, num=None):
    s = [f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='12' fill='#fff6e0' fill-opacity='.45' stroke='{col}' stroke-width='2'/>"]
    tx = x + w / 2
    if num:
        s.append(f"<circle cx='{x+20}' cy='{y+22}' r='12' fill='{col}'/>" + T(x + 20, y + 27, num, 13, PAPER, 'middle', '700'))
    s.append(T(tx + (8 if num else 0), y + 28, title, 16, col, 'middle', '700'))
    for i, l in enumerate(lines):
        s.append(T(tx, y + 52 + i * 18, l, 13, INK, 'middle'))
    return ''.join(s)


def arrow(x1, y1, x2, y2, col=MUT, dash=''):
    return f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{col}' stroke-width='2' {dash} marker-end='url(#bkA)'/>"


ARROW_DEF = f"<defs><marker id='bkA' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='6' markerHeight='6' orient='auto'><path d='M0,0 L10,5 L0,10 z' fill='{MUT}'/></marker></defs>"

# ---------- данные свечей ----------
def h4rows():
    R = []
    for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'binance_btc_4h.csv'))):
        v, tb = float(r['quote_vol_usd']), float(r['taker_buy_quote_usd'])
        R.append(dict(t=r['time_utc'], o=float(r['open']), h=float(r['high']), l=float(r['low']), c=float(r['close']), dl=(2 * tb - v) / 1e6))
    return R


def ms2t(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime('%Y-%m-%dT%H')


def hague(t):
    z = dt.datetime.strptime(t, '%Y-%m-%dT%H') + dt.timedelta(hours=1)
    return z.strftime('%d.%m %H:%M')


def candles(R, X, Y, cw):
    s = []
    for i, r in enumerate(R):
        c = GR if r['c'] >= r['o'] else RD; x = X(i)
        s.append(f"<line x1='{x:.1f}' x2='{x:.1f}' y1='{Y(r['h']):.1f}' y2='{Y(r['l']):.1f}' stroke='{c}' stroke-width='1.2'/>")
        y1, y2 = sorted((Y(r['o']), Y(r['c'])))
        s.append(f"<rect x='{x-cw*0.33:.1f}' y='{y1:.1f}' width='{cw*0.66:.1f}' height='{max(1.3,y2-y1):.1f}' fill='{c}'/>")
    return s


# ---------- 1. Точка отсчёта: две цифры ----------
def ch1():
    W, H = 360, 200; b = []
    b.append(T(W / 2, 30, 'Мастер-профиль Bybit · первые 104 дня', 14, MUT, 'middle'))
    for i, (lab, v, col) in enumerate((('доходность за 90 дней', 73.8, GR), ('просадка по пути', -40.44, RD))):
        y = 62 + i * 62; w = abs(v) / 80 * 230
        b.append(T(20, y, lab, 13, INK))
        b.append(f"<rect x='20' y='{y+8}' width='{w:.1f}' height='24' rx='5' fill='{col}' fill-opacity='.85'/>")
        b.append(T(28 + w, y + 26, ('+' if v > 0 else '−') + f"{abs(v):.2f}".rstrip('0').rstrip('.').replace('.', ',') + '%', 16, col, 'start', '700'))
    b.append(T(W / 2, H - 14, 'красивая цифра и честная цифра — всегда рядом', 12.5, MUT, 'middle', extra="font-style='italic'"))
    save('ch1_pair.svg', svg(W, H, 'Доходность и просадка', b))


# ---------- 3. Кодекс дисциплины: четыре правила ----------
def ch3():
    W, H = 400, 300; b = []
    cards = [('I', 'Календарь', ['ФРС, CPI, NFP, PCE,', 'Банк Японии — без входов'], BL),
             ('II', 'Не больше 3', ['одна сделка —', 'один суб-счёт'], GR),
             ('III', 'Маржа по плану', ['уровни — заранее,', 'не в шторм'], GD),
             ('IV', 'Тезис 30 секунд', ['не объяснил —', 'не входишь'], RD)]
    for k, (n, t, ls, col) in enumerate(cards):
        x = 16 + (k % 2) * 190; y = 16 + (k // 2) * 130
        b.append(box(x, y, 178, 112, col, t, ls, n))
    b.append(T(W / 2, H - 14, 'каждое правило выросло из конкретной ошибки', 12.5, MUT, 'middle', extra="font-style='italic'"))
    save('ch3_rules.svg', svg(W, H, 'Четыре правила дисциплины', b))


# ---------- 4. Партнёрство: трение ----------
def ch4():
    W, H = 400, 290; b = [ARROW_DEF]
    b.append(box(100, 16, 200, 70, INK, 'Трение', ['есть ли живой контакт?']))
    b.append(arrow(150, 86, 85, 128)); b.append(arrow(250, 86, 315, 128)); b.append(arrow(200, 86, 200, 210, MUT, "stroke-dasharray='5 4'"))
    b.append(box(16, 132, 160, 76, GR, 'позитивное', ['спарринг —', 'гоним дальше']))
    b.append(box(224, 132, 160, 76, RD, 'негативное', ['тормозим']))
    b.append(box(120, 214, 160, 50, MUT, 'нет трения', []))
    b.append(T(200, 280, 'судим по накопленной статистике, как по журналу сделок', 11.5, MUT, 'middle', extra="font-style='italic'"))
    save('ch4_friction.svg', svg(W, H, 'Трение: язык партнёрства', b))


# ---------- 5. Пауза: что выковалось в мастерской ----------
def ch5():
    W, H = 400, 300; b = [ARROW_DEF]
    cards = [('1', 'Закон в файле', ['что трогать, что нет,', 'в каком порядке'], BL),
             ('2', 'Стенды', ['замер до и после,', 'а не рассуждение'], GR),
             ('3', 'Без спешки', ['только доказанное', 'замером'], GD),
             ('4', 'Работа в паре', ['сборка сразу —', 'проверка параллельно'], RD)]
    pos = [(16, 16), (206, 16), (206, 150), (16, 150)]
    for (n, t, ls, col), (x, y) in zip(cards, pos):
        b.append(box(x, y, 178, 112, col, t, ls, n))
    b.append(arrow(194, 72, 204, 72)); b.append(arrow(295, 128, 295, 148)); b.append(arrow(206, 206, 196, 206))
    b.append(T(W / 2, H - 12, 'мастерская «Кузница миров» → закон карты цикла', 12.5, MUT, 'middle', extra="font-style='italic'"))
    save('ch5_forge.svg', svg(W, H, 'Что выковалось в мастерской', b))


# ---------- 6. Карта цикла: две линии ----------
def ch6():
    g = dt.date(2009, 1, 3)
    dof = lambda y, mo, d=15: (dt.date(y, mo, 1) - g).days + d
    rows = {m: c for m, c in J['pre']}
    for m, h, l, v in J['mon']:
        rows.setdefault(m, l)
    mc, mh, ml = {m: c for m, c in J['pre']}, {}, {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'btc_daily.csv'))):
        m = r['date'][:7]; mc[m] = float(r['close']); mh[m] = max(mh.get(m, 0), float(r['high'])); ml[m] = min(ml.get(m, 1e12), float(r['low']))
        if m > '2025-11': rows[m] = min(rows.get(m, 1e12), float(r['low']))
    last = max(mc); ms = [m for m in sorted(rows) if m < last]
    X = [math.log10(dof(int(m[:4]), int(m[5:]))) for m in ms]; Y = [math.log10(rows[m]) for m in ms]
    def quant(a, p):
        s = sorted(a); i = (len(s) - 1) * p; lo = int(i); return s[lo] + (s[min(lo + 1, len(s) - 1)] - s[lo]) * (i - lo)
    best = None; b_ = 1.5
    while b_ <= 8.0001:
        r = [y - b_ * x for x, y in zip(X, Y)]; a = quant(r, 0.02)
        loss = sum(0.02 * (e - a) if e - a >= 0 else -0.98 * (e - a) for e in r)
        if best is None or loss < best[0]: best = (loss, a, b_)
        b_ += 0.01
    _, fa, fb = best
    pk = [('2017-12', 19666.0), ('2021-11', 69000.0), ('2025-10', 126272.0)]
    px = [math.log10(dof(int(m[:4]), int(m[5:]))) for m, _ in pk]; py = [math.log10(p) for _, p in pk]
    mx, my = sum(px) / 3, sum(py) / 3; tb = sum((a - mx) * (b - my) for a, b in zip(px, py)) / sum((a - mx) ** 2 for a in px); ta = my - tb * mx
    W, H, L, Rm, Tp, B = 360, 250, 34, 76, 14, 24
    m0 = '2013-01'; mons = sorted(m for m in mc if m >= m0)
    def mi(m): return (int(m[:4]) - 2013) * 12 + int(m[5:]) - 1
    n = mi(mons[-1]) + 1
    lo, hi = math.log10(60), math.log10(300000)
    Xp = lambda i: L + (W - L - Rm) * (i + 0.5) / n; Yp = lambda p: Tp + (hi - math.log10(p)) / (hi - lo) * (H - Tp - B)
    b = []
    for p in (100, 1000, 10000, 100000):
        y = Yp(p); b.append(f"<line x1='{L}' x2='{W-Rm}' y1='{y:.1f}' y2='{y:.1f}' stroke='{MUT}' stroke-opacity='.18'/>")
        b.append(T(L - 4, y + 4, ('$' + (f"{p//1000}K" if p >= 1000 else str(p))), 10.5, MUT, 'end'))
    for yy in range(2014, 2027, 2):
        i = (yy - 2013) * 12; b.append(T(Xp(i), H - 7, str(yy), 10.5, MUT, 'middle'))
    pts = ' '.join(f"{Xp(mi(m)):.1f},{Yp(mc[m]):.1f}" for m in mons if Yp(mc[m]) < H - B + 2)
    b.append(f"<polyline points='{pts}' fill='none' stroke='{INK}' stroke-width='1.4'/>")
    fl = lambda m: 10 ** (fa + fb * math.log10(dof(int(m[:4]), int(m[5:]))))
    tp = lambda m: 10 ** (ta + tb * math.log10(dof(int(m[:4]), int(m[5:]))))
    for f, col, dash in ((fl, GR, ''), (tp, RD, '')):
        P = ' '.join(f"{Xp(mi(m)):.1f},{Yp(f(m)):.1f}" for m in mons if Tp - 2 < Yp(f(m)) < H - B + 2)
        b.append(f"<polyline points='{P}' fill='none' stroke='{col}' stroke-width='2.2'/>")
    for m, p in pk:
        b.append(f"<circle cx='{Xp(mi(m)):.1f}' cy='{Yp(p):.1f}' r='4' fill='{RD}' stroke='{PAPER}' stroke-width='1.5'/>")
    now = mons[-1]
    b += tags(W, Rm, [(Yp(tp(now)), RD, 'вершины', '$' + M(round(tp(now), -3) / 1000) + 'K'),
                      (Yp(fl(now)), GR, 'дно', '$' + M(round(fl(now), -3) / 1000) + 'K'),
                      (Yp(mc[now]), INK, 'цена', '$' + M(round(mc[now], -2) / 1000) + 'K' if False else '$' + f"{mc[now]/1000:.1f}".replace('.', ',') + 'K')])
    save('ch6_cycle.svg', svg(W, H, 'Две линии цикла биткоина', b))
    return round(fl(now)), round(tp(now))


# ---------- 7. Как устроена карта: пробой 21.12 ----------
def ch7():
    R = h4rows(); tl = J['tl']['4h']; sup, res = tl['sup'], tl['res']
    ta = ms2t(sup['a'][0]); i0 = next(i for i, r in enumerate(R) if r['t'] >= ta) - 2
    brk_t = sup['brk'][2] if sup.get('brk') else R[-1]['t']; ib = next(i for i, r in enumerate(R) if r['t'] == brk_t)
    R2 = R[i0: min(len(R), ib + 3)]; n = len(R2)
    W, H, L, Rm, Tp, B = 360, 250, 8, 76, 14, 24
    hi = max(r['h'] for r in R2); lo = min(r['l'] for r in R2); pad = (hi - lo) * 0.06; hi += pad; lo -= pad
    cw = (W - L - Rm) / n; X = lambda i: L + cw * (i + 0.5); Y = lambda p: Tp + (hi - p) / (hi - lo) * (H - Tp - B)
    idx = {r['t']: i for i, r in enumerate(R2)}
    def lf(x):
        (ta_, pa), (tb_, pb) = x['a'], x['b']; k = (pb - pa) / (tb_ - ta_)
        return lambda t: pa + k * (dt.datetime.strptime(t, '%Y-%m-%dT%H').replace(tzinfo=dt.timezone.utc).timestamp() * 1000 - ta_)
    fs, fr = lf(sup), lf(res); b = []
    bx = [x for x in J['rng']['4h']['boxes'] if x['brk'] is None]
    if bx:
        x_ = bx[-1]; s_ = ms2t(x_['s']); e_ = ms2t(x_['e'])
        if s_ in idx:
            xa, xe = X(idx[s_]) - cw / 2, X(idx.get(e_, n - 1)) + cw / 2
            b.append(f"<rect x='{xa:.1f}' y='{Y(x_['hi']):.1f}' width='{xe-xa:.1f}' height='{Y(x_['lo'])-Y(x_['hi']):.1f}' fill='{GD}' fill-opacity='.08' stroke='{GD}' stroke-opacity='.6' stroke-dasharray='4 3'/>")
            b.append(T(xa + 4, Y(x_['hi']) + 13, 'блок', 11, GD))
    b += candles(R2, X, Y, cw)
    ia = idx.get(ms2t(sup['a'][0]), 0)
    b.append(f"<line x1='{X(ia):.1f}' y1='{Y(fs(R2[ia]['t'])):.1f}' x2='{X(idx[brk_t]):.1f}' y2='{Y(fs(brk_t)):.1f}' stroke='{GR}' stroke-width='2' stroke-dasharray='6 4'/>")
    b.append(f"<line x1='{X(0):.1f}' y1='{Y(fr(R2[0]['t'])):.1f}' x2='{X(n-1):.1f}' y2='{Y(fr(R2[-1]['t'])):.1f}' stroke='{RD}' stroke-width='2' stroke-dasharray='6 4'/>")
    xb, yb = X(idx[brk_t]), Y(fs(brk_t))
    b.append(f"<circle cx='{xb:.1f}' cy='{yb:.1f}' r='7' fill='none' stroke='{GR}' stroke-width='2.5'/>")
    b.append(f"<rect x='{xb-118:.1f}' y='{yb+30:.1f}' width='108' height='20' rx='4' fill='{PAPER}' fill-opacity='.9' stroke='{GR}'/>" + T(xb - 64, yb + 44, '▼ пробой подд.', 12.5, GR, 'middle', '700'))
    for k in range(0, n, 6):
        b.append(T(X(k), H - 7, hague(R2[k]['t'])[:5], 10.5, MUT, 'middle'))
    b += tags(W, Rm, [(Y(fr(R2[-1]['t'])), RD, 'сопр.', M(fr(R2[-1]['t']))), (yb, GR, 'подд. в пробой', M(fs(brk_t))), (Y(sup['brk'][1]), INK, 'закрытие', M(sup['brk'][1]))])
    save('ch7_break.svg', svg(W, H, 'Пробой наклонной поддержки 21.12', b))


# ---------- 8. «Докажи систему»: оценки аудитора ----------
def ch8():
    pts = [('15.12', 6.0, '№1'), ('16.12', 6.5, '№2 тесты'), ('18.12', 7.1, '№3'), ('18.12', 7.1, '№4 случайные входы'),
           ('19.12', 7.2, '№5 реестр гипотез'), ('20.12', 7.4, '№6 провалы опубл.'), ('20.12', 7.4, '№7')]
    W, H, L, R_, Tp, B = 360, 250, 34, 14, 44, 46
    lo, hi = 5.5, 8.0; n = len(pts)
    X = lambda i: L + (W - L - R_) * i / (n - 1); Y = lambda v: Tp + (hi - v) / (hi - lo) * (H - Tp - B)
    b = []
    for v in (6, 7, 8):
        b.append(f"<line x1='{L}' x2='{W-R_}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' stroke='{MUT}' stroke-opacity='.18'/>" + T(L - 6, Y(v) + 4, str(v), 11, MUT, 'end'))
    b.append(f"<polyline points='{' '.join(f'{X(i):.1f},{Y(p[1]):.1f}' for i, p in enumerate(pts))}' fill='none' stroke='{GR}' stroke-width='2.4'/>")
    for i, (d, v, lab) in enumerate(pts):
        b.append(f"<circle cx='{X(i):.1f}' cy='{Y(v):.1f}' r='4.5' fill='{GR}' stroke='{PAPER}' stroke-width='1.5'/>")
        b.append(T(X(i), Y(v) - 10, f"{v:.1f}".replace('.', ','), 11.5, INK, 'middle', '700'))
        b.append(T(X(i), H - 30, lab.split(' ')[0], 11, INK, 'middle'))
        b.append(T(X(i), H - 16, d, 10, MUT, 'middle'))
    b.append(T(W / 2, 22, 'внешний аудитор, 7 проверок: 6 → 7,4 из 10', 12.5, MUT, 'middle', extra="font-style='italic'"))
    save('ch8_audits.svg', svg(W, H, 'Оценки внешнего аудитора', b))


# ---------- 9. Скрытый покупатель: 16–19.12 ----------
def ch9():
    R = h4rows(); P = J['prints']['items'][0]
    t0 = P['spikes'][0][0]; i0 = next(i for i, r in enumerate(R) if r['t'] >= t0) - 1
    ix = next(i for i, r in enumerate(R) if r['t'] == P['x_t']); R2 = R[i0: ix + 3]; n = len(R2); idx = {r['t']: i for i, r in enumerate(R2)}
    W, H, L, Rm, Tp = 360, 330, 8, 76, 14; PH = 200; DT, DB = 222, 300
    hi = max(max(r['h'] for r in R2), P['tp']); lo = min(min(r['l'] for r in R2), P['stop']); pad = (hi - lo) * 0.05; hi += pad; lo -= pad
    cw = (W - L - Rm) / n; X = lambda i: L + cw * (i + 0.5); Y = lambda p: Tp + (hi - p) / (hi - lo) * (PH - Tp)
    b = []
    b += candles(R2, X, Y, cw)
    ie = idx[P['entry_t']]; ixx = idx[P['x_t']]
    b.append(f"<line x1='{X(ie):.1f}' x2='{W-Rm:.1f}' y1='{Y(P['stop']):.1f}' y2='{Y(P['stop']):.1f}' stroke='{RD}' stroke-dasharray='6 4' stroke-width='1.5'/>")
    b.append(f"<line x1='{X(ie):.1f}' x2='{W-Rm:.1f}' y1='{Y(P['tp']):.1f}' y2='{Y(P['tp']):.1f}' stroke='{GR}' stroke-dasharray='6 4' stroke-width='1.5'/>")
    b.append(f"<line x1='{X(0):.1f}' x2='{W-Rm:.1f}' y1='{Y(45400):.1f}' y2='{Y(45400):.1f}' stroke='{GD}' stroke-dasharray='2 3' stroke-width='1.3'/>" + T(X(0) + 2, Y(45400) - 4, 'спор: закрытие выше $45 400', 11, GD))
    b.append(f"<circle cx='{X(ie):.1f}' cy='{Y(P['e']):.1f}' r='6' fill='{GR}' stroke='{PAPER}' stroke-width='2'/>")
    b.append(f"<rect x='{X(ixx)-6:.1f}' y='{Y(P['tp'])-6:.1f}' width='12' height='12' fill='{GR}' stroke='{PAPER}' stroke-width='2'/>")
    b += tags(W, Rm, [(Y(P['tp']), GR, 'цель 2R', M(P['tp'])), (Y(P['e']), INK, 'вход', M(P['e'])), (Y(P['stop']), RD, 'стоп', M(P['stop']))])
    # дельта
    dmax = max(abs(r['dl']) for r in R2) or 1; zy = (DT + DB) / 2; sc = (DB - DT) / 2 / dmax
    b.append(f"<line x1='{L}' x2='{W-Rm}' y1='{zy}' y2='{zy}' stroke='{MUT}' stroke-opacity='.4'/>" + T(L + 2, DT - 4, 'дельта (покупки − продажи), 4Ч', 11, MUT))
    for i, r in enumerate(R2):
        h_ = r['dl'] * sc; c = GR if r['dl'] >= 0 else RD
        b.append(f"<rect x='{X(i)-cw*0.33:.1f}' y='{min(zy, zy-h_):.1f}' width='{cw*0.66:.1f}' height='{max(1,abs(h_)):.1f}' fill='{c}' fill-opacity='.85'/>")
    sp = [(idx[t], R2[idx[t]]['dl']) for t, _ in P['spikes'] if t in idx]
    if len(sp) >= 2:
        b.append(f"<polyline points='{' '.join(f'{X(i):.1f},{zy-v*sc:.1f}' for i, v in sp)}' fill='none' stroke='{GR}' stroke-width='1.8' stroke-dasharray='5 4'/>")
        for i, v in sp:
            b.append(f"<circle cx='{X(i):.1f}' cy='{zy-v*sc:.1f}' r='4' fill='{GR}' stroke='{PAPER}' stroke-width='1.5'/>")
    for k in range(0, n, 6):
        b.append(T(X(k), H - 8, hague(R2[k]['t'])[:5], 10.5, MUT, 'middle'))
    save('ch9_buyer.svg', svg(W, H, 'Скрытый покупатель 16–19 декабря', b))


# ---------- 10. Клин на долларе: схема правила ----------
def ch10():
    W, H, L, Rm, Tp, B = 360, 250, 14, 14, 46, 30
    n = 120; xs = list(range(n))
    import math as m_
    fast = [(-0.15 - 0.6 * i / n) * 1.0 + 0.9 * (1 - i / n) * m_.sin(i / 6.5) for i in xs]
    fast = [v + (0.0 if i < 104 else (i - 104) * 0.09) for i, v in zip(xs, fast)]
    slow = []; a = 2 / 10
    for v in fast: slow.append(v if not slow else slow[-1] + a * (v - slow[-1]))
    lo, hi = min(fast + slow) - 0.15, max(fast + slow) + 0.2
    X = lambda i: L + (W - L - Rm) * i / (n - 1); Y = lambda v: Tp + (hi - v) / (hi - lo) * (H - Tp - B)
    b = [f"<line x1='{L}' x2='{W-Rm}' y1='{Y(0):.1f}' y2='{Y(0):.1f}' stroke='{MUT}' stroke-opacity='.45'/>", T(W - Rm, Y(0) - 4, '0', 11, MUT, 'end')]
    cr = [i for i in range(1, n) if (fast[i - 1] - slow[i - 1]) * (fast[i] - slow[i]) < 0]
    up = [i for i in cr if fast[i] < slow[i]]; dn = [i for i in cr if fast[i] > slow[i]]
    reds = [i for i in up if i < 104]; greens = [i for i in dn if i < 104]
    if len(reds) >= 2:
        a_ = max(reds, key=lambda i: fast[i]); later = [i for i in reds if i > a_]
        if later:
            sl = max((fast[i] - fast[a_]) / (i - a_) for i in later)
            b.append(f"<line x1='{X(a_):.1f}' y1='{Y(fast[a_]):.1f}' x2='{X(n-1):.1f}' y2='{Y(fast[a_]+sl*(n-1-a_)):.1f}' stroke='{RD}' stroke-width='1.8' stroke-dasharray='6 4'/>")
    if len(greens) >= 2:
        g0 = greens[0]; sl2 = min((fast[i] - fast[g0]) / (i - g0) for i in greens[1:])
        b.append(f"<line x1='{X(g0):.1f}' y1='{Y(fast[g0]):.1f}' x2='{X(n-1):.1f}' y2='{Y(fast[g0]+sl2*(n-1-g0)):.1f}' stroke='{GR}' stroke-width='1.8' stroke-dasharray='6 4'/>")
    b.append(f"<polyline points='{' '.join(f'{X(i):.1f},{Y(v):.1f}' for i, v in enumerate(slow))}' fill='none' stroke='{GD}' stroke-width='1.8'/>")
    b.append(f"<polyline points='{' '.join(f'{X(i):.1f},{Y(v):.1f}' for i, v in enumerate(fast))}' fill='none' stroke='{BL}' stroke-width='1.8'/>")
    for i in reds: b.append(f"<circle cx='{X(i):.1f}' cy='{Y(fast[i]):.1f}' r='3.2' fill='{RD}'/>")
    for i in greens: b.append(f"<circle cx='{X(i):.1f}' cy='{Y(fast[i]):.1f}' r='3.2' fill='{GR}'/>")
    b.append(T(W / 2, 24, 'обе линии MACD над верхней гранью → тренд сменился', 12.5, INK, 'middle', '700'))
    b.append(T(L + 4, H - 10, 'MACD · схема правила, не реальные данные', 11.5, MUT, 'start', extra="font-style='italic'"))
    save('ch10_wedge.svg', svg(W, H, 'Клин на MACD: схема правила', b))


# ---------- 11. Подготовка: лестница риска ----------
def ch11():
    W, H = 400, 300; b = []
    steps = [(GR, '1,5% на стоп', 'сейчас'), (GD, '3% на стоп', 'только после 10–15 живых сделок и просадки ≤10%')]
    for k, (col, t, s) in enumerate(steps):
        x = 16 + k * 70; y = 200 - k * 70; w = 368 - k * 70
        b.append(f"<rect x='{x}' y='{y}' width='{w}' height='60' rx='10' fill='#fff6e0' fill-opacity='.45' stroke='{col}' stroke-width='2'/>")
        b.append(T(x + 14, y + 26, t, 17, col, 'start', '700')); b.append(T(x + 14, y + 46, s, 12, INK))
    b.append(f"<rect x='156' y='60' width='228' height='60' rx='10' fill='none' stroke='{RD}' stroke-width='2' stroke-dasharray='6 4'/>")
    b.append(T(170, 86, '7,5% · маржа 30%', 17, RD, 'start', '700', "text-decoration='line-through'")); b.append(T(170, 106, 'никогда', 12, RD))
    b.append(T(16, 30, 'Суб-счёт Bybit: ключ только на торговлю, без вывода,', 12, INK))
    b.append(T(16, 47, 'привязка к IP, стоп на бирже, стоп-кран −13%', 12, INK))
    b.append(T(W / 2, H - 12, 'деньги — последний шаг, а не первый', 12.5, MUT, 'middle', extra="font-style='italic'"))
    save('ch11_risk.svg', svg(W, H, 'Лестница риска', b))


# ---------- 8б. Двадцать идей: что подтвердилось ----------
def ch8b():
    import re
    rows = []
    for l in open(os.path.join(ROOT, 'docs', 'HYPOTHESES.md'), encoding='utf-8'):
        m = re.match(r'^\| *(\d+) *\|', l)
        if m:
            c = [x.strip() for x in l.strip().strip('|').split('|')]
            res = c[5].lower()
            k = 'ok' if res.startswith('**подтверждено') else 'mid' if ('частично' in res or 'интересно' in res or res.startswith('btc через')) else 'no'
            rows.append((int(c[0]), k, c[2]))
    W, H = 360, 290; b = []
    col = {'ok': GR, 'mid': GD, 'no': RD}
    cs, gap, x0, y0 = 54, 10, 22, 44
    for j, (n, k, t) in enumerate(rows[:20]):
        x = x0 + (j % 5) * (cs + gap); y = y0 + (j // 5) * (cs - 14 + gap)
        b.append(f"<rect x='{x}' y='{y}' width='{cs}' height='{cs-14}' rx='6' fill='{col[k]}' fill-opacity='{.9 if k!='no' else .75}'/>" + T(x + cs / 2, y + (cs - 14) / 2 + 5, str(n), 14, PAPER, 'middle', '700'))
    nk = {k: sum(1 for r in rows if r[1] == k) for k in col}
    b.append(T(W / 2, 26, f'Реестр: {len(rows)} идей, правило записано до проверки', 13, INK, 'middle', '700'))
    for lx, k, lab in ((22, 'ok', f"подтверждено — {nk['ok']}"), (165, 'mid', f"частично — {nk['mid']}"), (270, 'no', f"нет — {nk['no']}")):
        b.append(f"<rect x='{lx}' y='{H-28}' width='12' height='12' rx='3' fill='{col[k]}'/>" + T(lx + 17, H - 18, lab, 11.5, INK))
    save('ch8b_ideas.svg', svg(W, H, 'Двадцать проверенных идей', b))


# ---------- 10б. Клин: что показали проверки ----------
def ch10b():
    data = [('v1 · 8 монет, 1Ч', 130, 0.76, 1.41, 'хуже случайного'),
            ('v2 · 9 монет, 4Ч', 28, 4.95, 1.21, 'пограничный'),
            ('v2 × попутный ветер', 10, 14.1, 2.79, 'интересно, не доказано')]
    W, H, L = 360, 250, 14; b = []
    b.append(T(W / 2, 24, 'Рост через 7 дней после сигнала: клин и база', 13, INK, 'middle', '700'))
    mx = 15.0; bw = 300 / mx
    for i, (lab, n, v, base, verdict) in enumerate(data):
        y = 48 + i * 64
        b.append(T(L + 6, y, f"{lab} · сигналов {n}", 12.5, INK))
        b.append(f"<rect x='{L+6}' y='{y+6}' width='{max(2,v*bw):.1f}' height='14' rx='3' fill='{GR}'/>" + T(L + 12 + v * bw, y + 18, f"+{v:.2f}".rstrip('0').rstrip('.').replace('.', ',') + '%', 12, GR, 'start', '700'))
        b.append(f"<rect x='{L+6}' y='{y+23}' width='{max(2,base*bw):.1f}' height='10' rx='3' fill='{MUT}' fill-opacity='.6'/>" + T(L + 12 + base * bw, y + 32, f"база +{base:.2f}".rstrip('0').rstrip('.').replace('.', ',') + '%', 11, MUT))
        b.append(T(W - 14, y, verdict, 11.5, RD if i == 0 else GD, 'end', '700'))
    b.append(T(W / 2, H - 14, 'после поправки на 20 проверок не доказан ни один вариант', 11.5, MUT, 'middle', extra="font-style='italic'"))
    save('ch10b_results.svg', svg(W, H, 'Клин MACD: результаты проверок', b))


# ---------- 6б. Поток денег в ETF и сигналы C ----------
def ch6b():
    E = [r for r in J['etf'] if r[0] >= '2026-08-01']
    if not E: return
    def ema(v, n):
        out, k = [], 2 / (n + 1)
        for x in v: out.append(x if not out else out[-1] + k * (x - out[-1]))
        return out
    allv = [r[1] for r in J['etf']]; f_all, s_all = ema(allv, 10), ema(allv, 30); off = len(J['etf']) - len(E)
    fa, sa = f_all[off:], s_all[off:]
    W, H, L, Rm, Tp, B = 360, 250, 8, 46, 50, 24; n = len(E)
    lo = min(min(r[1] for r in E), min(fa + sa)); hi = max(max(r[1] for r in E), max(fa + sa)); pad = (hi - lo) * 0.06; lo -= pad; hi += pad
    cw = (W - L - Rm) / n; X = lambda i: L + cw * (i + 0.5); Y = lambda v: Tp + (hi - v) / (hi - lo) * (H - Tp - B)
    b = [f"<line x1='{L}' x2='{W-Rm}' y1='{Y(0):.1f}' y2='{Y(0):.1f}' stroke='{MUT}' stroke-opacity='.5'/>"]
    for v in (-500, 500, 1000):
        if lo < v < hi: b.append(f"<line x1='{L}' x2='{W-Rm}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' stroke='{MUT}' stroke-opacity='.15'/>" + T(W - Rm + 4, Y(v) + 4, f"{v:+d}".replace('-', '−'), 10.5, MUT))
    for i, (d, v) in enumerate(E):
        c = GR if v >= 0 else RD; y1, y2 = sorted((Y(0), Y(v)))
        b.append(f"<rect x='{X(i)-cw*0.35:.1f}' y='{y1:.1f}' width='{cw*0.7:.1f}' height='{max(0.8,y2-y1):.1f}' fill='{c}' fill-opacity='.55'/>")
    b.append(f"<polyline points='{' '.join(f'{X(i):.1f},{Y(v):.1f}' for i, v in enumerate(sa))}' fill='none' stroke='{INK}' stroke-width='2.6'/>")
    b.append(f"<polyline points='{' '.join(f'{X(i):.1f},{Y(v):.1f}' for i, v in enumerate(fa))}' fill='none' stroke='#7a2f7a' stroke-width='1.6'/>")
    di = {d: i for i, (d, v) in enumerate(E)}
    for t in J['replay']['C']['trades']:
        if t['sd'] in di and t['dir'] > 0:
            i = di[t['sd']]; b.append(T(X(i), Tp - 8, '★', 15, GD, 'middle') + f"<line x1='{X(i):.1f}' x2='{X(i):.1f}' y1='{Tp-2}' y2='{H-B}' stroke='{GD}' stroke-opacity='.5' stroke-dasharray='3 3'/>")
    months = {}
    for i, (d, v) in enumerate(E):
        months.setdefault(d[:7], i)
    RU = ['янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек']
    for m, i in months.items(): b.append(T(X(i), H - 7, RU[int(m[5:]) - 1], 10.5, MUT, 'start'))
    b.append(T(L + 4, 20, 'млн $ в день · тонкая — быстрая средняя, толстая — медленная', 11, MUT))
    save('ch6b_etf.svg', svg(W, H, 'Поток денег в биржевые фонды ETF и сигналы C★', b))


if __name__ == '__main__':
    ch1(); ch3(); ch4(); ch5(); f = ch6(); ch7(); ch8(); ch9(); ch10(); ch11(); ch8b(); ch10b(); ch6b()
    print('картинки глав готовы; дно/вершины сейчас', f)
