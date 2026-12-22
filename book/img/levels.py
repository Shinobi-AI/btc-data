"""22.12.2026 — схема «Что главное на карте» для главы 7 (Shinobi_Di: «наглядное пояснение: что главное, что второстепенное, что сигнал»).
Та же иерархия, что в Руководстве сайта (#lvlMap): ★ сигнал -> замки -> сделка; фон и наблюдение вход не меняют.
Стиль — пергаментная карточка (charts.py). Запуск: python3 book/img/levels.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from charts import svg, save, T, INK, MUT, GR, RD, GD, BL, ARROW_DEF


def card(x, y, w, h, col, title, sub, lines):
    s = [f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='10' fill='#fff6e0' fill-opacity='.45' stroke='{col}' stroke-width='2'/>",
         T(x + 10, y + 22, title, 15, col, 'start', '700'), T(x + 10, y + 38, sub, 10.5, INK, 'start', '400', "font-style='italic'")]
    for i, l in enumerate(lines):
        s.append(T(x + 10, y + 56 + i * 15, l, 10.5, MUT))
    return ''.join(s)


def arrow(x1, y, x2):
    return f"<line x1='{x1}' y1='{y}' x2='{x2}' y2='{y}' stroke='{MUT}' stroke-width='2' marker-end='url(#bkA)'/>"


def levels():
    W, H = 400, 372; b = [ARROW_DEF]
    b.append(T(16, 28, 'Что главное на карте', 15, INK, 'start', '700'))
    y = 44; h = 112
    b.append(card(8, y, 114, h, GD, '★ Сигнал', 'единственный повод', ['C, E, T3, O на 1Д', 'вход на закрытии', 'следующего дня']))
    b.append(arrow(123, y + h / 2, 134))
    b.append(card(136, y, 138, h, RD, 'Замки', 'могут отменить вход', ['день события и канун', 'не больше 3 позиций', 'риск не больше 2%', 'стоп и тейк из списка']))
    b.append(arrow(275, y + h / 2, 286))
    b.append(card(288, y, 104, h, GR, 'Сделка', 'робот и ты', ['выход: стоп, тейк', 'или срок']))
    y2 = 170; h2 = 128; w2 = 186
    b.append(card(10, y2, w2, h2, BL, 'Фон', 'где мы в цикле · вход не меняет', ['линии дна и вершин', 'поток ETF без ★', 'макро-компас: ветер', 'прогноз на 7 и 30 дней']))
    b.append(card(204, y2, w2, h2, MUT, 'Наблюдение', 'чтение рынка · не сигнал', ['выдох MACD без ★', 'дельта покупок и продаж', 'наклонные и блоки', 'журнал 4Ч, новости']))
    b.append(T(W / 2, 322, 'Без ★ сделки нет. Замок может отменить даже ★.', 12.5, INK, 'middle', '700'))
    b.append(T(W / 2, 342, 'Фон и наблюдение помогают понимать рынок,', 12, MUT, 'middle', '400', "font-style='italic'"))
    b.append(T(W / 2, 358, 'но вход не меняют.', 12, MUT, 'middle', '400', "font-style='italic'"))
    save('ch7_levels.svg', svg(W, H, 'Что главное на карте: сигнал, замки, сделка; фон и наблюдение', b))


if __name__ == '__main__':
    levels(); print('ch7_levels')
