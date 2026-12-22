"""21.12.2026: робот озвучки, шаг 2 — один кусок главы голосом Kairos (Qwen3-TTS Base, клон book/voice/ref.wav).
Пишет /tmp/vparts/<глава>__<кусок>.wav и .json: [[номер элемента, секунда начала], ...] — для подсветки абзаца на странице."""
import json, os, sys, time
import numpy as np, soundfile as sf, torch
from num2words import num2words
from qwen_tts import Qwen3TTSModel
import voice_plan, voice_text as V
f, p, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
C, _ = voice_plan.plan()
c = next(x for x in C if x['file'] == f)
torch.set_num_threads(os.cpu_count() or 4); torch.manual_seed(13)
REF = os.path.join(os.path.dirname(__file__), '..', 'book', 'voice', 'ref.wav')
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.float32)
kw = {'ref_audio': REF, 'ref_text': V.REF_TEXT}
if hasattr(m, 'create_voice_clone_prompt'):
    try: kw = {'voice_clone_prompt': m.create_voice_clone_prompt(ref_audio=REF, ref_text=V.REF_TEXT)}
    except Exception as e: print('образец голоса без кэша:', e)
n2w = lambda x, **k: num2words(x, lang='ru', **k)
sr = None; pcs = []; tl = []; T = 0.0; t0 = time.time(); chars = 0
for i in range(a, b):
    raw = c['items'][i]; head = i == 0 or len(raw) < 60 and not raw.endswith(('.', '!', '?', '…', ':'))
    txt = V.say(raw, n2w); chars += len(txt)
    tl.append([i, round(T, 2)])
    for s in V.sentences(txt):
        wavs, sr = m.generate_voice_clone(text=s, language='Russian', **kw)
        w = np.asarray(wavs[0], dtype=np.float32); pcs.append(w); T += len(w) / sr
        g = np.zeros(int(sr * 0.22), np.float32); pcs.append(g); T += len(g) / sr
    g = np.zeros(int(sr * (0.75 if head else 0.45)), np.float32); pcs.append(g); T += len(g) / sr
    print(f'{f} элемент {i}: {len(txt)} зн, звук {T:.0f} с, счёт {time.time()-t0:.0f} с', flush=True)
os.makedirs('/tmp/vparts', exist_ok=True)
sf.write(f'/tmp/vparts/{f}__{p:03d}.wav', np.concatenate(pcs), sr)
json.dump({'tl': tl, 'd': round(T, 2), 'sr': sr}, open(f'/tmp/vparts/{f}__{p:03d}.json', 'w'))
print(f'готово: {chars} зн → {T:.0f} с звука за {time.time()-t0:.0f} с счёта')
