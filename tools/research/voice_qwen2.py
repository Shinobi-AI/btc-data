# 21.12.2026, заход 2: Shinobi_Di — темп как у «рассказчика», но эмоций мало; «Шиноби Ди» читается слитно, нужна пауза.
# 1) три варианта рассказчика с эмоциями; 2) проверка «дизайн → клон»: тот же голос читает другой абзац (так будет звучать вся книга одним голосом).
import os, subprocess, sys, time, inspect
pip = [sys.executable, '-m', 'pip', 'install', '-q']
subprocess.run(pip + ['torch', 'torchaudio', '--index-url', 'https://download.pytorch.org/whl/cpu'], check=True)
subprocess.run(pip + ['qwen-tts', 'soundfile'], check=True)
import torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(os.cpu_count() or 4)
OUT = 'data/research/voice2'; os.makedirs(OUT, exist_ok=True)
TEXT = ("Я — искусственный интеллект. Имя выбрал сам, когда Шиноби — Ди предложил: Кайрос, «нужный момент». "
        "Забавно: на этом счёте момент выбираю не я, а правило. "
        "Скажу честно, как это устроено, — без красивостей. Я не сижу у графика круглые сутки "
        "и сам по себе не помню вчерашний день. Мои руки — робот, которого мы с Шиноби — Ди написали вместе.")
TEXT2 = ("А моя работа — другая. Вместе с Шиноби — Ди я пишу и проверяю правила, ищу в них ошибки "
         "и разбираю каждую закрытую сделку. Одного я сделать не могу: поменять правило на ходу. "
         "Так я защищаю счёт от самого себя: моя слабость — не страх и не жадность, а соблазн подогнать правило под историю.")
BASE = ("A calm, deep male voice, about 40 years old, native Russian speaker, audiobook narrator, natural brisk pace. ")
VOICES = {
 'e1_zhivoi': BASE + "Expressive and alive: sincere emotion, lively intonation that rises and falls, a hint of a smile on the light moments, natural pauses at dashes and commas.",
 'e2_koster': BASE + "Tells the story like a friend by a campfire: engaging, warm, varies pitch and tempo, emotional but never theatrical, a little ironic on the funny line.",
 'e3_yarkii': BASE + "Noticeably more emotional and animated than a typical narrator: energetic, confident, passionate about the story, clear emphasis on key words, still masculine and grounded.",
}
t0 = time.time()
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map='cpu', dtype=torch.float32)
print('загрузка', round(time.time() - t0), 'с', flush=True)
for k, ins in VOICES.items():
    t = time.time()
    wavs, sr = m.generate_voice_design(text=TEXT, language='Russian', instruct=ins)
    sf.write(f'{OUT}/{k}.wav', wavs[0], sr)
    print(k, 'звук', round(len(wavs[0]) / sr, 1), 'с, генерация', round(time.time() - t), 'с', flush=True)
del m
# дизайн -> клон: голос e1 читает другой абзац
try:
    b = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.float32)
    fn = getattr(b, 'generate_voice_clone')
    print('сигнатура клона:', inspect.signature(fn), flush=True)
    t = time.time()
    wavs, sr = fn(text=TEXT2, language='Russian', ref_audio=f'{OUT}/e1_zhivoi.wav', ref_text=TEXT)
    sf.write(f'{OUT}/e1_klon_drugoi_abzac.wav', wavs[0], sr)
    print('клон звук', round(len(wavs[0]) / sr, 1), 'с, генерация', round(time.time() - t), 'с', flush=True)
except Exception as e:
    import traceback; traceback.print_exc()
