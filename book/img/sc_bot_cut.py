"""25.12.2026 (185) — нижний валик без полупрозрачного края (Shinobi_Di: «буквы должны под рулоном исчезать, полупрозрачное убрать»).
Из исходника sc_bot_src.webp: всё выше строки CUT (плоская бумага с растушёвкой) становится прозрачным, кроме печати;
край — 2 строки сглаживания. Печать (красный воск) сохраняется целиком. Запуск: python3 book/img/sc_bot_cut.py"""
import os
import numpy as np
from PIL import Image, ImageFilter
H0 = os.path.dirname(os.path.abspath(__file__))
CUT = 50
im = Image.open(os.path.join(H0, 'sc_bot_src.webp')).convert('RGBA')
a = np.array(im).astype(np.int32)
r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
seal = (r > 70) & (r > g * 1.45) & (r > b * 1.45)
# только сама печать: связная область вокруг её центра (пятна на бумаге тоже красноватые — их не берём)
from scipy import ndimage
lab, n = ndimage.label(seal)
cy, cx = 90, 300
ids = set(lab[cy - 30:cy + 30, cx - 30:cx + 30].ravel()) - {0}
seal = np.isin(lab, list(ids))
seal = ndimage.binary_fill_holes(seal)
seal = np.array(Image.fromarray((seal * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.2))) / 255.0
H = a.shape[0]
keep = np.zeros(H); keep[CUT:] = 1; keep[CUT - 2:CUT] = [0.35, 0.75]
k = np.maximum(keep[:, None], seal)
k[CUT:, :] = 1
a[..., 3] = (al * k).astype(np.int32)
Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(os.path.join(H0, 'sc_bot.webp'), 'WEBP', quality=88, method=6)
print('sc_bot.webp: срез на строке', CUT, 'из', H)
