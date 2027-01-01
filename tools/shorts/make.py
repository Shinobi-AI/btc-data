# 31.12.2026 · станок коротких роликов для ТикТока. Запуск: python3 tools/shorts/make.py <n> <папка с голосом> <выход.mp4> [--frames]
# Папка голоса: <dir>/<n>/es_00.wav… и <dir>/0/es_00.wav (концовка) — ветка shorts, собирает shorts_voice.yml.
# Сцены сайта снимаются с локального http.server (порт 8768) из корня репозитория. Музыка — своя, из кода. Данные и правила робота не трогаем.
import sys, os, json, math, subprocess, tempfile
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright
import scipy.io.wavfile as wf
from scipy.signal import butter, sosfilt, resample_poly
HERE = os.path.dirname(os.path.abspath(__file__)); W, H, FPS, SR = 1080, 1920, 30, 48000
N = int(sys.argv[1]); VD = sys.argv[2]; OUT = sys.argv[3]; ONLY = '--frames' in sys.argv
P = json.load(open(f'{HERE}/plan.json', encoding='utf-8')); IT = next(x for x in P['items'] if x['n'] == N)
LN = IT['lines']; SC = IT['shots']; assert LN and len(LN) == len(SC), 'на каждую фразу нужна сцена'
TMP = tempfile.mkdtemp(); GOLD, INK_, PAP = (240, 185, 60), (13, 13, 17), (240, 234, 222)
FB = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'; FM = '/usr/share/fonts/opentype/inter/Inter-Medium.otf'; FJ = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc'
font = lambda p, s: ImageFont.truetype(p, s)
ease = lambda x: (lambda v: v * v * (3 - 2 * v))(max(0., min(1., x)))
# ── голос: обрезаем тишину по краям, выравниваем громкость ──
def voice(f):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).copy(); k = np.where(np.abs(x) > .012)[0]; x = np.concatenate([x[max(0, k[0] - 2400):k[-1] + 4800], np.zeros(2400, np.float32)])
    e = min(len(x) - 2400, 99999999); x[e - 1440:e] *= np.linspace(1, 0, 1440, dtype=np.float32)     # мягкий край, без щелчка
    return x * (.09 / np.sqrt((x[np.abs(x) > .01] ** 2).mean()))
# порядок с 01.01.2027 (Shinobi_Di): мудрость на свитке → знакомство с сайтом → «сайт в профиле»
VO = [voice(f'{VD}/{100 + N}/es_00.wav')] + [voice(f'{VD}/{N}/es_{i:02d}.wav') for i in range(len(LN))] + [voice(f'{VD}/0/es_00.wav')]
D = [len(v) / SR for v in VO]; SA = []; t = .3
for i, d in enumerate(D): SA.append(t); t += d + (.95 if i == 0 else .45 if i < len(LN) else .75 if i == len(LN) else 0)
WD = D[0]; HK = SA[1] - .5; ST = SA[1:]; D = D[1:]; END = ST[-1] - .45; TOT = t + 1.5      # HK — свиток уходит вверх, снизу выезжает сайт
# ── снимки сайта ──
VW, VH, SF = 390, 1100, 3
# mark — рамка ровно по словам; text — по элементу с этими словами (css сужает, up — на сколько родителей выше)
FIND = '''([s,go])=>{const vis=x=>x.offsetParent&&!['SCRIPT','STYLE'].includes(x.tagName);let q;
  if(s.mark){const w=document.createTreeWalker(document.body,4);let n;while(n=w.nextNode()){const k=n.data.indexOf(s.mark);if(k>=0&&vis(n.parentElement)){const r=document.createRange();r.setStart(n,k);r.setEnd(n,k+s.mark.length);
     if(go)scrollBy(0,r.getBoundingClientRect().y-innerHeight/2);q=r.getBoundingClientRect();if(q.width)return[q.x,q.y,q.width,q.height]}}return null}
  const a=[...document.querySelectorAll(s.css||'body *')].filter(x=>vis(x)&&(!s.text||x.textContent.includes(s.text)));let e=s.css?a[0]:a[a.length-1];if(!e)return null;
  for(let k=0;k<(s.up||0);k++)e=e.parentElement;if(go)e.scrollIntoView({block:'center'});q=e.getBoundingClientRect();return[q.x,q.y,q.width,q.height]}'''
