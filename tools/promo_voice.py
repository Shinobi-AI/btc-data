"""26.12.2026: голос Kairos для промо-ролика (Shinobi_Di: «озвучка будет твоя? — пояснить, что где, какая наша цель»).
Тот же клон, что у книги и выпусков: Qwen3-TTS Base + book/voice/ref.wav, те же правила произношения (build/voice_text.py).
Текст — notes/promo.txt, по фразе в строке. Аргументы: первая и последняя строка (с нуля, включительно).
Пишет /tmp/promo/line_NN.wav (по фразе, без хвостовой паузы) — монтаж ставит картинку под каждую фразу."""
import os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'build'))
import numpy as np, soundfile as sf, torch
from num2words import num2words
from qwen_tts import Qwen3TTSModel
import voice_text as V
a, b = int(sys.argv[1]), int(sys.argv[2])
SRC = sys.argv[3] if len(sys.argv) > 3 else 'notes/promo.txt'          # 26.12: пробы ударения — notes/promo_var.txt
PFX = sys.argv[4] if len(sys.argv) > 4 else 'line'
L = [l.strip() for l in open(os.path.join(HERE, '..', SRC), encoding='utf-8') if l.strip()]
torch.set_num_threads(os.cpu_count() or 4); torch.manual_seed(13)
REF = os.path.join(HERE, '..', 'book', 'voice', 'ref.wav')
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.float32)
kw = {'ref_audio': REF, 'ref_text': V.REF_TEXT}
if hasattr(m, 'create_voice_clone_prompt'):
    try: kw = {'voice_clone_prompt': m.create_voice_clone_prompt(ref_audio=REF, ref_text=V.REF_TEXT)}
    except Exception as e: print('образец голоса без кэша:', e)
n2w = lambda x, **k: num2words(x, lang='ru', **k)
os.makedirs('/tmp/promo', exist_ok=True); t0 = time.time()
for i in range(a, min(b, len(L) - 1) + 1):
    txt = V.say(L[i], n2w).replace('Шиноби', 'Шинòби'); pcs = []; sr = 24000   # 26.12: ударение в промо — проба 7, выбрал Shinobi_Di
    for s in [x for x in re.split(r'(?<=[.?!…])\s+', txt) if x.strip()]:
        wavs, sr = m.generate_voice_clone(text=s, language='Russian', **kw)
        pcs.append(np.asarray(wavs[0], dtype=np.float32)); pcs.append(np.zeros(int(sr * 0.22), np.float32))
    w = np.concatenate(pcs[:-1]) if pcs else np.zeros(1, np.float32)
    sf.write(f'/tmp/promo/{PFX}_{i:02d}.wav', w, sr)
    print(f'строка {i}: {len(txt)} зн → {len(w)/sr:.1f} с звука, счёт {time.time()-t0:.0f} с', flush=True)
