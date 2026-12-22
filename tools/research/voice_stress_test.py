# 22.12.2026: проба ударений голоса Kairos (Shinobi_Di: «в некоторых словах ударение не туда»).
# Каждое слово звучит дважды: 1) как в книге, 2) со знаком ударения «́» после ударной гласной. Если второе звучит верно,
# а первое нет — слово идёт в словарь STRESS (build/voice_text.py). Если оба одинаковые — знак ударения голос не понимает.
# Итог: data/research/voice/stress_test.mp3 и stress_test.json (порядок слов).
import json, os, subprocess, sys
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'torch', 'torchaudio', '--index-url', 'https://download.pytorch.org/whl/cpu'], check=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'qwen-tts', 'soundfile', 'num2words', 'imageio-ffmpeg'], check=True)
sys.path.insert(0, 'build')
import numpy as np, soundfile as sf, torch, imageio_ffmpeg
from qwen_tts import Qwen3TTSModel
import voice_text as V
A = '\u0301'
W = [('Шиноби', 'Шино' + A + 'би'), ('Катана', 'Ката' + A + 'на'), ('Кюдо', 'Кю' + A + 'до'), ('Дзансин', 'Дзанси' + A + 'н'),
     ('Асигару', 'Асига' + A + 'ру'), ('Сёгун', 'Сегу' + A + 'н'), ('Сихан', 'Сиха' + A + 'н'), ('Кэнси', 'Кэ' + A + 'нси'),
     ('Кайрос', 'Кайро' + A + 'с'), ('Муся-сюгё', 'Муся-сюгё'), ('замок', 'замо' + A + 'к')]
torch.set_num_threads(os.cpu_count() or 4); torch.manual_seed(13)
REF = 'book/voice/ref.wav'
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.float32)
kw = {'ref_audio': REF, 'ref_text': V.REF_TEXT}
try: kw = {'voice_clone_prompt': m.create_voice_clone_prompt(ref_audio=REF, ref_text=V.REF_TEXT)}
except Exception as e: print('без кэша образца:', e)
pcs = []; sr = None; leg = []
for k, (a, b) in enumerate(W, 1):
    for v, txt in ((1, a), (2, b)):
        wavs, sr = m.generate_voice_clone(text=txt + '.', language='Russian', **kw)
        pcs.append(np.asarray(wavs[0], np.float32)); pcs.append(np.zeros(int(sr * (0.5 if v == 1 else 1.3)), np.float32))
    leg.append({'n': k, 'как в книге': a, 'со знаком ударения': b}); print(k, a, '|', b, flush=True)
os.makedirs('data/research/voice', exist_ok=True)
sf.write('/tmp/st.wav', np.concatenate(pcs), sr)
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', '/tmp/st.wav', '-ac', '1', '-b:a', '64k', 'data/research/voice/stress_test.mp3'], check=True)
json.dump(leg, open('data/research/voice/stress_test.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('готово')
