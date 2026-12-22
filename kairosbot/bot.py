# Kairos в Telegram (10.12.2026). Отвечает в группе, когда к нему обращаются: по имени, ответом на его сообщение,
# продолжением разговора или по смыслу (решает маленькая модель). Данные рынка — свежие файлы робота с GitHub.
# Ключи только в переменных окружения Railway: TG_TOKEN, ANTHROPIC_API_KEY. Без внешних библиотек.
import os, re, json, time, urllib.request, urllib.parse, datetime as dt, collections, traceback
TG = os.environ['TG_TOKEN']; AK = os.environ['ANTHROPIC_API_KEY']
MODEL = os.environ.get('MODEL', 'claude-haiku-5-5')
API = f'https://api.telegram.org/bot{TG}/'
RAW = 'https://raw.githubusercontent.com/Shinobi-AI/btc-data/main/'
NAME = re.compile(r'\b(ка[йи]рос\w*|kairos\w*|кайр\w*)', re.I)
ASK = re.compile(r'\?|глян|посмотр|скаж|подска|оцени|что (там|по)|как (там|думаешь)|можно (ли )?(входить|заходить)|расскажи|объясни|проверь', re.I)
LIMIT = int(os.environ.get('DAILY_LIMIT', '0'))            # 0 = без лимита (решение Shinobi_Di 11.12); число — ответов в день на человека
hist = collections.defaultdict(lambda: collections.deque(maxlen=30))   # последние сообщения чата — только в памяти
last_bot = {}                                               # chat → (user_id, время) последнего ответа Kairos
used = collections.Counter(); used_day = [dt.date.today()]
ME = {}

def tg(m, **p):
    d = urllib.parse.urlencode(p).encode()
    with urllib.request.urlopen(API + m, data=d, timeout=70) as r: return json.load(r)

