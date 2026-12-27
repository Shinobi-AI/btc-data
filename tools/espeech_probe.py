"""27.12.2026: проба голоса, обученного читать ударения (Shinobi_Di: «пробу делай, но пока ничего не изменяй»).
ESpeech-TTS-1 (F5-TTS для русского, Apache-2.0, huggingface.co/ESpeech): ударения ставит RUAccent знаком «+» перед гласной,
модель обучена их читать. Голос — по образцу Kairos: book/voice/ref.wav, первые 11,85 с (модель просит образец до 12 с) и
их текст. Вход: notes/ranks.txt, строка из аргумента. Выход: /tmp/promo/esp_NN.wav. На сайт ничего не идёт."""
import os, sys, re, unicodedata, time
import numpy as np, soundfile as sf, torch
from huggingface_hub import hf_hub_download
from ruaccent import RUAccent
from f5_tts.infer.utils_infer import infer_process, load_model, load_vocoder, preprocess_ref_audio_text
from f5_tts.model import DiT
torch.set_num_threads(os.cpu_count() or 4); torch.manual_seed(13)
i = int(sys.argv[1])
L = [l.strip() for l in open('notes/ranks.txt', encoding='utf-8') if l.strip()]
REPO = 'ESpeech/ESpeech-TTS-1_SFT-256K'
mp, vp = hf_hub_download(REPO, 'espeech_tts_256k.pt'), hf_hub_download(REPO, 'vocab.txt')
model = load_model(DiT, dict(dim=1024, depth=22, heads=16, ff_mult=2, text_dim=512, conv_layers=4), mp, vocab_file=vp)
voc = load_vocoder()
acc = RUAccent(); acc.load(omograph_model_size='turbo3.1', use_dictionary=True, tiny_mode=False)
w, sr = sf.read('book/voice/ref.wav'); w = w[:int(sr * 11.85)]
os.makedirs('/tmp/promo', exist_ok=True); sf.write('/tmp/promo/ref12.wav', w, sr)
REF = ('А моя работа — другая. Вместе с Шиноби — Ди я пишу и проверяю правила, ищу в них ошибки и разбираю каждую закрытую '
       'сделку. Одного я сделать не могу: поменять правило на ходу.')
clean = lambda s: unicodedata.normalize('NFC', ''.join(c for c in unicodedata.normalize('NFD', s) if c not in '\u0300\u0301'))   # снимаем только знаки ударения; й и ё остаются
rt = acc.process_all(REF); print('образец:', rt, flush=True)
ra, rt = preprocess_ref_audio_text('/tmp/promo/ref12.wav', rt)
gen = acc.process_all(clean(L[i])); print(i, gen, flush=True)
t0 = time.time()
wav, osr, _ = infer_process(ra, rt, gen, model, voc, cross_fade_duration=0.15, nfe_step=48, speed=1.0)
sf.write(f'/tmp/promo/esp_{i:02d}.wav', np.asarray(wav, dtype=np.float32), osr)
print(f'строка {i}: {len(wav)/osr:.1f} с звука, счёт {time.time()-t0:.0f} с', flush=True)
