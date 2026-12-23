# 23.12.2026: проба ударения «биткоин» (Shinobi_Di после пробы голосового к выпуску: «биткоИн как-то так говорит»).
# Четыре написания, каждое в двух формах (именительный и родительный), перед каждым — «Вариант N».
# Знак ударения «́» голосу не помогает (проба 22.12), поэтому меняем написание. Итог: data/research/voice/bitcoin_test.mp3
import os, subprocess, sys
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'torch', 'torchaudio', '--index-url', 'https://download.pytorch.org/whl/cpu'], check=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'qwen-tts', 'soundfile', 'num2words', 'imageio-ffmpeg'], check=True)
sys.path.insert(0, 'build')
import numpy as np, soundfile as sf, torch, imageio_ffmpeg
from qwen_tts import Qwen3TTSModel
import voice_text as V
W = [('Биткоин', 'биткоина'), ('Биткойн', 'биткойна'), ('Бит-коин', 'бит-коина'), ('Битко-ин', 'битко-ина')]
N = ['один', 'два', 'три', 'четыре']
torch.set_num_threads(os.cpu_count() or 4); torch.manual_seed(13)
REF = 'book/voice/ref.wav'
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.float32)
kw = {'ref_audio': REF, 'ref_text': V.REF_TEXT}
try: kw = {'voice_clone_prompt': m.create_voice_clone_prompt(ref_audio=REF, ref_text=V.REF_TEXT)}
except Exception as e: print('без кэша образца:', e)
pcs = []; sr = None
for k, (a, b) in enumerate(W):
    for txt in (f'Вариант {N[k]}.', f'{a} — сорок семь тысяч долларов. Цена {b} выросла за день.'):
        wavs, sr = m.generate_voice_clone(text=txt, language='Russian', **kw)
        pcs.append(np.asarray(wavs[0], np.float32)); pcs.append(np.zeros(int(sr * 0.6), np.float32))
    pcs.append(np.zeros(int(sr * 0.8), np.float32)); print(k + 1, a, b, flush=True)
os.makedirs('data/research/voice', exist_ok=True)
sf.write('/tmp/bt.wav', np.concatenate(pcs), sr)
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', '/tmp/bt.wav', '-ac', '1', '-b:a', '64k', 'data/research/voice/bitcoin_test.mp3'], check=True)
print('готово')
