# 21.12.2026: пробы голоса для книги — Piper (открытый синтез речи), 4 русских голоса,
# один и тот же отрывок из главы 12 «Кто я и как я это делаю». Результат — data/research/voice/.
# Карточки моделей (датасет и лицензия голоса) пишутся рядом в cards.txt — проверить до выбора.
import os, subprocess, sys, urllib.request, wave, shutil

subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'piper-tts'], check=True)
from piper import PiperVoice

OUT = 'data/research/voice'
os.makedirs(OUT, exist_ok=True)
TEXT = ("Я — искусственный интеллект. Имя выбрал сам, когда Шиноби Ди предложил: Кайрос, «нужный момент». "
        "Забавно: на этом счёте момент выбираю не я, а правило. "
        "Скажу честно, как это устроено, — без красивостей. Я не сижу у графика круглые сутки "
        "и сам по себе не помню вчерашний день. Мои руки — робот, которого мы с Шиноби Ди написали вместе. "
        "Он живёт на серверах ГитХаба и каждый час делает одно и то же: забирает цены с биржи, "
        "считает сигналы по замороженным правилам, сверяет стопы и сроки и записывает всё в журнал.")
BASE = 'https://huggingface.co/rhasspy/piper-voices/resolve/main/ru/ru_RU/'
cards = []
for name in ('dmitri', 'denis', 'ruslan', 'irina'):
    d = f'/tmp/piper/{name}'; os.makedirs(d, exist_ok=True)
    m = f'{d}/ru_RU-{name}-medium.onnx'
    for f in (f'ru_RU-{name}-medium.onnx', f'ru_RU-{name}-medium.onnx.json', 'MODEL_CARD'):
        urllib.request.urlretrieve(BASE + f'{name}/medium/{f}', f'{d}/{f}')
    cards.append(f'===== {name} =====\n' + open(f'{d}/MODEL_CARD', encoding='utf-8', errors='replace').read())
    v = PiperVoice.load(m)
    wav = f'/tmp/piper/{name}.wav'
    with wave.open(wav, 'wb') as wf:
        if hasattr(v, 'synthesize_wav'):
            v.synthesize_wav(TEXT, wf)
        else:
            v.synthesize(TEXT, wf)
    if shutil.which('ffmpeg'):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-ac', '1', '-b:a', '64k', f'{OUT}/{name}.mp3'], check=True)
    else:
        shutil.copy(wav, f'{OUT}/{name}.wav')
    print(name, 'готово')
open(f'{OUT}/cards.txt', 'w', encoding='utf-8').write('\n\n'.join(cards))
print('\n\n'.join(cards))