def shots():
    R = []
    with sync_playwright() as p:
        b = p.chromium.launch(); c = b.new_context(viewport={'width': VW, 'height': VH}, device_scale_factor=SF)
        c.add_init_script("try{localStorage.setItem('tourSeen','1')}catch(e){}"); g = c.new_page(); g.on('dialog', lambda d: d.accept())
        nv = subprocess.run(['git', '-C', HERE, 'show', 'origin/news-voice:news.json'], capture_output=True, text=True).stdout
        if nv: c.route('**/news-voice/news.json*', lambda r: r.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=nv))
        g.goto('http://localhost:8768/index.html', wait_until='domcontentloaded'); g.wait_for_timeout(3000)
        g.add_style_tag(content='canvas[id*=sak],canvas[id*=pet]{visibility:hidden!important}')
        for i, s in enumerate(SC):
            g.evaluate(f"setTab('{s['tab']}')"); g.wait_for_timeout(1500)
            if s.get('js'): g.evaluate(s['js']); g.wait_for_timeout(900)
            r = g.evaluate(FIND, [s, True]); assert r, f'сцена {i}: не нашёл {s}'
            g.wait_for_timeout(700); r = g.evaluate(FIND, [s, False]); f = f'{TMP}/s{i}.png'; g.screenshot(path=f)
            R.append((cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB), r))
        b.close()
    return R
SH = shots()
# ── свиток с мудростью (tools/shorts/hooks.html → S.scroll): разворачивается с нулевого кадра ──
def wl(w, m=15):
    """строки на свитке: ровные по длине, без предлога или тире на краю"""
    from itertools import combinations
    R = []
    for q in w.replace('. ', '.|').split('|'):
        w_ = q.split(); best = None
        for k in range(1, len(w_) + 1):
            for c in combinations(range(1, len(w_)), k - 1):
                e = [0, *c, len(w_)]; L = [' '.join(w_[i:j]) for i, j in zip(e, e[1:])]; mx = max(map(len, L))
                bad = sum(4 for x in L[:-1] if len(x.split()[-1]) < 3 and not x.endswith('—')) + sum(6 for x in L[1:] if x.startswith('—')) + max(0, mx - m) * 5 + mx - min(map(len, L)) + k * 5
                if best is None or bad < best[0]: best = (bad, L)
        R.append(best[1])
    return R
SLD = .55
def art():
    A = {}; q = wl(IT['wis']); k0 = len(' '.join(q[0])) / max(1, len(IT['wis'])); o = {'art': IT['art'], 'wl': q, 't2': .3 + WD * k0 - .1, 'hook': IT['hook']}; n = int(math.ceil((HK + SLD) * FPS)) + 1
    want = range(n) if not ONLY else sorted({0, int(HK * .5 * FPS), int((HK - .1) * FPS), int((HK + SLD / 2) * FPS)})
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_page(viewport={'width': W, 'height': H}); g.goto('file://' + HERE + '/hooks.html'); g.wait_for_timeout(500)
        for k in want: g.evaluate('([t,o])=>draw("scroll",t,o)', [k / FPS, o]); A[k] = g.screenshot(type='jpeg', quality=95)
        b.close()
    return A
ART = art()
def artf(t):
    k = int(t * FPS); k = k if k in ART else min(ART, key=lambda q: abs(q - k)); return cv2.cvtColor(cv2.imdecode(np.frombuffer(ART[k], np.uint8), 1), cv2.COLOR_BGR2RGB).astype(np.float32)
def slide(fr, t):
    """свиток прокручивается дальше: мудрость уходит вверх, следом идёт сайт"""
    d = int(ease((t - HK) / SLD) * H); a = artf(t); out_ = np.empty_like(fr)
    if d < H: out_[:H - d] = a[d:]
    if d > 0: out_[H - d:] = fr[:d]
    y = H - d
    if 0 < y < H: m = np.clip(1 - np.abs(np.arange(H) - y) / 60, 0, 1)[:, None, None]; out_ = out_ * (1 - .75 * m)
    return out_
# ── слои ──
def layer(fn):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fn(ImageDraw.Draw(im)); a = np.array(im).astype(np.float32); return a[..., :3], a[..., 3:] / 255
def over(fr, L, a=1., dy=0):
    if a <= 0: return fr
    c, m = L
    if dy: c = np.roll(c, dy, 0); m = np.roll(m, dy, 0)
    m = m * a; return fr * (1 - m) + c * m
