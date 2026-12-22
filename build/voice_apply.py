"""22.12.2026: робот озвучки, шаг 4 — вписать озвученные главы поверх свежего main.
Берёт /tmp/vupd.json (что озвучено) и mp3 из папки; главу пишет, только если её текст в main тот же, по которому озвучено
(хэш совпал). Так два запуска подряд не затирают друг друга, а устаревший голос не попадает на сайт."""
import json, os, sys, shutil
sys.path.insert(0, os.path.dirname(__file__))
import voice_plan
upd = json.load(open(sys.argv[1], encoding='utf-8')); src = sys.argv[2]
VD = os.path.join(os.path.dirname(__file__), '..', 'book', 'voice')
C, _ = voice_plan.plan(); H = {c['key']: c['hash'] for c in C}
try: IX = json.load(open(os.path.join(VD, 'index.json'), encoding='utf-8'))
except Exception: IX = {}
for k, e in upd.items():
    if H.get(k) != e['h']: print('пропуск (текст в main уже другой):', k); continue
    if IX.get(k, {}).get('h') == e['h']: print('уже есть:', k); continue
    shutil.copy(os.path.join(src, e['file'] + '.mp3'), os.path.join(VD, e['file'] + '.mp3'))
    IX[k] = {x: e[x] for x in ('h', 'f', 'd', 'tl')}; print('записано:', k)
json.dump(IX, open(os.path.join(VD, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