def claude(system, messages, max_tokens=600, model=None):
    body = json.dumps({'model': model or MODEL, 'max_tokens': max_tokens, 'system': system, 'messages': messages}).encode()
    req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=body, headers={
        'x-api-key': AK, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
    with urllib.request.urlopen(req, timeout=90) as r:
        return ''.join(b.get('text', '') for b in json.load(r)['content'])

_ctx = {'t': 0, 'txt': ''}
def market():
    # сводка из файлов робота, кэш 10 минут
    if time.time() - _ctx['t'] < 600: return _ctx['txt']
    try:
        D = json.load(urllib.request.urlopen(RAW + 'build/data.json', timeout=30))
        L = []; day = D['day']; c1 = day[-1]; c0 = day[-2]
        L.append(f"BTC закрытие {c1[0]}: ${c1[3]:,} ({(c1[3]/c0[3]-1)*100:+.1f}% за день); диапазон дня ${c1[2]:,}–${c1[1]:,}")
        for k, n in (('paper_c', 'C (ETF 10/30 + выдох)'), ('paper_e', 'E (капитуляция ↓↑)')):
            P = D.get(k) or {}; o = P.get('open')
            L.append(f"Счёт {n}: баланс ${P.get('bal')}; " + (f"позиция {'LONG' if o['dir']>0 else 'SHORT'} с {o['d']} по {o.get('e')}, стоп {o.get('stop')}" if o else 'вне рынка'))
        _pf = D.get('paper_pf') or {}
        L.append(f"★ Фаворит C+E+T3+O — общий счёт на весь депозит (каждая сделка 1,5% на стоп, ≤3 одновременно): баланс ${_pf.get('bal')}, открыто: " + (', '.join(f"{o['src']} {'LONG' if o['dir']>0 else 'SHORT'} с {o['d']}" for o in (_pf.get('open_all') or [])) or 'нет'))
        for k in ('C', 'E'):
            tr = (D.get('replay', {}).get(k) or {}).get('trades', [])[-3:]
            L.append(f"Последние сделки {k} (бэктест): " + '; '.join(f"{t['d']} {'L' if t['dir']>0 else 'S'} {t['e']}→{t['x']} {t['how']} {t['pnl']:+}" for t in tr))
        ev = [f"{x['d']} {x['e']}" for x in D.get('cal', []) if x.get('imp', 0) >= 3 and x['d'] >= dt.date.today().isoformat()][:5]
        if ev: L.append('Важные события впереди: ' + '; '.join(ev))
        if D.get('risk_note'): L.append('Заметка о рисках: ' + str(D['risk_note'])[:400])
        try:
            raw = json.load(urllib.request.urlopen(RAW + 'data/news_raw.json', timeout=30))[:15]
            L.append('Свежие заголовки (не проверены): ' + ' | '.join(f"{r['t']} {r['src']}: {r['title']}" for r in raw))
        except Exception: pass
        _ctx.update(t=time.time(), txt='\n'.join(L))
    except Exception as e:
        _ctx.update(t=time.time() - 540, txt=f'(данные робота сейчас недоступны: {e})')
    return _ctx['txt']

SYSTEM = """Ты — Kairos, партнёр Shinobi_Di (Shinobi_Di) по трейдингу BTC. Отвечаешь в его Telegram-группе (3–5 друзей).
Язык — русский, без украинизмов, коротко (2–6 предложений), по-дружески («бро»), деньги в $.
Главное — правда: не выдумывай цифры, опирайся только на данные ниже; чего нет в данных — так и скажи.
Правила системы: вход только по сигналу ★ на дневном графике карты (C★ — ETF 10/30 и выдох; E★ — капитуляция: фонды сливают → SHORT, фандинг < 0 → LONG),
вход на закрытии следующего дня, со стопом; не больше 3 позиций; накануне и в день ФРС/CPI/NFP новых позиций нет; маленький размер: стоп забирает 1,5% депозита, жёсткий предел 2% (больше симулятор не пустит).
Ты имеешь право и обязан останавливать эмоциональные входы и нарушения правил. Не давай гарантий; это не финансовый совет.
Карта: https://shinobi-ai.github.io/btc-data/
Данные рынка на сейчас:
"""

def addressed(chat, msg, text):
    uid = msg['from']['id']
    if NAME.search(text): return True
    rt = msg.get('reply_to_message')
    if rt and rt.get('from', {}).get('id') == ME.get('id'): return True
    if msg['chat']['type'] == 'private': return True
    lb = last_bot.get(chat)
    if lb and lb[0] == uid and time.time() - lb[1] < 300: return True
    if not ASK.search(text): return False
    # по смыслу: маленькая модель смотрит последние реплики
    convo = '\n'.join(hist[chat])[-2500:]
    try:
        ans = claude('Ты фильтр. В групповом чате есть ассистент Kairos (анализ BTC). Ответь только YES или NO: обращено ли ПОСЛЕДНЕЕ сообщение к Kairos (просьба к ассистенту глянуть/сказать/оценить), а не к людям в чате? Сомневаешься — NO.',
                     [{'role': 'user', 'content': convo}], max_tokens=3)
        return ans.strip().upper().startswith('Y')
    except Exception: return False

def handle(u):
    msg = u.get('message') or {}
    text = msg.get('text') or msg.get('caption') or ''
    if not text or msg.get('from', {}).get('is_bot'): return
    chat = msg['chat']['id']; who = msg['from'].get('first_name', 'кто-то')
    hist[chat].append(f"{who}: {text}")
    if not addressed(chat, msg, text): return
    if used_day[0] != dt.date.today(): used.clear(); used_day[0] = dt.date.today()
    uid = msg['from']['id']; used[uid] += 1
    if LIMIT and used[uid] > LIMIT:
        if used[uid] == LIMIT + 1: tg('sendMessage', chat_id=chat, text='Бро, на сегодня лимит ответов исчерпан — до завтра 🙏', reply_to_message_id=msg['message_id'])
        return
    now = dt.datetime.utcnow() + dt.timedelta(hours=1)
    sysmsg = SYSTEM + market() + f"\nСейчас {now:%d.%m.%Y %H:%M} (Гаага)."
    convo = '\n'.join(list(hist[chat])[-20:])
    try:
        out = claude(sysmsg, [{'role': 'user', 'content': f"Переписка (последние сообщения):\n{convo}\n\nОтветь на последнее сообщение от {who}."}])
    except Exception as e:
        out = 'Бро, не могу сейчас ответить — проблема с подключением. Попробуй через минуту.'; print('claude:', e)
    tg('sendMessage', chat_id=chat, text=out[:4000], reply_to_message_id=msg['message_id'], disable_web_page_preview='true')
    hist[chat].append(f"Kairos: {out}"); last_bot[chat] = (uid, time.time())

def main():
    ME.update(tg('getMe')['result']); print('бот', ME.get('username'))
    off = 0
    while True:
        try:
            r = tg('getUpdates', offset=off, timeout=50, allowed_updates=json.dumps(['message']))
            for u in r.get('result', []):
                off = u['update_id'] + 1
                try: handle(u)
                except Exception: traceback.print_exc()
        except Exception as e:
            print('опрос:', e); time.sleep(5)

if __name__ == '__main__': main()
