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
N = int(sys.argv[1]); VD = sys.argv[2]; OUT = sys.argv[3]; ONLY = '--frames' in sys.argv; AUD = '--audio' in sys.argv      # --audio: картинка готового OUT не трогается, меняется только звук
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
D = [len(v) / SR for v in VO]; # 15:36 Shinobi_Di: «меня быстрее скипнут… переделай» — цитата с первого кадра, клик по сайту потом и быстро, паузы короче
SA = []; t = .1; L_ = len(LN)
for i, d in enumerate(D): SA.append(t); t += d + (.45 if i == 0 else .22 if i < L_ else .4 if i == L_ else 0)
TB = 0; WD = D[0]; HK = SA[1] - .3; ST = SA[1:]; D = D[1:]; END = ST[-1] - .3; TOT = t + .7
HN = min(.95, D[0] * .5)                                     # сколько на экране главная страница с нажатием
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
            if s.get('img'): a_ = np.array(Image.open(f'{HERE}/../../{s["img"]}').convert('RGB')); R.append((cv2.resize(a_, (980, a_.shape[0] * 980 // a_.shape[1]), interpolation=cv2.INTER_CUBIC), None)); continue      # готовая картинка из репозитория, прокручивается y0→y1 (доли)
            g.evaluate(f"setTab('{s['tab']}')"); g.wait_for_timeout(1500)
            if s.get('js'): g.evaluate(s['js']); g.wait_for_timeout(900)
            r = g.evaluate(FIND, [s, True]); assert r, f'сцена {i}: не нашёл {s}'
            g.wait_for_timeout(700); r = g.evaluate(FIND, [s, False]); f = f'{TMP}/s{i}.png'; g.screenshot(path=f)
            R.append((cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB), r))
        b.close()
    return R
SH = [] if AUD else shots()
def nav():
    """главная страница и настоящая кнопка, с которой начинается эта часть сайта"""
    lb = IT.get('go') or {'map': 'Карта', 'sim': 'Зеркало', 'mac': 'Макро', 'kai': 'Kairos'}.get(SC[0].get('tab'), 'Ещё')
    with sync_playwright() as p:
        b = p.chromium.launch(); c = b.new_context(viewport={'width': 390, 'height': 693}, device_scale_factor=W / 390); c.add_init_script("try{localStorage.setItem('tourSeen','1')}catch(e){}")
        g = c.new_page(); g.goto('http://localhost:8768/index.html', wait_until='domcontentloaded'); g.wait_for_timeout(3500)
        q = g.evaluate("t=>{const r=[...document.querySelectorAll('button')].filter(e=>e.offsetParent&&e.textContent.trim().endsWith(t))[0].getBoundingClientRect();return[r.x,r.y,r.width,r.height]}", lb); g.screenshot(path=f'{TMP}/n.png'); b.close()
    im = cv2.resize(cv2.cvtColor(cv2.imread(f'{TMP}/n.png'), cv2.COLOR_BGR2RGB), (W, H)); return im, [v * W / 390 for v in q]
NV = None if AUD else nav()
def tapfx(o, q, t, t0, box=1):
    """палец: кнопка подсвечена, круг расходится"""
    a = ease((t - t0 + .25) / .2)
    if a <= 0: return o
    l = o.copy(); x, y, w, h = q; box and cv2.rectangle(l, (int(x - 6), int(y - 6)), (int(x + w + 6), int(y + h + 6)), GOLD, 7, cv2.LINE_AA); C = (int(x + w / 2), int(y + h / 2)); g = max(0., (t - t0) / .35)
    cv2.circle(l, C, int(46 - 10 * min(1, max(0, 1 - abs(t - t0) / .12))), (255, 255, 255), -1, cv2.LINE_AA)
    o = cv2.addWeighted(l, .8 * a, o, 1 - .8 * a, 0)
    if 0 < g < 1: l = o.copy(); cv2.circle(l, C, int(50 + 130 * g), (255, 255, 255), 9, cv2.LINE_AA); o = cv2.addWeighted(l, 1 - g, o, g, 0)
    return o
def navf(t):
    """t — время от появления главной; лёгкий наезд к кнопке"""
    im, q = NV; o = tapfx(im, q, t, .42); z = 1 + .10 * ease(t / .9); cx, cy = q[0] + q[2] / 2, q[1] + q[3] / 2
    return cv2.warpAffine(o, np.float32([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]]), (W, H)).astype(np.float32)
# ── настоящий свиток со вкладки «Книга» (15:36 Shinobi_Di: «у нас же свиток свой разворачивается, ничего дорисовывать не нужно… акцент на цитате») ──
# Страница снимается в замедлении KS раз: свои часы у скриптов и тот же темп у CSS. Слова цитаты подсвечиваются маркером вслед за голосом.
KS, SP, V0, SLD = 16, 1.5, .12, .38
def check_quote():
    w = IT['wis'].rstrip('.'); assert any(l.startswith('[строка]') and w in l for l in open(f'{HERE}/../../book/kodeks.md', encoding='utf-8')), 'мудрости нет в книге дословно'
def film():
    check_quote(); js = """(()=>{window.__k=1;const P=performance.now.bind(performance),D=Date.now,R=requestAnimationFrame.bind(window),ST=setTimeout.bind(window);let b=P(),v=P(),d0=D();
 const now=()=>{const p=P();v+=(p-b)/window.__k;b=p;return v};performance.now=now;Date.now=()=>d0+now();window.requestAnimationFrame=f=>R(()=>f(now()));window.setTimeout=(f,ms,...a)=>ST(f,(ms||0)*window.__k,...a);window.__now=now})()"""
    with sync_playwright() as p:
        b = p.chromium.launch(); c = b.new_context(viewport={'width': 360, 'height': 640}, device_scale_factor=4); c.add_init_script("try{localStorage.setItem('tourSeen','1')}catch(e){}"); c.add_init_script(js)
        g = c.new_page(); g.goto('http://localhost:8768/index.html', wait_until='domcontentloaded'); g.wait_for_timeout(3000); g.evaluate("setTab('book')"); g.wait_for_timeout(3000)
        g.add_style_tag(content='canvas[id*=sak],canvas[id*=pet]{visibility:hidden!important}#bookBox .sc-body>canvas,#bookBox .sc-body>.scFx{display:none!important}#bookBox .vF .sc-body>*:not(canvas):not(.scFx){opacity:1!important;visibility:visible!important;color-adjust:exact}#bookBox .sc-body>p.bkep.qE{font-size:27px!important;line-height:1.34!important;margin:6px auto 22px!important}#bookBox .qE span{border-radius:5px;padding:0 1px;background:linear-gradient(#ffcf4a,#ffcf4a) no-repeat 0 60%/0% 78%;transition:background-size .2s ease-out}#bookBox .qE span.on{background-size:100% 78%}')
        i = g.evaluate("""w=>{const L=[...document.querySelectorAll('#bookBox .scroll.bkch')],e=L.map(x=>x.querySelector('.bkep')).find(x=>x&&x.textContent.includes(w)),sc=e.closest('.scroll');window.__sc=sc;window.__q=e;e.classList.add('qE');sc.classList.add('vF');e.innerHTML=e.textContent.trim().split(' ').map(x=>'<span>'+x+'</span>').join(' ');
          let n=document.getElementById('bnMore');while(n&&getComputedStyle(n).position!='sticky'&&getComputedStyle(n).position!='fixed')n=n.parentElement;if(n)n.style.visibility='hidden';sc.scrollIntoView({block:'start'});scrollBy(0,-46);return 1}""", IT['wis'].rstrip('.')); g.wait_for_timeout(1500)
        W_ = IT['wis'].split(); tot = sum(len(x) + 1.5 for x in W_); at = []; a = SA[0]
        for x in W_: at.append(V0 + SP * a); a += WD * (len(x) + 1.5) / tot
        z = c.new_cdp_session(g); z.send('Animation.enable'); z.send('Animation.setPlaybackRate', {'playbackRate': 1 / KS}); g.evaluate(f'window.__now();window.__k={KS};window.__now()')
        t0 = g.evaluate('__now()'); g.evaluate("at=>{bkToggle(window.__sc,true);[...window.__q.children].forEach((e,i)=>setTimeout(()=>e.classList.add('on'),at[i]*1000))}", at); F = []; end = max(at[-1] + .45, 2.0)
        while True:
            a = g.evaluate('__now()') - t0; im = g.screenshot(type='jpeg', quality=93); q = g.evaluate('__now()') - t0; F.append(((a + q) / 2000, im))
            if q / 1000 > end: break
        R = g.evaluate("()=>{const r=window.__q.getBoundingClientRect(),s=[...window.__q.children].map(e=>e.getBoundingClientRect());return[Math.min(...s.map(x=>x.x)),r.y,Math.max(...s.map(x=>x.right)),r.bottom]}"); b.close()
    return F, [v * 4 for v in R]
FLM, QR = ([(1, b'')], [0, 0, 1, 1]) if AUD else film(); print('снято кадров', len(FLM), 'шаг', round(FLM[-1][0] / len(FLM) * 1000 / SP), 'мс')
FT = np.array([x[0] for x in FLM]); DEC = {}
def still(k):
    if k not in DEC:
        if len(DEC) > 4: DEC.pop(next(iter(DEC)))
        DEC[k] = cv2.cvtColor(cv2.imdecode(np.frombuffer(FLM[k][1], np.uint8), 1), cv2.COLOR_BGR2RGB)
    return DEC[k]
def artf(t):
    v = V0 + SP * t; k = int(np.searchsorted(FT, v)); k = min(max(k, 0), len(FT) - 1); im = still(k)
    e = ease(t / .9); z1 = min(1010 / (QR[2] - QR[0]), 1.05); z0 = W / (360 * 4); z = z0 + (z1 - z0) * e + .012 * t; cx = 720 + ((QR[0] + QR[2]) / 2 - 720) * e; qy = (QR[1] + QR[3]) / 2; ty = H / 2 + (800 - H / 2) * e; cy = 1280 + (qy - 1280) * e
    o = cv2.warpAffine(im, np.float32([[z, 0, W / 2 - cx * z], [0, z, ty - cy * z]]), (W, H), flags=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    h_ = (QR[3] - QR[1]) * z / 2; d_ = np.clip((np.abs(np.arange(H) - ty) - h_ - 40) / 230, 0, 1)[:, None, None]; return o * (1 - .62 * d_ * ease((t - .35) / .5))      # всё, кроме цитаты, уходит в тень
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
def capp(s):                                                 # титр подводки — на тёмной плашке, под ним экран сайта
    c, m = capl(s); ys = np.where(m.max(1) > 0)[0]; xs = np.where(m.max(0) > 0)[0]
    P_ = layer(lambda d: d.rounded_rectangle((xs[0] - 40, ys[0] - 30, xs[-1] + 40, ys[-1] + 30), 34, fill=(10, 9, 12, 225), outline=GOLD + (150,), width=3)); q = P_[1] * (1 - m) + m; return (P_[0] * P_[1] * (1 - m) + c * m) / np.maximum(q, 1e-4), q
CP = []
for i, s in enumerate(LN):
    C = chunks(s); tot = sum(len(c) + 6 for c in C); a = ST[i]
    for c in C: e = a + D[i] * (len(c) + 6) / tot; CP.append((a, e + (.2 if c is C[-1] else 0), capl(c), capp(c))); a = e
TAG = layer(lambda d: ctext(d, 'написано в книге  →  сделано на сайте', 118, font(FM, 40), (178, 150, 96, 255)))
def endl(d):
    d.text((W / 2, 560), '忍', font=ImageFont.truetype(FJ, 300), fill=(178, 40, 34, 255), anchor='mm')
    ctext(d, 'Shinobi_Di', 860, font(FB, 104), PAP + (255,)); ctext(d, 'Сначала дисциплина,', 990, font(FM, 58), GOLD + (255,)); ctext(d, 'потом результат', 1062, font(FM, 58), GOLD + (255,))
    d.rounded_rectangle((250, 1180, 830, 1300), 60, fill=GOLD + (255,)); ctext(d, 'Сайт в профиле', 1240, font(FB, 58), INK_ + (255,)); ctext(d, 'учебный проект, не финансовый совет', 1400, font(FM, 38), (165, 165, 172, 255))
EL = layer(endl)
def wave(o, s, t, on):
    """wave:1 — золотая звуковая волна внизу окна: сейчас звучит голос"""
    if not s.get('wave') or not on: return o
    o[WS - 190:] = (o[WS - 190:] * np.linspace(1, .12, 190)[:, None, None]).astype(o.dtype)
    for k in range(25):
        h_ = int(12 + 62 * abs(math.sin(t * 7 + k * .9) * math.cos(t * 3.1 + k * .47)) * (1 - abs(k - 12) / 15)); x_ = 490 + (k - 12) * 26; cv2.line(o, (x_, WS - 84 - h_), (x_, WS - 84 + h_), GOLD, 12, cv2.LINE_AA)
    return o
def window(i, t, dur):
    s = SC[i]
    if s.get('img'):
        im = SH[i][0]; m_ = im.shape[0] - WS; y = int(m_ * (s['y0'] + (s['y1'] - s['y0']) * ease((t - .5) / max(.5, dur - 1.3)))); o = im[y:y + WS].copy()
        if s.get('tapxy') and y > m_ * s['y1'] - 4: X_, Y_ = s['tapxy']; o = tapfx(o, (X_ - 40, Y_ - y - 40, 80, 80), t, dur - .75, 0)      # палец жмёт «Play»
        return wave(o, s, t, t > dur * .72).astype(np.float32)
    im, (x, y, w, h) = SH[i]; k = ease(t / 1.1); z1 = s.get('zoom', max(1., min(1.7, 330 / max(w, 60), 300 / max(h, 60)))); z = 1 + (z1 - 1) * k + .03 * t / dur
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
    return wave(o, s, t, t > 1.7).astype(np.float32)
CUT = [HK] + [ST[i] - .22 for i in range(1, len(LN))] + [END]
def frame(t):
    fr = BG.copy()
    if t < HK: return np.clip(artf(t), 0, 255).astype(np.uint8)
    if t < END + .35:
        i = max([j for j in range(len(LN)) if CUT[j] <= t] or [0]); i = min(i, len(LN) - 1); tl = t - CUT[i]; du = CUT[i + 1] - CUT[i]; o = window(i, tl, du)
        if i and tl < .16: o = window(i - 1, CUT[i] - CUT[i - 1] + tl, CUT[i] - CUT[i - 1]) * (1 - tl / .16) + o * tl / .16
        fr[WY:WY + WS, WX:WX + WS] = fr[WY:WY + WS, WX:WX + WS] * (1 - WM) + o * WM; fr = over(fr, FRM)
        if TS[i]: fr = over(fr, TS[i], ease((tl - .75) / .18))
        fr = over(over(fr, HOOK), TAG)
        hn = HK + .12 + HN                                   # сначала главная во весь экран, потом окно
        if t < hn + .14:
            k = ease((t - hn) / .14); fr = navf(t - HK - .12) * (1 - k) + fr * k
        for a, b, L, LP in CP:
            if a <= t < b: fr = over(fr, LP if t < hn + .07 else L, ease((t - a + .08) / .12))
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
    def paper(k, rms, d):
        """настоящий шорох со вкладки «Книга» (book/snd), тихо под голосом: 01.01 16:07 Shinobi_Di — «очень громко шумит звук бумаги»"""
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{HERE}/../../book/snd/{k}.mp3', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout; x = np.frombuffer(raw, np.float32)[:int(d * SR)].copy(); u = np.arange(len(x)) / SR
        x = sos(x, 5200, 'low'); x *= np.clip(u / .06, 0, 1) * np.clip((len(x) / SR - u) / .35, 0, 1); return x * rms / np.sqrt((x ** 2).mean())
    def koto(f, d=2.0): u = np.arange(int(d * SR)) / SR; return sum(np.sin(2 * np.pi * f * k * u) * np.exp(-u * (2.4 + 1.8 * k)) / k for k in (1, 2, 3, 4)) * np.clip(u / .003, 0, 1)
    def tick(): u = np.arange(int(.12 * SR)) / SR; return (np.sin(2 * np.pi * 900 * u) + .6 * np.sin(2 * np.pi * 1500 * u)) * np.exp(-u * 60)
    add(boom(), 0, .1); add(paper('paper_open', .009, 1.15), 0, 1 / .55); add(koto(293.7), 0, .07); add(koto(440), .12, .06); add(koto(587.3), .24, .06)
    add(paper('paper_close', .006, .6), HK - .04, 1 / .55); add(tick(), HK + .12 + .42, .34); add(boom(), HK + .12 + HN, .22)
    return o
def audio(path):
    n = int(TOT * SR); v = np.zeros(n)
    # 01.01.2027: голос стоял по меткам сцен (ST), а не фраз (SA) — фразы наложились, Shinobi_Di услышал «двойную озвучку»
    assert len(VO) == len(SA) and all(SA[k] + len(VO[k]) / SR < SA[k + 1] for k in range(len(SA) - 1)) and SA[-1] + len(VO[-1]) / SR < TOT, 'фразы накладываются'
    for x, a in zip(VO, SA): i = int(a * SR); v[i:i + len(x)] += x[:n - i]
    env = np.clip(np.convolve(np.abs(v), np.ones(9600) / 9600, 'same') / .04, 0, 1); m = music(); m *= .055 / np.sqrt((m ** 2).mean()); u = np.arange(n) / SR
    y = (v + m * (1 - .5 * env) + fx(n) * .55) * np.clip(u / .004, 0, 1) * np.clip((TOT - u) / .9, 0, 1); y *= .92 / np.abs(y).max(); wf.write(path, SR, (y * 32767).astype(np.int16))
if ONLY:
    ts = [0, .3, .8, SA[0] + WD * .6, HK - .05, HK + SLD / 2, HK + .12 + .5] + [CUT[i + 1] - .5 for i in range(len(LN)) if CUT[i + 1] - CUT[i] > .6] + [TOT - 1.2]; S = np.concatenate([cv2.resize(frame(t), (270, 480), interpolation=cv2.INTER_AREA) for t in ts], 1); Image.fromarray(S).save(OUT + '.png'); print('кадры', [round(t, 1) for t in ts], 'длина', round(TOT, 1)); sys.exit()
audio(f'{TMP}/a.wav')
if AUD:
    t_ = f'{TMP}/o.mp4'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', OUT, '-i', f'{TMP}/a.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', '48000', '-movflags', '+faststart', '-shortest', t_], check=True); os.replace(t_, OUT) if os.stat(TMP).st_dev == os.stat(os.path.dirname(os.path.abspath(OUT))).st_dev else __import__('shutil').move(t_, OUT)
else:
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', f'{TMP}/a.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', '48000', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    for k in range(int(TOT * FPS)): ff.stdin.write(frame(k / FPS).tobytes())
    ff.stdin.close(); assert ff.wait() == 0
 
# проверка готового файла: каждая фраза слышна ровно один раз и на своём месте
def envl(x): k = SR // 50; x = np.abs(x[:len(x) // k * k]).reshape(-1, k).mean(1); return x
def heard():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', OUT, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout; y = np.frombuffer(raw, np.float32); F_ = np.fft.rfft; bad = []
    m = len(y)
    for j, x in enumerate(VO):
        L = 2 ** int(np.ceil(np.log2(m + len(x)))); c = np.fft.irfft(F_(y, L) * np.conj(F_(x, L)), L)[:m]; p = int(np.argmax(np.abs(c))) / SR
        if abs(p - SA[j]) > .06: bad.append((j, round(SA[j], 2), round(p, 2)))
    return bad
b_ = heard(); assert not b_, f'фраза не на месте (номер, ждали, нашли): {b_}'
print('готово, голос на месте', OUT, round(TOT, 1), 'с')
