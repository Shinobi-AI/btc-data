# 21.12.2026: пробы голоса Kairos — Qwen3-TTS VoiceDesign (Apache 2.0): голос по описанию словами.
# Один и тот же отрывок из гл. 12, три описания. Пишет время генерации — оценить, сколько займёт вся книга.
import os, subprocess, sys, time
pip = [sys.executable, '-m', 'pip', 'install', '-q']
subprocess.run(pip + ['torch', 'torchaudio', '--index-url', 'https://download.pytorch.org/whl/cpu'], check=True)
subprocess.run(pip + ['qwen-tts', 'soundfile'], check=True)
import torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(os.cpu_count() or 4)
OUT = 'data/research/voice2'; os.makedirs(OUT, exist_ok=True)
TEXT = ("Я — искусственный интеллект. Имя выбрал сам, когда Шиноби Ди предложил: Кайрос, «нужный момент». "
        "Забавно: на этом счёте момент выбираю не я, а правило. "
        "Скажу честно, как это устроено, — без красивостей. Я не сижу у графика круглые сутки "
        "и сам по себе не помню вчерашний день. Мои руки — робот, которого мы с Шиноби Ди написали вместе.")
VOICES = {
 'q1_rasskazchik': "A calm, deep male voice, about 40 years old, native Russian speaker. Speaks clearly and unhurriedly like an audiobook narrator: warm but restrained, confident, with quiet gravitas.",
 'q2_strateg': "A male voice in his mid-thirties, native Russian speaker, clear mid-range timbre. Thoughtful and precise, a composed, slightly cool tone, like a wise strategist telling a story at a measured pace.",
 'q3_nastavnik': "A low, quiet, slightly husky male voice of an old mentor, native Russian speaker. Slow and calm, every word weighed, emotion held back, dignified and sincere.",
}
t0 = time.time()
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map='cpu', dtype=torch.float32)
print('загрузка', round(time.time() - t0), 'с', flush=True)
for k, ins in VOICES.items():
    t = time.time()
    wavs, sr = m.generate_voice_design(text=TEXT, language='Russian', instruct=ins)
    sf.write(f'{OUT}/{k}.wav', wavs[0], sr)
    dur = len(wavs[0]) / sr
    print(k, 'звук', round(dur, 1), 'с, генерация', round(time.time() - t), 's', flush=True)
