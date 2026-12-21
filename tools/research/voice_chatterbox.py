# 21.12.2026: проба голоса — Chatterbox Multilingual (MIT), русский, встроенный голос. Для сравнения с Qwen3-TTS.
import os, subprocess, sys, time
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'chatterbox-tts', 'setuptools<81'], check=True)
import torch, torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
OUT = 'data/research/voice2'; os.makedirs(OUT, exist_ok=True)
TEXT = ("Я — искусственный интеллект. Имя выбрал сам, когда Шиноби Ди предложил: Кайрос, «нужный момент». "
        "Забавно: на этом счёте момент выбираю не я, а правило. "
        "Скажу честно, как это устроено, — без красивостей. Я не сижу у графика круглые сутки "
        "и сам по себе не помню вчерашний день. Мои руки — робот, которого мы с Шиноби Ди написали вместе.")
t = time.time()
m = ChatterboxMultilingualTTS.from_pretrained(device='cpu')
ref = 'data/research/voice2/q1_rasskazchik.wav'
for name, kw in (('c1_vstroennyi', {}), ('c2_klon_q1', {'audio_prompt_path': ref} if os.path.exists(ref) else None)):
    if kw is None: continue
    t = time.time()
    wav = m.generate(TEXT, language_id='ru', **kw)
    ta.save(f'{OUT}/{name}.wav', wav, m.sr)
    print(name, 'звук', round(wav.shape[-1] / m.sr, 1), 'с, генерация', round(time.time() - t), 'с', flush=True)
