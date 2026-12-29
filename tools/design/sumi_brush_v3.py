"""Мазки рамки «сумиэ» v3 (29.12.2026, 302): уголки 「 」 сухой кистью по референсам Shinobi_Di («детали кисти тонкие нужны»).

Вместо векторного контура — модель кисти из волосков (растр, маска PNG):
  • поперёк полосы ~44 волоска; у каждого свой запас туши, расход по длине и длина (крайние короче — рваный край);
  • туши мало → волосок пропускает: зерно бумаги просвечивает (касурэ — сухая кисть), просветы вытягиваются вдоль мазка;
  • голова у угла: нажим, полная ширина, тупая или рваная; хвост распадается на тонкие волоски; редкие брызги.
Рисуется в 2× и сглаживается; результат 1200×36 (под экраны 3×), белое = тушь (маска), цвет даёт CSS (--ink).

Запуск: python3 tools/design/sumi_brush_v3.py [--preview out.png] → печатает CSS-переменные --sumi1..4 (маски) и --vein1..4
(302б: чёрные прожилки — тёмные волоски внутри мазка, для нейтральных окон; по форме совпадают с маской).
  --sumi1 верх 「 (голова слева) · --sumi2 левый 「 (голова сверху) · --sumi3 низ 」 (голова справа) · --sumi4 правый 」 (голова снизу).
"""
import base64, io, sys
import numpy as np
from PIL import Image

L, W, S = 1000, 36, 2          # итоговый размер и множитель сглаживания


def _smooth(R, n, k):
    v = R.standard_normal(n + k)
    c = np.convolve(v, np.ones(k) / k, mode='valid')[:n]
    return c / (np.abs(c).max() + 1e-9)


