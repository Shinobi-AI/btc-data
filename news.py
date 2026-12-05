"""
Сборщик заголовков новостей (Kairos, 06.12.2026). Запускается каждые 30 минут.
Кладёт сырые заголовки в data/news_raw.json (последние 150, новые сверху).
Это НЕ проверенные новости: проверку делает Kairos раз в час и пишет data/news_verified.json.
"""
import json, os, re, time, datetime as dt, urllib.request, html
from email.utils import parsedate_to_datetime
FEEDS = {
    'CoinDesk': 'https://www.coindesk.com/arc/outboundfeeds/rss/',
    'The Block': 'https://www.theblock.co/rss.xml',
    'Cointelegraph': 'https://cointelegraph.com/rss',
    'Decrypt': 'https://decrypt.co/feed',
    'Bitcoin Magazine': 'https://bitcoinmagazine.com/feed',
}
KEY = re.compile(r'bitcoin|btc|etf|blackrock|ibit|microstrategy|strategy|saylor|fed|fomc|powell|cpi|inflation|rate|treasury|dollar|sec|regulat|hack|exploit|quantum|stablecoin|tether|usdc|liquidat|crash|rally|whale|binance|coinbase|metaplanet', re.I)
UA = {'User-Agent': 'Mozilla/5.0 (btc-data news; personal research)'}
path = 'data/news_raw.json'
old = json.load(open(path)) if os.path.exists(path) else []
seen = {x['link'] for x in old}
new, status = [], {}
for src, url in FEEDS.items():
    try:
        req = urllib.request.Request(url, headers=UA)
        xml = urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace')
        n = 0
        for it in re.findall(r'<item[\s>](.*?)</item>', xml, re.S):
            g = lambda t: (re.search(rf'<{t}[^>]*>(.*?)</{t}>', it, re.S) or [None, ''])[1]
            title = html.unescape(re.sub(r'<!\[CDATA\[|\]\]>|<[^>]+>', '', g('title'))).strip()
            link = re.sub(r'<!\[CDATA\[|\]\]>', '', g('link')).strip()
            pub = g('pubDate').strip()
            try: t = parsedate_to_datetime(pub).astimezone(dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
            except Exception: t = ''
            if not title or not link or link in seen or not KEY.search(title): continue
            seen.add(link); new.append({'t': t, 'src': src, 'title': title, 'link': link}); n += 1
        status[src] = f'ok +{n}'
    except Exception as e:
        status[src] = f'ошибка: {type(e).__name__}'
allv = sorted(new + old, key=lambda x: x['t'], reverse=True)[:150]
json.dump(allv, open(path, 'w'), ensure_ascii=False, indent=0)
json.dump({'run_utc': dt.datetime.utcnow().strftime('%Y-%m-%d %H:%M'), 'feeds': status, 'new': len(new)}, open('data/news_status.json', 'w'), ensure_ascii=False)
print(status, 'новых', len(new))
