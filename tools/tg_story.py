#!/usr/bin/env python3
"""История дня в Телеграме Shinobi_Di (01.01.2027, его просьба: «раз в сутки видосик выкидывал там»).
Бот подключён к его аккаунту (Телеграм для бизнеса → Чат-боты), право одно: истории. Запуск: story.yml.
  python tools/tg_story.py check   — найти подключение и показать права, ничего не публикуя
  python tools/tg_story.py post    — ролик с сегодняшней датой из tools/shorts/plan.json, не больше одного в сутки
Ролики и состояние — ветка shorts (папка SHORTS). Журнал запусков публичный: имя, номер и ключ подключения не печатать.
Номер подключения хранится зашифрованным (ключ — токен бота): Телеграм отдаёт его только в первые сутки."""
import os, sys, json, subprocess, datetime, pathlib
import requests
from zoneinfo import ZoneInfo
T = os.environ['TG_TOKEN']; CHAT = os.environ['TG_CHAT']; S = pathlib.Path(os.environ.get('SHORTS', '/tmp/shorts')); D = S / 'story'; D.mkdir(exist_ok=True)
ENC, ST = D / 'conn.enc', D / 'state.json'; SITE = 'https://shinobi-ai.github.io/btc-data/?ref=telegram'

def api(m, files=None, **k):
    try: r = requests.post(f'https://api.telegram.org/bot{T}/{m}', data={a: json.dumps(b) if isinstance(b, (dict, list)) else b for a, b in k.items()}, files=files, timeout=300).json()
    except Exception as e: sys.exit(f'{m}: связь с Телеграмом не удалась ({type(e).__name__})')
    return r

def crypt(data, dec=False):
    a = ['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-a', '-A', '-pass', 'env:TG_TOKEN'] + (['-d'] if dec else [])
    r = subprocess.run(a, input=data.encode(), capture_output=True); return r.stdout.decode() if r.returncode == 0 else ''

def ours(c):
    """подключить бота к себе может любой, поэтому берём только владельца нашей группы"""
    r = api('getChatMember', chat_id=CHAT, user_id=c['user']['id']); return r.get('ok') and r['result']['status'] == 'creator'

def conn():
    if ENC.exists():
        c = api('getBusinessConnection', business_connection_id=crypt(ENC.read_text(), True))
        if c.get('ok') and c['result'].get('is_enabled') and ours(c['result']): return c['result']
        print('сохранённое подключение больше не действует, ищу новое')
    w = api('getWebhookInfo').get('result') or {}; print('вебхук:', 'есть' if w.get('url') else 'нет', '| ждёт:', w.get('pending_update_count'), '| виды:', w.get('allowed_updates') or 'обычные')
    off, got, kinds = None, {}, {}
    while True:
        r = api('getUpdates', limit=100, allowed_updates=['message', 'business_connection'], **({'offset': off} if off else {}))
        if not r.get('ok'): sys.exit('getUpdates: ' + r.get('description', '?'))
        for u in r['result']:
            for k in u:
                if k != 'update_id': kinds[k] = kinds.get(k, 0) + 1
            if 'business_connection' in u: b = u['business_connection']; got[b['user']['id']] = b
        if len(r['result']) < 100: break
        off = r['result'][-1]['update_id'] + 1
    print('подключений в очереди:', len(got), '| всего:', kinds)
    for b in got.values():
        if b.get('is_enabled') and ours(b): ENC.write_text(crypt(b['id'])); return b
    sys.exit('подключения владельца группы нет: в Телеграме убрать бота из «Чат-ботов» и добавить снова; в «Только выбранные» нужен хотя бы один чат, пустой список Телеграм не сохраняет')

c = conn(); R = c.get('rights') or {}; on = sorted(k for k, v in R.items() if v)
print('подключение найдено, включённые права:', ', '.join(on) or 'нет')
assert R.get('can_manage_stories'), 'нет права на истории'
if sys.argv[1] == 'check': sys.exit(0)

today = datetime.datetime.now(ZoneInfo('Europe/Amsterdam')).strftime('%Y-%m-%d'); st = json.loads(ST.read_text()) if ST.exists() else {}
if st.get('last') == today: print('сегодня история уже выложена'); sys.exit(0)
it = next((x for x in json.load(open('tools/shorts/plan.json'))['items'] if x.get('date') == today and 'вне очереди' not in (x.get('note') or '')), None)
src = S / 'video' / f"{it['n']}.mp4" if it else None
if not it or not it.get('post') or not src.exists(): sys.exit(f'на {today} готового ролика нет')
out = '/tmp/story.mp4'   # требования Телеграма: 720×1280, H.265, ключевой кадр каждую секунду, до 30 МБ и 60 секунд
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-vf', 'scale=720:1280:flags=lanczos', '-r', '30', '-c:v', 'libx265', '-preset', 'medium', '-crf', '23', '-pix_fmt', 'yuv420p', '-tag:v', 'hvc1',
                '-x265-params', 'keyint=30:min-keyint=30:scenecut=0:open-gop=0:log-level=error', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out], check=True)
dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out])); mb = os.path.getsize(out) / 1e6
assert dur <= 60 and mb < 30, (dur, mb)
cap = it['post'].split('\n#')[0].replace('Сайт в профиле.', '').strip() + '\n\n' + SITE
if sys.argv[1] == 'dry': print(cap, f'\n{dur:.1f} с, {mb:.1f} МБ'); sys.exit(0)
r = api('postStory', files={'v': open(out, 'rb')}, business_connection_id=c['id'], content={'type': 'video', 'video': 'attach://v', 'duration': round(dur, 2), 'cover_frame_timestamp': 2.0}, active_period=86400, caption=cap)
if not r.get('ok'): sys.exit('postStory: ' + r.get('description', '?'))
ST.write_text(json.dumps({'last': today, 'n': it['n'], 'story': r['result']['id']})); print(f"история выложена: ролик {it['n']}, {dur:.1f} с, {mb:.1f} МБ")
