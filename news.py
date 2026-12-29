"""
Сборщик заголовков новостей (Kairos, 06.12.2026). Запускается каждые 30 минут.
Кладёт сырые заголовки в data/news_raw.json (последние 150, новые сверху).
Это НЕ проверенные новости: проверку делает Kairos раз в час и пишет data/news_verified.json.
"""
import json, os, re, time, datetime as dt, urllib.request, html
from email.utils import parsedate_to_datetime
FEEDS = {   # 27.12.2026: у каждой ленты — запасные адреса; плюс два издания (Blockworks отдаёт статьи давностью почти год — убран), чтобы праздничная тишина пяти лент не оставляла выпуск пустым
    'CoinDesk': ['https://www.coindesk.com/arc/outboundfeeds/rss/', 'https://www.coindesk.com/arc/outboundfeeds/rss/?outputType=xml'],
    'The Block': ['https://www.theblock.co/rss.xml'],
    'Cointelegraph': ['https://cointelegraph.com/rss'],
    'Decrypt': ['https://decrypt.co/feed'],
    'Bitcoin Magazine': ['https://bitcoinmagazine.com/feed'],
    'CryptoSlate': ['https://cryptoslate.com/feed/'],
    'Bitcoin.com': ['https://news.bitcoin.com/feed/'],
}
# 28.12.2026 (Shinobi_Di: «нужны не только экономические, а громкие политические — США напали на Кубу; все телеграм-каналы трубят,
# это повлияло на фондовый и крипторынок, а мы пропустили»). Мировые ленты: из них берём только громкие события — война, удар,
# ракеты, санкции, пошлины, ядерное, переворот, блокада, чрезвычайное положение (GEO). Reuters своей ленты не даёт — его заголовки
# за последний час через поиск Google News; там же раздел «Мир». Помечены cat='geo' — в ленте сайта и ТГ идут с 🌍.
WORLD = {
    'BBC World': ['https://feeds.bbci.co.uk/news/world/rss.xml'],
    'Al Jazeera': ['https://www.aljazeera.com/xml/rss/all.xml'],
    'Guardian World': ['https://www.theguardian.com/world/rss'],
    'NYT World': ['https://rss.nytimes.com/services/xml/rss/nyt/World.xml'],
    'Reuters': ['https://news.google.com/rss/search?q=when:1h+site:reuters.com&hl=en-US&gl=US&ceid=US:en'],
    'Google News World': ['https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-US&gl=US&ceid=US:en'],
}
GEO = re.compile(r'attack|airstrike|\bstrikes?\b|\bstruck\b|missile|bomb|invasion|invade|troops|\bwar\b|declares war|sanction|tariff|embargo|nuclear|\bcoup\b|ceasefire|blockade|martial law|state of emergency|terror|assassinat|government shutdown|\bdefault\b|evacuat|explosion|drone', re.I)
KEY = re.compile(r'bitcoin|btc|etf|blackrock|ibit|microstrategy|strategy|saylor|fed|fomc|powell|cpi|inflation|rate|treasury|dollar|sec|regulat|hack|exploit|quantum|stablecoin|tether|usdc|liquidat|crash|rally|whale|binance|coinbase|metaplanet', re.I)
UA = {'User-Agent': 'Mozilla/5.0 (btc-data news; personal research)'}
path = 'data/news_raw.json'
old = json.load(open(path)) if os.path.exists(path) else []
seen = {x['link'] for x in old}
OLD = {x['link']: x for x in old}
new, status, detail = [], {}, {}
def fetch(urls):
    err = None
    for u in urls:
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode('utf-8', 'replace')
        except Exception as e: err = e
    raise err
