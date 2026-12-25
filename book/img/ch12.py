"""22.12.2026 — картинки к главе 12 (Shinobi_Di: «в книге про Зеркало — скрины, сложный процент и его пояснение, ранги — как зарабатываются»).
Стиль — пергаментная карточка, как у всех картинок книги (charts.py). Цифры — те же, что в коде Зеркала:
RANKS2 (пороги рангов), веса индекса 40/30/20/10, темп ★ = cagr реплея PF из data.json, потолок жадности 1,5% в день.
Запуск: python3 book/img/ch12.py. В автосборку не включать — это снимок на 22.12.2026."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from charts import svg, save, T, tags, M, J, INK, MUT, GRID, GR, RD, GD, BL, PAPER

RANKS = [('足軽', 'Асигару', 0), ('侍', 'Самурай', 30), ('浪人', 'Ронин', 40), ('武士', 'Буши', 55), ('剣士', 'Кэнси', 65),
         ('師範', 'Сихан', 75), ('武将', 'Бусё', 85), ('忍者', 'Синоби', 90), ('将軍', 'Сёгун', 95)]


def ranks():
    W, H = 400, 520; b = []
    b.append(T(16, 28, 'Индекс дисциплины — 100 баллов за последние 365 дней', 13, INK, 'start', '700'))
    parts = [(40, GR, 'Риск', '−8 за красное нарушение, −3 за жёлтое'),
             (30, BL, 'Журнал', 'день со сделкой или отметкой «пауза»'),
             (20, GD, 'Цели', 'месяц, где капитал не ниже плана'),
             (10, RD, 'Кривая', 'капитал в пределах ±5% от плана')]
    x = 16; Wb = 368
    for v, col, name, how in parts:
        w = Wb * v / 100
        b.append(f"<rect x='{x:.1f}' y='40' width='{w:.1f}' height='26' fill='{col}' fill-opacity='.85'/>")
        b.append(T(x + w / 2, 58, f'{name} {v}' if v > 10 else str(v), 12, PAPER, 'middle', '700'))
        x += w
    for k, (v, col, name, how) in enumerate(parts):
        y = 88 + k * 19
        b.append(f"<rect x='16' y='{y-10}' width='10' height='10' fill='{col}' fill-opacity='.85'/>")
        b.append(T(32, y, f'<tspan font-weight="700">{name} {v}</tspan> — {how}', 12, INK))
    b.append(T(16, 177, 'Опыт: баллы риска и кривой полные только с 10-й сделки за год —', 11.5, MUT))
    b.append(T(16, 192, 'ранг нельзя получить авансом.', 11.5, MUT))
    # лестница рангов: полоса = порог индекса
    top = 214; rh = 30; L = 132; Wl = 210
    b.append(T(16, top - 2, 'Ранг по индексу', 13, INK, 'start', '700'))
    for k, (jp, ru, mn) in enumerate(reversed(RANKS)):
        y = top + 12 + k * rh
        hi = ru == 'Сихан'
        col = GD if hi else INK
        b.append(T(16, y + 15, jp, 13, col, 'start', '700'))
        b.append(T(56, y + 15, ru, 13, col, 'start', '700' if hi else '400'))
        b.append(f"<rect x='{L}' y='{y+4}' width='{Wl}' height='16' rx='4' fill='none' stroke='{GRID}'/>")
        if mn:
            b.append(f"<rect x='{L}' y='{y+4}' width='{Wl*mn/100:.1f}' height='16' rx='4' fill='{col}' fill-opacity='{.75 if hi else .35}'/>")
        b.append(T(L + Wl + 8, y + 17, f'от {mn}', 12, col, 'start', '700' if hi else '400'))
    # отметка робота
    ry = top + 12 + 3 * rh  # строка Сихан
    xr = L + Wl * 82 / 100
    b.append(f"<line x1='{xr:.1f}' x2='{xr:.1f}' y1='{ry+1}' y2='{ry+23}' stroke='{GD}' stroke-width='2.5'/>")
    b.append(T(16, H - 16, '★ робот по истории за год, строго по правилам: индекс 82 — Сихан', 11.5, GD, 'start', '700'))
    save('ch12_ranks.svg', svg(W, H, 'Как зарабатывается ранг: индекс дисциплины и девять рангов', b))


def compound():
    W, H = 400, 330; L, R, Tp, B = 16, 74, 46, 34; b = []
    cagr = 0.317   # 25.12: снимок на 22.12 (темп ★ $1 317); живой cagr реплея с тех пор 0.316 — картинку книги не двигаем
    rs = (1 + cagr) ** (1 / 365) - 1
    plan = 2 ** (1 / 365) - 1           # пример: $1 000 -> $2 000 за 12 месяцев
    ceil = 0.015
    days = 365; lo, hi = math.log10(900), math.log10(400000)
    X = lambda d: L + (W - L - R) * d / days
    Y = lambda v: Tp + (H - Tp - B) * (1 - (math.log10(v) - lo) / (hi - lo))
    for v in (1000, 10000, 100000):
        b.append(f"<line x1='{L}' x2='{W-R}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' stroke='{GRID}' stroke-dasharray='2 4'/>")
        # 25.12: подпись $1 000 — под линией сетки: из этой точки стартуют все три линии и перечёркивали её
        b.append(T(L + 2, Y(v) + 11 if v == 1000 else Y(v) - 4, '$' + M(v), 10, MUT))
    # зона, где стоит цель для индекса: от темпа ★ до потолка
    pts_lo = [(X(d), Y(1000 * (1 + rs) ** d)) for d in range(0, days + 1, 5)]
    pts_hi = [(X(d), Y(1000 * (1 + ceil) ** d)) for d in range(days, -1, -5)]
    poly = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts_lo + pts_hi)
    b.append(f"<polygon points='{poly}' fill='{GD}' fill-opacity='.08'/>")

    def line(r, col, dash='', wdt=2.5):
        pts = ' '.join(f'{X(d):.1f},{Y(1000*(1+r)**d):.1f}' for d in range(0, days + 1, 3))
        return f"<polyline points='{pts}' fill='none' stroke='{col}' stroke-width='{wdt}' {dash}/>"
    b.append(line(ceil, RD, "stroke-dasharray='6 4'"))
    b.append(line(plan, GR))
    b.append(line(rs, GD, "stroke-dasharray='3 3'"))
    v_c, v_p, v_s = 1000 * (1 + ceil) ** days, 1000 * (1 + plan) ** days, 1000 * (1 + rs) ** days
    # 25.12 (Shinobi_Di: «итоговая цифра выглядит как 229 тысяч»): так и есть — 1,5% в день за год = ×229, из $1 000 — $229 тыс.;
    # подпись теперь говорит это прямо, чтобы не читалось как опечатка
    # 25.12 (Shinobi_Di: «напиши точное число и слово тысяч»): ярлык потолка в три строки — ×229, точная сумма и «229 тысяч»
    yc = Y(v_c)
    b.append(f"<rect x='{W-R+3}' y='{yc-14:.1f}' width='{R-7}' height='42' rx='4' fill='{RD}'/>")
    b.append(T(W - R / 2, yc - 3, f'потолок ×{round(v_c / 1000)}', 10.5, PAPER, 'middle'))
    b.append(T(W - R / 2, yc + 10, '$' + M(v_c), 11.5, PAPER, 'middle', '700'))
    b.append(T(W - R / 2, yc + 23, f'{round(v_c / 1000)} тысяч', 10.5, PAPER, 'middle'))
    b += tags(W, R, [(Y(v_p), GR, 'план ×2', '$' + M(v_p)), (Y(v_s), GD, 'темп ★', '$' + M(v_s))])
    for m in range(0, 13, 3):
        b.append(T(X(m * days / 12), H - 14, f'{m} мес', 10.5, MUT, 'middle'))
    b.append(T(L, 20, '$1 000 за год при разном темпе · шкала логарифмическая', 12.5, INK, 'start', '700'))
    b.append(T(L, 36, f'темп ★ {rs*100:.3f}% в день · план {plan*100:.2f}% · потолок 1,5% в день', 11, MUT))
    # 25.12 (Shinobi_Di: «надпись наложилась, перекрылась»): подпись была над линией и шла вправо вдоль подъёма — линия
    # её перечёркивала. Теперь она ПОД линией: линия уходит вверх быстрее, чем тянется текст
    b.append(T(X(150), Y(1000 * (1 + ceil) ** 150) + 20, '1,5% в день = ×' + str(round(v_c / 1000)) + ' за год',
               11, RD, 'start', '700'))
    save('ch12_compound.svg', svg(W, H, 'Сложный процент: темп робота, пример плана и потолок жадности', b))


if __name__ == '__main__':
    ranks(); compound(); print('ch12: ranks, compound')
