"""21.12.2026: робот озвучки, шаг 3 — склеить куски в mp3 главы, записать book/voice/<глава>.mp3 и index.json.
Глава попадает в index.json, только если все её куски на месте; иначе остаётся старая и будет переозвучена в следующий раз."""
import json, os, glob, subprocess
import numpy as np, soundfile as sf
import voice_plan
import shutil
try:
    import imageio_ffmpeg; FF = shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe()   # 22.12: ffmpeg без apt-get
except Exception:
    FF = 'ffmpeg'
VD = os.path.join(os.path.dirname(__file__), '..', 'book', 'voice')
C, J = voice_plan.plan(os.environ.get('VOICE_FORCE', ''))
try: IX = json.load(open(os.path.join(VD, 'index.json'), encoding='utf-8'))
except Exception: IX = {}
LEAD = 0.6                                                  # тишина в начале: страница успевает «разбудить» звук на айфоне
for c in C:
    jj = sorted([j for j in J if j['f'] == c['file']], key=lambda j: j['p'])
    if not jj: continue
    fs = [f"/tmp/vparts/{c['file']}__{j['p']:03d}" for j in jj]
    if not all(os.path.exists(x + '.wav') and os.path.exists(x + '.json') for x in fs):
        print('не все куски:', c['file']); continue
    pcs, tl, T = [], [], LEAD; sr = None
    for x in fs:
        w, sr = sf.read(x + '.wav', dtype='float32'); M = json.load(open(x + '.json'))
        tl += [[i, round(t + T, 2)] for i, t in M['tl']]; pcs.append(w); T += len(w) / sr
    a = np.concatenate([np.zeros(int(sr * LEAD), np.float32)] + pcs)
    sf.write('/tmp/ch.wav', a, sr)
    out = os.path.join(VD, c['file'] + '.mp3')
    subprocess.run([FF, '-y', '-loglevel', 'error', '-i', '/tmp/ch.wav', '-ac', '1', '-af', 'loudnorm=I=-18:TP=-1.5', '-b:a', '56k', out], check=True)
    IX[c['key']] = {'h': c['hash'], 'f': 'book/voice/' + c['file'] + '.mp3', 'd': round(T, 1), 'tl': tl}
    print('глава', c['file'], f'{T/60:.1f} мин', os.path.getsize(out) // 1024, 'КБ')
json.dump(IX, open(os.path.join(VD, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
# 22.12: что озвучено в этом запуске — для voice_apply.py (запись поверх свежего main)
json.dump({c['key']: dict(IX[c['key']], file=c['file']) for c in C if c['key'] in IX and IX[c['key']].get('h') == c['hash'] and any(j['f'] == c['file'] for j in J)},
          open('/tmp/vupd.json', 'w', encoding='utf-8'), ensure_ascii=False)
