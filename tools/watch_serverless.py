# Сторож Telegram Serverless (22.12.2026, просьба Shinobi_Di: «чтобы бот сам проверял и сразу прислал, что появился доступ»).
# Раз в час смотрит три источника:
#   1) документация core.telegram.org/bots/serverless.md — новые даты в «Recent changes» и слова о доступе;
#   2) блог telegram.org/blog — новый пост, где есть слово Serverless;
#   3) npm @tgcloud/cli — версия утилиты (1.0 и выше часто значит публичный запуск).
# Первый запуск только запоминает, что видит. Дальше новое событие — одно сообщение в ТГ (правило «одно событие — одно сообщение»).
# Токен только в секрете TG_TOKEN; в лог его не печатаем.
import os, sys, json, re, html, urllib.request, urllib.parse, datetime

ST = 'data/watch/serverless.json'
UA = {'User-Agent': 'Mozilla/5.0 (btc-data serverless watcher)'}
DOCS = 'https://core.telegram.org/bots/serverless.md'
BLOG = 'https://telegram.org/blog'
NPM = 'https://registry.npmjs.org/@tgcloud%2fcli'
MON = 'January|February|March|April|May|June|July|August|September|October|November|December'
# слова, появление или исчезновение которых говорит о смене условий доступа
KEYS = ['available to all', 'available to everyone', 'open to all', 'open to everyone', 'now available',
        'generally available', 'general availability', 'public beta', 'closed beta', 'early access', 'waitlist',
        'get access', 'request access', 'invite', 'no longer', 'pricing', 'free tier', 'quota']


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


def plain(s):
    s = re.sub(r'<[^>]+>', ' ', s)
    s = re.sub(r'[`*_#>\[\]]', '', html.unescape(s))
    return re.sub(r'\s+', ' ', s).strip()


def docs():
    t = get(DOCS)
    low = t.lower()
    dates = {}
    for m in re.finditer(r'(' + MON + r') \d{1,2}, 20\d\d', t):
        d = m.group(0)
        if d not in dates:
            dates[d] = re.split(r'(?:' + MON + r') \d{1,2}, 20\d\d', plain(t[m.end():m.end() + 500]))[0].strip(' -:')[:260]
    keys = sorted(k for k in KEYS if k in low)
    return {'dates': dates, 'keys': keys, 'len': len(t)}


def blog():
    t = get(BLOG)
    posts = {}
    links = re.findall(r'href="(/blog/[a-z0-9\-]+)', t)
    for m in re.finditer(r'href="(/blog/[a-z0-9\-]+)', t):
        win = t[m.start():m.start() + 900]
        if 'serverless' in win.lower():
            posts[m.group(1)] = plain(win.split('>', 1)[-1])[:160]
    return {'posts': posts, 'links': len(set(links))}  # links = сколько постов видно вообще (0 = источник сломался)


def npm():
    j = json.loads(get(NPM))
    return {'latest': (j.get('dist-tags') or {}).get('latest', '')}


def send(text):
    tok = os.environ.get('TG_TOKEN', '').strip()
    chat = os.environ.get('TG_CHAT', '').strip()
    if not tok or not chat:
        print('нет TG_TOKEN или TG_CHAT — сообщение не отправлено')
        return False
    data = urllib.parse.urlencode({'chat_id': chat, 'text': text[:4000], 'parse_mode': 'HTML',
                                   'disable_web_page_preview': 'true'}).encode()
    try:
        with urllib.request.urlopen('https://api.telegram.org/bot' + tok + '/sendMessage', data=data, timeout=30) as r:
            ok = json.load(r).get('ok')
    except Exception as e:  # без адреса запроса — в нём токен
        print('ТГ: ошибка', getattr(e, 'code', type(e).__name__))
        return False
    print('ТГ: отправлено' if ok else 'ТГ: не принято')
    return bool(ok)


def major(v):
    try:
        return int(str(v).split('.')[0])
    except Exception:
        return 0


def main():
    old = json.load(open(ST)) if os.path.exists(ST) else None
    now = datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M')
    new = dict(old or {})
    got, errs = {}, []
    for name, fn in (('docs', docs), ('blog', blog), ('npm', npm)):
        try:
            got[name] = fn()
            new[name] = got[name]
        except Exception as e:
            errs.append(f'{name}: {getattr(e, "code", type(e).__name__)}')
    print('проверено', now, 'UTC; ошибки:', errs or 'нет')
    print(json.dumps(got, ensure_ascii=False, indent=1)[:3000])

    ev = []
    if old:
        if 'docs' in got and 'docs' in old:
            for d, txt in got['docs']['dates'].items():
                if d not in old['docs'].get('dates', {}):
                    ev.append(f'📄 В документации новая запись <b>{html.escape(d)}</b>: {html.escape(txt)}')
            add = [k for k in got['docs']['keys'] if k not in old['docs'].get('keys', [])]
            gone = [k for k in old['docs'].get('keys', []) if k not in got['docs']['keys']]
            if add or gone:
                ev.append('🔑 В документации поменялись слова о доступе: '
                          + ', '.join([f'+«{k}»' for k in add] + [f'−«{k}»' for k in gone]))
        if 'blog' in got and 'blog' in old:
            for p, txt in got['blog']['posts'].items():
                if p not in old['blog'].get('posts', {}):
                    ev.append(f'📰 Новый пост в блоге Telegram: https://telegram.org{p} — {html.escape(txt)}')
        if 'npm' in got and 'npm' in old:
            a, b = old['npm'].get('latest', ''), got['npm']['latest']
            if b and a != b and major(b) >= 1 > major(a):
                ev.append(f'📦 Утилита tgcloud вышла в версии {html.escape(b)} (была {html.escape(a)}) — похоже на публичный запуск')
    else:
        print('первый запуск: запомнил, сообщений не шлю')

    if ev:
        msg = ('🛰 <b>Telegram Serverless: есть новости</b>\n\n' + '\n\n'.join(ev)
               + '\n\nПроверь: @BotFather → свой бот → Serverless.\n— сторож Kairos')
        if send(msg):
            new['last_alert'] = now
        else:  # не отправилось — состояние источников не обновляем, попробуем в следующий час
            new = dict(old or {})
    if os.environ.get('TEST') == '1':
        send('🛰 Сторож Telegram Serverless работает: проверяет раз в час и напишет сюда, когда что-то поменяется.\n— Kairos')
    new['checked'] = now
    new['errors'] = errs
    os.makedirs(os.path.dirname(ST), exist_ok=True)
    keep = {k: new[k] for k in new if k != 'checked'}
    oldkeep = {k: (old or {})[k] for k in (old or {}) if k != 'checked'}
    if keep != oldkeep or not old:  # время проверки само по себе не коммитим — иначе коммит каждый час
        json.dump(new, open(ST, 'w'), ensure_ascii=False, indent=1)
        print('состояние сохранено')


if __name__ == '__main__':
    main()