for src, urls in list(FEEDS.items()) + list(WORLD.items()):
    geo = src in WORLD
    try:
        xml = fetch(urls)
        n = tot = 0; fr = ''
        atom = not re.search(r'<item[\s>]', xml)   # 27.12: Atom-ленты (<entry>, ссылка в href, дата ISO) — как у Blockworks
        for it in re.findall(r'<entry[\s>](.*?)</entry>' if atom else r'<item[\s>](.*?)</item>', xml, re.S):
            g = lambda t: (re.search(rf'<{t}[^>]*>(.*?)</{t}>', it, re.S) or [None, ''])[1]
            title = html.unescape(re.sub(r'<!\[CDATA\[|\]\]>|<[^>]+>', '', g('title'))).strip()
            if atom:
                link = (re.search(r'<link[^>]*href="([^"]+)"', it) or [None, ''])[1].strip(); pub = (g('published') or g('updated')).strip()
                try: t = dt.datetime.fromisoformat(pub.replace('Z', '+00:00')).astimezone(dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
                except Exception: t = ''
            else:
                link = re.sub(r'<!\[CDATA\[|\]\]>', '', g('link')).strip(); pub = g('pubDate').strip()
                try: t = parsedate_to_datetime(pub).astimezone(dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
                except Exception: t = ''
            tot += 1; fr = max(fr, t)
            # 29.12.2026 (Shinobi_Di: «освещать срочные новости, а то приходят только заголовки»): у мировых лент берём ещё
            # короткое описание статьи — по нему робот пересказывает срочное. У Google News вместо описания список ссылок — пропускаем.
            desc = ''
            if geo and 'Google' not in src and src != 'Reuters':
                d_ = html.unescape(re.sub(r'<!\[CDATA\[|\]\]>', '', g('description') or g('summary')))
                mp = re.search(r'<p[^>]*>(.*?)</p>', d_, re.S)   # у Guardian в описании весь текст статьи и ссылки — берём первый абзац (лид)
                if mp: d_ = mp.group(1)
                d_ = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', d_))).strip()
                d_ = re.split(r'\s*(?:Get our breaking news|Continue reading|Sign up to)', d_)[0].strip()
                if len(d_) >= 40 and d_.lower()[:60] != title.lower()[:60]: desc = d_[:500]
            if desc and link in OLD and OLD[link].get('desc') != desc: OLD[link]['desc'] = desc   # уже было — дописываем описание
            if not title or not link or link in seen or not (GEO if geo else KEY).search(title): continue
            seen.add(link); new.append(dict({'t': t, 'src': src, 'title': title, 'link': link}, **({'cat': 'geo'} if geo else {}), **({'desc': desc} if desc else {}))); n += 1
        # 26.12.2026 (Shinobi_Di: «нам нужен результат — чтобы люди новости читали»): в статусе ещё — сколько статей отдала
        # лента и когда вышла самая свежая (UTC). «ok +0 · в ленте 30 · свежая 26.12 14:10» — просто тихо; «в ленте 0» или
        # застрявшая дата — лента молчит (блок, кэш). detail — то же числами, его читает выпуск (tools/news_note.py).
        status[src] = f'ok +{n} · в ленте {tot}' + (f' · свежая {fr[8:10]}.{fr[5:7]} {fr[11:]}' if fr else '')
        detail[src] = {'new': n, 'items': tot, 'fresh': fr}
    except Exception as e:
        code = getattr(e, 'code', None)   # 27.12: код ответа (403 — не пускают, 404 — адрес сменился)
        status[src] = f'ошибка: {type(e).__name__}' + (f' {code}' if code else ''); detail[src] = {'err': type(e).__name__ + (f' {code}' if code else '')}
allv = sorted(new + old, key=lambda x: x['t'], reverse=True)[:150]
json.dump(allv, open(path, 'w'), ensure_ascii=False, indent=0)
json.dump({'run_utc': dt.datetime.utcnow().strftime('%Y-%m-%d %H:%M'), 'feeds': status, 'detail': detail, 'new': len(new)}, open('data/news_status.json', 'w'), ensure_ascii=False)
print(status, 'новых', len(new))
