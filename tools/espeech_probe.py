# 29.12.2026 · ПРОБА ГОЛОСА ESpeech (Shinobi_Di на «ударения хромают»: «Да»; 09:06 — «пробуй, разрешаю»; закон 228).
# ESpeech-TTS-1 (F5-TTS, дообучен на русском, Apache-2.0) клонирует голос Kairos по образцу book/voice/ref.wav,
# ударения ставит RUAccent знаком «+» перед ударной гласной. Те же 9 фраз ролика «Поединок взглядов».
# В журнал запуска печатаем текст с ударениями — по нему ударения видно глазами, а не только на слух.
import sys, os, re, subprocess
import numpy as np, soundfile as sf, torch
sys.path.insert(0, 'build'); import voice_text as V
from huggingface_hub import hf_hub_download
from ruaccent import RUAccent
from f5_tts.infer.utils_infer import infer_process, load_model, load_vocoder
from f5_tts.model import DiT
OUT = '/tmp/espeech'; os.makedirs(OUT, exist_ok=True)
CFG = dict(dim=1024, depth=22, heads=16, ff_mult=2, text_dim=512, conv_layers=4)
model = name = None
for repo, f, nm in (('ESpeech/ESpeech-TTS-1_RL-V2', 'espeech_tts_rlv2.pt', 'RL-V2'), ('ESpeech/ESpeech-TTS-1_SFT-256K', 'espeech_tts_256k.pt', 'SFT-256K')):
    try:
        mp = hf_hub_download(repo, f); vp = hf_hub_download(repo, 'vocab.txt')
        model = load_model(DiT, CFG, mp, vocab_file=vp, device='cpu'); name = nm; break
    except Exception as e: print('модель', repo, 'не взялась:', type(e).__name__, str(e)[:200])
print('модель:', name)
voc = load_vocoder(device='cpu')
acc = RUAccent(); acc.load(omograph_model_size='turbo3.1', use_dictionary=True, tiny_mode=False)
UNGRAVE = str.maketrans({'\u00e0': 'а', '\u00e8': 'е', '\u00ec': 'и', '\u00f2': 'о', '\u00f9': 'у', '\u0300': None})
def clean(t): return re.sub(r'\s+', ' ', V.say(t).replace('Шинòби', 'Шиноби').translate(UNGRAVE)).strip()
# образец: первые 11,85 с ref.wav — ровно до паузы после «…поменять правило на ходу.» (F5 любит образец до 12 с, текст должен совпадать)
REF = f'{OUT}/ref12.wav'
ra, rs = sf.read('book/voice/ref.wav'); ra = ra.mean(1) if ra.ndim > 1 else ra; sf.write(REF, ra[:int(11.85 * rs)], rs)   # без ffmpeg: на сервере GitHub его нет
ref_text = acc.process_all('А моя работа — другая. Вместе с Шиноби — Ди я пишу и проверяю правила, ищу в них ошибки и разбираю каждую закрытую сделку. Одного я сделать не могу: поменять правило на ходу.')
ref_text = re.sub(r'Шин\+?об\+?и', 'Шин+оби', ref_text); print('образец:', ref_text)
lines = [l.strip() for l in open(sys.argv[1] if len(sys.argv) > 1 else 'notes/promo_duel.txt', encoding='utf-8') if l.strip()]
log = open(f'{OUT}/accent.txt', 'w', encoding='utf-8')
for i, l in enumerate(lines):
    t = clean(l); g = t if '+' in t else acc.process_all(t)
    g = re.sub(r'Шин\+?об\+?и', 'Шин+оби', g)                      # ник — по нашему правилу «Шинòби», RUAccent ставит на «и»
    print(f'{i:02d} ударения: {g}'); log.write(f'{i:02d}\t{g}\n')
    torch.manual_seed(42)
    # 01.01.2027: модель отводила фразе мало времени и срезала последний слог (Shinobi_Di: «слова обрываемые»). SP<1 — запас; TAIL — проверка: последние 40 мс должны быть тихими
    sp = float(os.environ.get('SP', '1.0')); best = None
    for k in range(4 if os.environ.get('TAIL') else 1):
        wave, sr, _ = infer_process(REF, ref_text, g, model, voc, cross_fade_duration=0.15, nfe_step=32, speed=sp - .05 * k, device='cpu')
        z = np.asarray(wave, dtype='float32')[-int(.04 * sr):]; db = 20 * np.log10(float(np.sqrt((z ** 2).mean())) + 1e-7)
        print(f'{i:02d} попытка {k + 1}: конец {db:.0f} дБ')
        if best is None or db < best[0]: best = (db, wave)
        if db < -48: break
    wave = best[1]
    sf.write(f'{OUT}/es_{i:02d}.wav', wave, sr); print(f'{i:02d} готово, {len(wave) / sr:.2f} с')
log.close()
