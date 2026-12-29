"""Мазки рамки «сумиэ» v2 (29.12.2026, по референсам Shinobi_Di: сухая кисть — тяжёлое тело, голова тупая или рваная,
хвост распадается на длинные прожилки разной длины, внутри тела тонкие светлые просветы, по краю — брызги).

Каждый мазок — набор «волосков» (дорожек) поперёк ширины полосы; каждая дорожка — цепочка сегментов с заострёнными концами.
Плотное тело до 55–80% длины, дальше сухой хвост: дорожки рвутся и кончаются на 80–100%. viewBox 400×W, SVG тянется по длине
окна (preserveAspectRatio=none) — прожилки идут вдоль края, поэтому растяжение их не портит.

Запуск: python3 tools/design/sumi_strokes.py → печатает CSS-переменные --sumi1..4 (вставляются в btc_cycle_map.html).
"""
import random, urllib.parse

L, W = 400.0, 12.0


def _noise(R, n, amp, smooth=3):
    v = [R.uniform(-1, 1) for _ in range(n + smooth)]
    return [amp * sum(v[i:i + smooth]) / smooth for i in range(n)]


def stroke(seed):
    R = random.Random(seed)
    P = lambda x, y: '%.1f %.2f' % (x, y)
    body_end = R.uniform(0.45, 0.62) * L
    out = []
    # 1) тело: верхний и нижний край — плавная волна + мелкая рвань, к концу тела чуть сужается
    xs = [6 + i * 4 for i in range(int((body_end - 6) / 4) + 1)]
    nt, nb = _noise(R, len(xs), 0.9, 4), _noise(R, len(xs), 0.9, 4)
    top = [(x, 0.5 + abs(nt[i]) + R.uniform(0, 0.35) + 0.8 * (x / body_end) ** 3) for i, x in enumerate(xs)]
    bot = [(x, W - 0.5 - abs(nb[i]) - R.uniform(0, 0.35) - 0.8 * (x / body_end) ** 3) for i, x in enumerate(xs)]
    # голова: тупая (скруглённая) или рваная (волоски торчат вперёд)
    head = []
    ragged = R.random() < 0.5
    for k in range(13):
        y = bot[0][1] - (bot[0][1] - top[0][1]) * k / 12
        c = abs(k / 12 - 0.5) * 2
        x = (6 - 5.2 * (1 - c ** 2) ** 0.5) + (R.uniform(-1.8, 2.2) if ragged else R.uniform(-0.3, 0.3))
        head.append((max(0.2, x), y))
    # конец тела — «пальцы»: край рвётся на волоски
    tail = []
    for k in range(16):
        y = top[-1][1] + (bot[-1][1] - top[-1][1]) * k / 15
        tail.append((body_end + R.uniform(-34, 8) if k % 2 else body_end + R.uniform(-6, 14), y))
    poly = top + tail + bot[::-1] + head
    out.append('M' + 'L'.join(P(x, y) for x, y in poly) + 'Z')
    # 2) светлые прожилки внутри тела (дыры обратным обходом): тонкие длинные щели, гуще ко второй половине
    for _ in range(R.randint(7, 11)):
        x0 = R.uniform(10, body_end - 30) ** 1.0
        x0 = max(x0, R.uniform(10, body_end - 30))
        ln = R.uniform(18, 90)
        x1 = min(body_end - 8, x0 + ln)
        if x1 - x0 < 10:
            continue
        y = R.uniform(2.6, W - 2.6)
        t = R.uniform(0.18, 0.55)
        # обход против часовой — при nonzero это дыра в теле, а волоски поверх неё не ломаются
        out.append('M%sL%sL%sL%sZ' % (P(x0, y), P(x0 + (x1 - x0) * 0.3, y + t / 2), P(x1, y + R.uniform(-0.2, 0.2)),
                                      P(x0 + (x1 - x0) * 0.3, y - t / 2)))
    # 3) хвост: волоски начинаются внутри тела и тянутся сухими прожилками, сужаясь в острие
    for _ in range(R.randint(12, 17)):
        y = R.uniform(1.2, W - 1.2)
        edge = abs(y / W - 0.5) * 2
        xs0 = body_end - R.uniform(14, 50)
        reach = (L - 1 - body_end) * (R.uniform(0.15, 1.0) ** 0.8) * (1 - 0.55 * edge)
        xe = body_end + reach
        t = R.uniform(0.35, 1.25) * (1 - 0.3 * edge)
        dy = R.uniform(-0.9, 0.9)
        pieces = [(xs0, xe)]
        if R.random() < 0.35 and xe - body_end > 60:          # сухая кисть: волосок рвётся
            m = R.uniform(body_end + 10, xe - 30)
            pieces = [(xs0, m), (m + R.uniform(4, 16), xe)]
        for j, (a0, a1) in enumerate(pieces):
            pts_u, pts_d = [], []
            for k in range(7):
                f = k / 6
                x = a0 + (a1 - a0) * f
                g = (x - xs0) / max(1, xe - xs0)
                yy = y + dy * g * g
                w = t * (1 - g) ** 0.7 + 0.05
                if len(pieces) > 1 and ((j == 0 and k == 6) or (j == 1 and k == 0)):
                    w *= 0.15                                    # место разрыва — острые кончики, не рубленый торец
                pts_u.append((x, yy - w / 2)); pts_d.append((x, yy + w / 2))
            out.append('M' + 'L'.join(P(x, y) for x, y in pts_u + pts_d[::-1]) + 'Z')
    # 4) брызги: у хвоста и у головы
    for _ in range(R.randint(4, 8)):
        cx = R.choice([R.uniform(body_end, L - 3), R.uniform(2, 30)])
        cy = R.choice([R.uniform(0.2, 1.0), R.uniform(W - 1.0, W - 0.2)])
        ln, t = R.uniform(2.5, 7), R.uniform(0.25, 0.5)        # брызга — короткий острый штрих
        out.append('M%sL%sL%sL%sZ' % (P(cx - ln / 2, cy), P(cx, cy - t / 2), P(cx + ln / 2, cy), P(cx, cy + t / 2)))
    return ''.join(out)


def svg(d, horiz, tr):
    vb = '0 0 400 12' if horiz else '0 0 12 400'
    s = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='%s' preserveAspectRatio='none'>"
         "<g transform='%s'><path d='%s'/></g></svg>") % (vb, tr, d)
    return 'url("data:image/svg+xml,' + urllib.parse.quote(s, safe=" =:/.,'-") + '")'


# по кругу: верх слева направо, правый сверху вниз, низ справа налево, левый снизу вверх (как в v1)
EDGES = [
    ('--sumi1', 11, True, ''),
    ('--sumi2', 23, False, 'matrix(0 1 1 0 0 0)'),
    ('--sumi3', 37, True, 'matrix(-1 0 0 -1 400 12)'),
    ('--sumi4', 53, False, 'matrix(0 1 1 0 0 0) matrix(-1 0 0 -1 400 12)'),
]

if __name__ == '__main__':
    print('body{' + ';'.join('%s:%s' % (n, svg(stroke(s), h, t)) for n, s, h, t in EDGES) + '}')