def stroke(seed):
    R = np.random.default_rng(seed)
    RV = np.random.default_rng(seed + 1000)                   # выбор прожилок — свой генератор, чтобы маски не менялись
    LL, WW = L * S, W * S
    x = np.arange(LL) / LL                                   # 0..1 по длине
    A = np.zeros((WW, LL), np.float32)
    V = np.zeros((WW, LL), np.float32)                        # чёрные прожилки (302б): часть волосков, где туши много
    grain = R.random((WW, LL)).astype(np.float32)            # зерно бумаги
    # зерно тянется вдоль мазка: волокна, а не точки
    k = 9 * S
    grain = np.apply_along_axis(lambda r: np.convolve(r, np.ones(k) / k, mode='same'), 1, grain)
    grain = (grain - grain.min()) / (grain.max() - grain.min())
    # нажим: у головы полная ширина, к хвосту кисть приподнимается
    width = 0.94 - 0.2 * x ** 1.6 + 0.06 * _smooth(R, LL, 90 * S)
    center = 0.5 + 0.035 * _smooth(R, LL, 260 * S)
    nb = 44
    for b in range(nb):
        pos = (b + 0.5) / nb + R.uniform(-0.25, 0.25) / nb   # место волоска поперёк, −0,5..0,5 от центра
        rel = pos - 0.5
        edge = abs(rel) * 2                                   # 0 центр … 1 край
        ink0 = R.uniform(0.8, 1.2) - 0.45 * edge ** 2
        use = R.uniform(0.7, 1.3) * (1 + 0.8 * edge)          # расход туши
        ln = R.uniform(0.62, 1.0) * (1 - 0.32 * edge ** 1.5)  # длина волоска
        ink = ink0 - use * x ** 1.25 + 0.10 * _smooth(R, LL, 40 * S)
        alive = x < ln
        yc = (center + rel * width) * WW
        th = (R.uniform(0.9, 1.7) * S) * (1 - 0.55 * x ** 1.3)   # толщина волоска, к хвосту тоньше
        # где туши мало — волосок «прыгает» по зерну: просветы
        on = alive & (ink > 0.05)
        # сухая кисть рвётся: у волоска 0–3 длинных пропуска в середине тела (белые прожилки, как на референсах)
        for _ in range(R.integers(0, 4)):
            g0 = R.uniform(0.12, 0.85); gl = R.uniform(0.03, 0.22) * (0.5 + g0)
            on &= ~((x > g0) & (x < g0 + gl))
        yy = np.arange(WW)[:, None]
        d = np.abs(yy - yc[None, :]) / np.maximum(th[None, :], 0.4)
        prof = np.clip(1.15 - d, 0, 1)                        # мягкий профиль поперёк
        dry = np.clip((0.75 - ink) / 0.6, 0, 1)                # 0 — мокро, 1 — сухо
        keep = grain > (0.18 + 0.62 * dry[None, :])            # сухо → больше просветов
        hit = prof * on[None, :] * np.where(keep, 1.0, 0.0)
        A = np.maximum(A, hit)
        if RV.random() < 0.3:                                   # прожилка: тёмный волосок, гаснет к сухому хвосту
            V = np.maximum(V, hit * np.clip(ink, 0, 1)[None, :] * np.clip(1.0 - 0.35 * edge, 0, 1))
    # голова: нажим в начале — сплошная, край тупой или рваный
    head = int(R.uniform(0.035, 0.06) * LL)
    ragged = R.random() < 0.6
    jit = _smooth(R, WW, 3 * S)
    for yi in range(WW):
        t = abs(yi / WW - 0.5) * 2
        start = (1 - (1 - t ** 3) ** 0.5) * head * 0.55 + abs(jit[yi]) * head * (0.7 if ragged else 0.25)
        x0 = int(max(0, start)); x1 = int(min(LL, x0 + head * R.uniform(1.4, 2.6)))
        if t < width[0]:
            A[yi, x0:x1] = np.maximum(A[yi, x0:x1], (grain[yi, x0:x1] > 0.08).astype(np.float32))
        A[yi, :max(0, x0)] = 0
    # брызги у головы и хвоста
    for _ in range(R.integers(5, 10)):
        cx = R.choice([R.uniform(0, 0.08), R.uniform(0.6, 0.98)]) * LL
        cy = R.choice([R.uniform(0.0, 0.07), R.uniform(0.93, 1.0)]) * WW
        r = R.uniform(0.6, 1.6) * S
        yy, xx = np.ogrid[:WW, :LL]
        A = np.maximum(A, (((xx - cx) / (r * 2.2)) ** 2 + ((yy - cy) / r) ** 2 < 1).astype(np.float32))
    V = np.minimum(V, A) * np.clip((x - 0.03) / 0.09, 0, 1)[None, :]   # у головы прожилок нет: в углу два мазка накладываются — была «клетка»
    img = Image.fromarray((np.clip(A, 0, 1) * 255).astype(np.uint8), 'L').resize((L, W), Image.LANCZOS)
    vim = Image.fromarray((np.clip(V, 0, 1) * 255).astype(np.uint8), 'L').resize((L, W), Image.LANCZOS)
    return np.asarray(img), np.asarray(vim)


def png_url(a, white=True):
    im = Image.new('LA', (a.shape[1], a.shape[0]), (255 if white else 0, 0))
    im.putalpha(Image.fromarray(a, 'L'))
    buf = io.BytesIO(); im.save(buf, 'PNG', optimize=True)
    return 'url("data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode() + '")'


# голова у угла: верх — слева; левый — сверху; низ — справа; правый — снизу
SEEDS = {'--sumi1': 11, '--sumi2': 23, '--sumi3': 37, '--sumi4': 53}
ORIENT = {'--sumi1': lambda a: a, '--sumi2': lambda a: a.T, '--sumi3': lambda a: a[::-1, ::-1], '--sumi4': lambda a: a.T[::-1, ::-1]}

if __name__ == '__main__':
    ST = {n: stroke(s) for n, s in SEEDS.items()}
    S_ = {n: ORIENT[n](ST[n][0]) for n in SEEDS}
    V_ = {n.replace('sumi', 'vein'): ORIENT[n](ST[n][1]) for n in SEEDS}
    if '--preview' in sys.argv:
        out = sys.argv[sys.argv.index('--preview') + 1]
        rows = [255 - ST[n][0] for n in SEEDS]
        pad = np.full((24, L), 255, np.uint8)
        Image.fromarray(np.vstack(sum(([r, pad] for r in rows), [])), 'L').save(out)
    print('body{' + ';'.join('%s:%s' % (n, png_url(np.ascontiguousarray(a))) for n, a in S_.items()) + ';'
          + ';'.join('%s:%s' % (n, png_url(np.ascontiguousarray(a), False)) for n, a in V_.items()) + '}')
