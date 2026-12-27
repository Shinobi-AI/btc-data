"""21.12.2026: робот озвучки, шаг 3 — склеить главу в mp3, записать book/voice/<глава>.mp3 и index.json.
27.12 (258): склейка ПО АБЗАЦАМ из кэша VCACHE (<ключ абзаца>.flac): новые абзацы из /tmp/vparts кладутся в кэш, остальные — уже там.
Пауза после абзаца — здесь (0,75 с после заголовка, 0,45 после текста), в начале — 0,6 с тишины (айфон успевает «разбудить» звук).
Затравка кэша: у главы, чей голос уже совпадает с текстом, абзацы нарезаются из её mp3 по меткам времени (tl) — тогда следующая
правка в ней озвучит только изменённый абзац. Глава попадает в index.json, только если все её абзацы есть; иначе остаётся прежняя.
В конце кэш чистится от абзацев, которых в книге больше нет. Аудио читает и пишет ffmpeg (24 кГц, моно)."""
import json, os, glob, shutil, subprocess
import numpy as np
import voice_plan, voice_text as V
try:
    import imageio_ffmpeg; FF = shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe()   # 22.12: ffmpeg без apt-get
except Exception:
    FF = shutil.which('ffmpeg') or 'ffmpeg'
SR = 24000; LEAD = 0.6; GAP_H = 0.75; GAP_T = 0.45
VD = os.path.join(os.path.dirname(__file__), '..', 'book', 'voice')
VC = voice_plan.VCACHE; os.makedirs(VC, exist_ok=True)
PARTS = os.environ.get('VPARTS', '/tmp/vparts')
def rd(path):
    r = subprocess.run([FF, '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], check=True, capture_output=True)
    return np.frombuffer(r.stdout, np.float32)
TGT = 10 ** (-20 / 20)                          # уровень речи абзаца в кэше: −20 дБ (по звучащим кускам, без пауз)
def norm(a):
    """27.12 (258): один уровень громкости у всех абзацев — и у нарезанных из готового mp3, и у свежих из модели,
    иначе на склейке слышен скачок громкости"""
    if len(a) < SR // 10: return a
    f = a[:len(a) // 480 * 480].reshape(-1, 480); r = np.sqrt((f ** 2).mean(1) + 1e-12)
    act = r[r > r.max() * 0.1]
    if not len(act): return a
    g = TGT / np.sqrt((act ** 2).mean()); g = min(g, 0.97 / (np.abs(a).max() + 1e-9))
    return (a * g).astype(np.float32)
def wr_flac(a, path):
    a = norm(a)
    subprocess.run([FF, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'flac', path], input=a.astype(np.float32).tobytes(), check=True)
def gap(i, t): return GAP_H if V.head_item(i, t) else GAP_T
C, J = voice_plan.plan(os.environ.get('VOICE_FORCE', ''))
try: IX = json.load(open(os.path.join(VD, 'index.json'), encoding='utf-8'))
except Exception: IX = {}
# 1) новые абзацы — в кэш
new = 0
for w in glob.glob(os.path.join(PARTS, '*.wav')):
    k = os.path.basename(w)[:-4]; wr_flac(rd(w), os.path.join(VC, k + '.flac')); new += 1
print('новых абзацев в кэш:', new)
have = voice_plan.cached()
# 2) затравка: главы, чей голос совпадает с текстом, нарезаются из mp3 по tl
seeded = 0
for c in C:
    e = IX.get(c['key'], {}); mp3 = os.path.join(VD, c['file'] + '.mp3')
    if e.get('h') != c['hash'] or not e.get('tl') or not os.path.exists(mp3): continue
    miss = [i for i, t in enumerate(c['items']) if V.item_key(t) not in have]
    if not miss: continue
    a = rd(mp3); tl = dict((int(i), float(t)) for i, t in e['tl']); n = len(c['items'])
    if sorted(tl) != list(range(n)): print('затравка пропущена (метки не совпали):', c['file']); continue
    for i in miss:
        s = tl[i]; end = (tl[i + 1] if i + 1 < n else min(len(a) / SR, float(e.get('d') or 1e9))) - gap(i, c['items'][i])   # конец mp3 — с хвостом кодека
        seg = a[int(s * SR):max(int(s * SR) + 1, int(end * SR))]
        wr_flac(seg, os.path.join(VC, V.item_key(c['items'][i]) + '.flac')); seeded += 1
    have = voice_plan.cached()
print('затравка из готовых глав, абзацев:', seeded)
# 3) склейка изменённых глав
done = []
for c in C:
    if not c.get('need'): continue
    keys = [V.item_key(t) for t in c['items']]
    if not all(k in have for k in keys): print('не все абзацы:', c['file'], sum(k not in have for k in keys), 'нет'); continue
    pcs = [np.zeros(int(SR * LEAD), np.float32)]; tl = []; T = LEAD
    for i, (t, k) in enumerate(zip(c['items'], keys)):
        w = rd(os.path.join(VC, k + '.flac')); g = np.zeros(int(SR * gap(i, t)), np.float32)
        tl.append([i, round(T, 2)]); pcs += [w, g]; T += (len(w) + len(g)) / SR
    a = np.concatenate(pcs); out = os.path.join(VD, c['file'] + '.mp3')
    subprocess.run([FF, '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ac', '1', '-af', 'loudnorm=I=-18:TP=-1.5',
                    '-b:a', '56k', out], input=a.tobytes(), check=True)
    IX[c['key']] = {'h': c['hash'], 'f': 'book/voice/' + c['file'] + '.mp3', 'd': round(T, 1), 'tl': tl}; done.append(c['key'])
    print('глава', c['file'], f'{T/60:.1f} мин', os.path.getsize(out) // 1024, 'КБ')
json.dump(IX, open(os.path.join(VD, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
# 22.12: что озвучено в этом запуске — для voice_apply.py (запись поверх свежего main)
json.dump({k: dict(IX[k], file=next(c['file'] for c in C if c['key'] == k)) for k in done},
          open('/tmp/vupd.json', 'w', encoding='utf-8'), ensure_ascii=False)
# 4) чистка кэша: только абзацы, которые есть в книге сейчас
live = {V.item_key(t) for c in C for t in c['items']}; gone = 0
for f in os.listdir(VC):
    if f.endswith('.flac') and f[:-5] not in live: os.remove(os.path.join(VC, f)); gone += 1
print('кэш: абзацев', len(voice_plan.cached()), '· убрано устаревших', gone)