def fit(d, s, path, size, mx):
    while d.textlength(s, font=font(path, size)) > mx: size -= 2
    return font(path, size)
def ctext(d, s, y, f, col, stroke=0): d.text((W / 2, y), s, font=f, fill=col, anchor='mm', stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); rr = np.hypot((xx - W / 2) / W, (yy - 840) / H)
BG = np.array(INK_, np.float32) + (np.clip(1 - rr * 1.5, 0, 1)[..., None] ** 2) * np.array([34, 25, 14], np.float32)
HOOK = layer(lambda d: [ctext(d, s, 205 + 98 * k, fit(d, s, FB, 88, 960), PAP + (255,) if k == 0 else GOLD + (255,)) for k, s in enumerate(IT['hook'])])
WX, WY, WS = 50, 380, 980                                   # окно сайта
WM = np.array((lambda im: (ImageDraw.Draw(im).rounded_rectangle((0, 0, WS * 2 - 1, WS * 2 - 1), 72, fill=255), im)[1])(Image.new('L', (WS * 2, WS * 2))).resize((WS, WS), Image.LANCZOS)).astype(np.float32)[..., None] / 255
FRM = layer(lambda d: d.rounded_rectangle((WX - 3, WY - 3, WX + WS + 2, WY + WS + 2), 38, outline=GOLD + (190,), width=4))
def toast(s):
    def f(d):
        d.rounded_rectangle((130, 730, 950, 1010), 34, fill=(38, 39, 46, 250), outline=(239, 69, 74, 255), width=4)
        L = s.split('|'); [ctext(d, x, 870 + (k - (len(L) - 1) / 2) * 62, fit(d, x, FB, 48, 760), (255, 255, 255, 255)) for k, x in enumerate(L)]
    return layer(f)
TS = [toast(s['toast']) if s.get('toast') else None for s in SC]
def chunks(s):
    out = []
    for q in s.replace('?', '?|').replace('!', '!|').replace('.', '.|').split('|'):
        w = q.split()
        while w:                                            # не больше ~46 знаков на титр, две строки
            c = []
            while w and len(' '.join(c + [w[0]])) <= 46: c.append(w.pop(0))
            if w and len(w) == 1 and len(c) > 2: w.insert(0, c.pop())
            out.append(' '.join(c))
    return out
def capl(s):
    w = s.split(); L = [s]
    if len(s) > 23:
        k = min(range(1, len(w)), key=lambda i: abs(len(' '.join(w[:i])) - len(' '.join(w[i:]))) + (12 if len(w[i - 1]) < 3 and w[i - 1] != '—' or w[i] == '—' else 0)) if len(w) > 1 else 1; L = [' '.join(w[:k]), ' '.join(w[k:])]
    return layer(lambda d: [ctext(d, x, 1452 + (k - (len(L) - 1) / 2) * 72, fit(d, x, FB, 60, 960), (255, 255, 255, 255), 5) for k, x in enumerate(L) if x])
CP = []
for i, s in enumerate(LN):
    C = chunks(s); tot = sum(len(c) + 6 for c in C); a = ST[i]
    for c in C: e = a + D[i] * (len(c) + 6) / tot; CP.append((a, e + (.3 if c is C[-1] else 0), capl(c))); a = e
TAG = layer(lambda d: ctext(d, 'написано в книге  →  сделано на сайте', 118, font(FM, 40), (178, 150, 96, 255)))
def endl(d):
    d.text((W / 2, 560), '忍', font=ImageFont.truetype(FJ, 300), fill=(178, 40, 34, 255), anchor='mm')
    ctext(d, 'Shinobi_Di', 860, font(FB, 104), PAP + (255,)); ctext(d, 'Сначала дисциплина,', 990, font(FM, 58), GOLD + (255,)); ctext(d, 'потом результат', 1062, font(FM, 58), GOLD + (255,))
    d.rounded_rectangle((250, 1180, 830, 1300), 60, fill=GOLD + (255,)); ctext(d, 'Сайт в профиле', 1240, font(FB, 58), INK_ + (255,)); ctext(d, 'учебный проект, не финансовый совет', 1400, font(FM, 38), (165, 165, 172, 255))
