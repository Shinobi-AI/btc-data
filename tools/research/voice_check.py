# 21.12.2026: проверка голоса Kairos «на слух»: распознаём каждый абзац mp3 (faster-whisper, MIT) и сверяем с текстом.
# Похожесть < 0,75 — абзац в список подозрительных (пропуск, бормотание, лишние слова). Итог — data/research/voice_check.json.
import json, os, re, subprocess, sys, difflib
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'faster-whisper', 'soundfile', 'num2words'], check=True)
sys.path.insert(0, 'build')
from faster_whisper import WhisperModel
import numpy as np, soundfile as sf
def decode_audio(fp, sampling_rate=16000):            # mp3 читает libsndfile; ffmpeg и PyAV на сервере не нужны
    w, sr = sf.read(fp, dtype='float32')
    if w.ndim > 1: w = w.mean(1)
    n = int(len(w) * sampling_rate / sr)
    return np.interp(np.linspace(0, len(w) - 1, n), np.arange(len(w)), w).astype(np.float32)
from num2words import num2words
import voice_plan, voice_text as V
C, _ = voice_plan.plan()
IX = json.load(open('book/voice/index.json', encoding='utf-8'))
wm = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=os.cpu_count() or 4)
norm = lambda s: re.sub(r'[^а-яё ]', ' ', s.lower().replace('ё', 'е'))
n2w = lambda x, **k: num2words(x, lang='ru', **k)
def say_digits(s): return re.sub(r'\d+', lambda m: n2w(int(m.group(0))), s)
rep = []; worst = []
for c in C:
    v = IX.get(c['key'])
    if not v or v['h'] != c['hash']: continue
    mp3 = v['f']; tl = v['tl'] + [[None, v['d']]]; AU = decode_audio(mp3, sampling_rate=16000)
    for k in range(len(tl) - 1):
        i, a = tl[k]; b = tl[k + 1][1]
        segs, _ = wm.transcribe(AU[int(a * 16000):int(b * 16000)], language='ru', beam_size=1, vad_filter=False)
        heard = ' '.join(x.text for x in segs)
        want = V.say(c['items'][i], n2w)
        A = ' '.join(norm(want).split()); B = ' '.join(norm(say_digits(heard)).split())
        r = difflib.SequenceMatcher(None, A, B).ratio()
        rep.append({'f': c['file'], 'i': i, 'r': round(r, 3), 'want': A[:400], 'heard': B[:400]})
        if r < 0.75: worst.append(rep[-1])
        print(c['file'], i, round(r, 2), flush=True)
os.makedirs('data/research', exist_ok=True)
json.dump({'n': len(rep), 'bad': worst, 'all': rep}, open('data/research/voice_check.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('проверено абзацев', len(rep), 'подозрительных', len(worst))
for w in worst: print('!', w['f'], w['i'], w['r'], '\n  текст:', w['want'][:200], '\n  слышно:', w['heard'][:200])
