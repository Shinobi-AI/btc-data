# Каждый час: новые ПОДТВЕРЖДЁННЫЕ Kairos новости → одним сообщением в Telegram (06.12.2026).
# Проверку на подлинность делает Kairos (сверка с первоисточниками) и пишет в data/news_verified.json; этот скрипт только отправляет.
import os, sys, json, urllib.request, urllib.parse, html as H
T = os.environ.get('TG_TOKEN', '').strip()
if not T: print('нет TG_TOKEN'); sys.exit(0)
API = f'https://api.telegram.org/bot{T}/'
def call(m, d): 
    with urllib.request.urlopen(API + m, data=urllib.parse.urlencode(d).encode(), timeout=30) as r: return json.load(r)
chat = os.environ.get('TG_CHAT', '').strip() or (open('.tg/chat').read().strip() if os.path.exists('.tg/chat') else '')
if not chat: print('нет chat_id — сначала tg-shots'); sys.exit(0)
SF = '.tgn/sent.json'; sent = set(json.load(open(SF))) if os.path.exists(SF) else None
items = json.load(open('data/news_verified.json')).get('items', [])
ok = [n for n in items if str(n.get('verdict', '')).lower() in ('правда', 'подтверждено')]
key = lambda n: n.get('link') or n.get('title')
if sent is None:  # первый запуск: запоминаем, что уже было, ничего не шлём
    sent = {key(n) for n in ok}; print('первый запуск, запомнил', len(sent))
else:
    new = [n for n in ok if key(n) not in sent][:8]
    if new:
        L = ['📰 <b>KAIROS · проверенные новости</b>', '']
        for n in new:
            L.append(f"• <b>{H.escape(n.get('title_ru') or n.get('title', ''))}</b>")
            if n.get('note'): L.append(f"  <i>{H.escape(n['note'][:300])}</i>")
            L.append(f"  {H.escape(n.get('t', ''))} · <a href=\"{H.escape(n.get('link', ''))}\">{H.escape(n.get('src', ''))}</a>")
        L += ['', '<i>Только подтверждённое первоисточниками. Вход — только по ★ на карте.</i>']
        r = call('sendMessage', {'chat_id': chat, 'text': '\n'.join(L), 'parse_mode': 'HTML', 'disable_web_page_preview': 'true'})
        print('отправлено', len(new), r.get('ok'))
        sent |= {key(n) for n in new}
    else: print('новых подтверждённых нет')
os.makedirs('.tgn', exist_ok=True); json.dump(sorted(sent), open(SF, 'w'))