EL = layer(endl)
def window(i, t, dur):
    im, (x, y, w, h) = SH[i]; s = SC[i]; k = ease(t / 1.1); z1 = s.get('zoom', max(1., min(1.7, 330 / max(w, 60), 300 / max(h, 60)))); z = 1 + (z1 - 1) * k + .03 * t / dur
    side = VW / z; cx = VW / 2 + (x + w / 2 - VW / 2) * k; cy = (y + h / 2) + (1 - k) * -90
    cx = VW / 2 if side > VW else min(max(cx, side / 2), VW - side / 2); cy = min(max(cy, side / 2), VH - side / 2); q = WS / (side * SF); X0, Y0 = cx - side / 2, cy - side / 2
    o = cv2.warpAffine(im, np.float32([[q, 0, -X0 * SF * q], [0, q, -Y0 * SF * q]]), (WS, WS), flags=cv2.INTER_AREA if q < 1 else cv2.INTER_CUBIC, borderValue=(17, 17, 22))
    if s.get('ring', 1):
        q0 = .25 if s.get('toast') else 1.0; a = ease((t - q0) / .3)       # с окном-отказом всё раньше: его надо успеть прочесть
        if a > 0:
            u = WS / side; p = 7; A = (int(max(6, (x - X0 - p) * u)), int(max(6, (y - Y0 - p) * u))); B = (int(min(WS - 7, (x + w - X0 + p) * u)), int(min(WS - 7, (y + h - Y0 + p) * u)))
            l = o.copy(); cv2.rectangle(l, A, B, GOLD, 7, cv2.LINE_AA); o = cv2.addWeighted(l, a, o, 1 - a, 0)
            if s.get('tap') and q0 + .1 < t < q0 + .8:
                l = o.copy(); g = (t - q0 - .1) / .7; cv2.circle(l, ((A[0] + B[0]) // 2, (A[1] + B[1]) // 2), int(30 + 90 * g), (255, 255, 255), 10, cv2.LINE_AA); o = cv2.addWeighted(l, 1 - g, o, g, 0)
    return o.astype(np.float32)
CUT = [HK] + [ST[i] - .22 for i in range(1, len(LN))] + [END]
def frame(t):
    fr = BG.copy()
    if t < HK: return np.clip(artf(t), 0, 255).astype(np.uint8)
    if t < END + .35:
        i = max([j for j in range(len(LN)) if CUT[j] <= t] or [0]); i = min(i, len(LN) - 1); tl = t - CUT[i]; du = CUT[i + 1] - CUT[i]; o = window(i, tl, du)
        if i and tl < .25: o = window(i - 1, CUT[i] - CUT[i - 1] + tl, CUT[i] - CUT[i - 1]) * (1 - tl / .25) + o * tl / .25
        fr[WY:WY + WS, WX:WX + WS] = fr[WY:WY + WS, WX:WX + WS] * (1 - WM) + o * WM; fr = over(fr, FRM)
        if TS[i]: fr = over(fr, TS[i], ease((tl - .75) / .18))
        fr = over(over(fr, HOOK), TAG)
        for a, b, L in CP:
            if a <= t < b: fr = over(fr, L, ease((t - a + .08) / .12))
    if t < HK + SLD: fr = slide(fr, t)
    if t > END:
        k = ease((t - END) / .35); fr = fr * (1 - k) + BG * k; fr = over(fr, EL, k)
    return np.clip(fr, 0, 255).astype(np.uint8)
# ── музыка: своя, спокойная, минор; тон и рисунок меняются от номера ──
def music():
    n = int(TOT * SR); o = np.zeros(n); R = np.random.default_rng(N); f = lambda m: 440 * 2 ** ((m - 69) / 12); lp = lambda x, c: sosfilt(butter(2, c, 'low', fs=SR, output='sos'), x)
    root = 38 + [0, 2, -2, 3, 5][N % 5]; CH = [[(0, 3, 7), (-4, 0, 3), (3, 7, 10), (-2, 2, 5)], [(0, 3, 7), (5, 8, 12), (-4, 0, 3), (-2, 2, 5)]][N % 2]; B = 60 / (84 + 4 * (N % 4))
    def add(x, a, g): i = int(a * SR); j = min(n, i + len(x)); o[i:j] += x[:max(0, j - i)] * g if j > i else 0
    for k in range(int(TOT / (4 * B)) + 1):
        c = CH[k % 4]; d = 4 * B + .6; u = np.arange(int(d * SR)) / SR; e = np.clip(u / .5, 0, 1) * np.clip((d - u) / .8, 0, 1)
        for m in c: add(lp(sum(((u * f(root + 12 + m) * 2 ** (q / 12)) % 1) * 2 - 1 for q in (-.05, .06)), 620) * e, k * 4 * B, .055)
        add(np.sin(2 * np.pi * f(root + c[0]) * u) * e, k * 4 * B, .13)
        for q in range(8):                                  # щипок — как кото
            m = root + 24 + c[(q * (2 + N % 2)) % 3] + (12 if q % 4 == 2 else 0); u2 = np.arange(int(.9 * SR)) / SR
            if R.random() < .8: add((np.sin(2 * np.pi * f(m) * u2) + .4 * np.sin(4 * np.pi * f(m) * u2)) * np.exp(-u2 * 6), (k * 4 + q / 2) * B, .075)
        for q, v in ((0, 1), (2.5, .5)):
            u3 = np.arange(int(.9 * SR)) / SR; add(np.sin(2 * np.pi * (50 * u3 + 1.7 * (1 - np.exp(-u3 * 22)))) * np.exp(-u3 * 5), (k * 4 + q) * B, .22 * v)
    return o
def fx(n):
    o = np.zeros(n); R = np.random.default_rng(3); sos = lambda x, c, b: sosfilt(butter(2, c, b, fs=SR, output='sos'), x)
    def add(x, a, g): i = max(0, int(a * SR)); j = min(n, i + len(x)); o[i:j] += x[:j - i] * g
    def boom(d=1.3): u = np.arange(int(d * SR)) / SR; return np.sin(2 * np.pi * (44 * u + 2.4 * (1 - np.exp(-u * 20)))) * np.exp(-u * 4)
    def paper(d): u = np.arange(int(d * SR)) / SR; g = np.interp(u, np.linspace(0, d, int(d * 46)), R.random(int(d * 46)) ** 2); return sos(R.normal(0, 1, len(u)), [1300, 7000], 'band') * (.25 + g) * np.sin(np.pi * np.clip(u / d, 0, 1)) ** .6
    def koto(f, d=2.0): u = np.arange(int(d * SR)) / SR; return sum(np.sin(2 * np.pi * f * k * u) * np.exp(-u * (2.4 + 1.8 * k)) / k for k in (1, 2, 3, 4)) * np.clip(u / .003, 0, 1)
    add(boom(), 0, .34); add(paper(.95), 0, .5); [add(koto(f), .05 + .11 * k, .13) for k, f in enumerate((293.7, 440, 587.3))]
    add(paper(SLD + .15), HK - .05, .55); add(boom(), HK + SLD - .12, .3); add(koto(440), HK + SLD - .12, .1)
    return o
def audio(path):
    n = int(TOT * SR); v = np.zeros(n)
    for x, a in zip(VO, ST): i = int(a * SR); v[i:i + len(x)] += x[:n - i]
    env = np.clip(np.convolve(np.abs(v), np.ones(9600) / 9600, 'same') / .04, 0, 1); m = music(); m *= .055 / np.sqrt((m ** 2).mean()); u = np.arange(n) / SR
    y = (v + m * (1 - .5 * env) + fx(n) * .55) * np.clip(u / .004, 0, 1) * np.clip((TOT - u) / .9, 0, 1); y *= .92 / np.abs(y).max(); wf.write(path, SR, (y * 32767).astype(np.int16))
if ONLY:
    ts = [0, HK * .5, HK - .1, HK + SLD / 2] + [CUT[i + 1] - .5 for i in range(len(LN)) if CUT[i + 1] - CUT[i] > .6] + [TOT - 1.2]; S = np.concatenate([cv2.resize(frame(t), (270, 480), interpolation=cv2.INTER_AREA) for t in ts], 1); Image.fromarray(S).save(OUT + '.png'); print('кадры', [round(t, 1) for t in ts], 'длина', round(TOT, 1)); sys.exit()
audio(f'{TMP}/a.wav')
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', f'{TMP}/a.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', '48000', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
for k in range(int(TOT * FPS)): ff.stdin.write(frame(k / FPS).tobytes())
ff.stdin.close(); assert ff.wait() == 0; print('готово', OUT, round(TOT, 1), 'с')
