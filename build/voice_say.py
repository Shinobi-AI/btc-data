"""21.12.2026: робот озвучки, шаг 2 — абзацы главы голосом Kairos (Qwen3-TTS Base, клон book/voice/ref.wav).
27.12 (258): по абзацам — каждый абзац отдельным файлом /tmp/vparts/<ключ абзаца>.wav (+ .json с длительностью), без хвостовой
паузы (её ставит склейка: после заголовка длиннее). Аргументы: глава, номер куска, номера абзацев через запятую."""
import json, os, sys, time
import numpy as np, soundfile as sf, torch
from num2words import num2words
from qwen_tts import Qwen3TTSModel
import voice_plan, voice_text as V
f, p, ids = sys.argv[1], int(sys.argv[2]), [int(x) for x in sys.argv[3].split(',') if x.strip()]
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
os.makedirs('/tmp/vparts', exist_ok=True); t0 = time.time(); chars = 0
for i in ids:
    raw = c['items'][i]; k = V.item_key(raw); txt = V.say(raw, n2w); chars += len(txt); pcs = []; sr = None
    for s in V.sentences(txt):
        wavs, sr = m.generate_voice_clone(text=s, language='Russian', **kw)
        pcs.append(np.asarray(wavs[0], dtype=np.float32)); pcs.append(np.zeros(int(sr * 0.22), np.float32))
    w = np.concatenate(pcs); sf.write(f'/tmp/vparts/{k}.wav', w, sr)
    json.dump({'d': round(len(w) / sr, 3), 'sr': sr, 'f': f, 'i': i}, open(f'/tmp/vparts/{k}.json', 'w'))
    print(f'{f} абзац {i}: {len(txt)} зн, звук {len(w)/sr:.0f} с, счёт {time.time()-t0:.0f} с', flush=True)
print(f'готово: {len(ids)} абзацев, {chars} зн за {time.time()-t0:.0f} с счёта')
