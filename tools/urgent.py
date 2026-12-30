# СРОЧНОЕ — что считать громким (30.12.2026, 310; Shinobi_Di: «взломы, атаки хакеров, огромные перемещения у нас отслеживаются?
# подумай, что сильно может влиять»). До 30.12 срочным считалось любое слово войны в мировой ленте (в ТГ ушло «Индия просит банки
# смоделировать кибератаки»), а взломы и крупные переводы срочными быть не могли вообще. Теперь — список событий, которые
# действительно двигают рынок. Решает только то, что присылать сразу; на сигналы робота не влияет (фон).
# Проверка на истории заголовков: python3 tools/urgent.py файл.json
import re, sys, json, datetime as dt
I = re.I
SOFT = re.compile(r"\?|\blive\b|opinion|commentary|analysis|explainer|what we know|what to know|takeaways|podcast|video|photos|pictures|in maps|satellite images|the year in|biggest stories|weekly|digest|recap|and more$|: report$|\bcould\b|\bwould\b|\bmay\b|\bmight\b|simulat|drill|exercise|warns?\b|warned|threaten|risks?\b|\bplans?\b|proposal|\bafter\b.*\b(strikes?|attack)s?\b|uncover|investigat|pleads|settle|bounty|recover|prepp|breached .* before|condemn|react|criticiz|protest|oppose|defends?\b|pressured|weigh|shrug|slams|support|experts|isolated", I)
C = {'США': r"\bU\.?S\.?(?!\w)|United States|America(?:n)?\b|Trump|Pentagon", 'Китай': r'China|Chinese|Beijing', 'Тайвань': r'Taiwan\w*', 'Россия': r'Russian?|Moscow|Kremlin',
     'Украина': r'Ukrain\w+|Kyiv', 'Иран': r'Iran(?:ian)?|Tehran', 'Израиль': r'Israeli?', 'Куба': r'Cuban?|Havana', 'КНДР': r'North Korean?|Pyongyang', 'Южная Корея': r'South Korean?|Seoul',
     'Япония': r'Japan(?:ese)?|Tokyo', 'Индия': r'Indian?\b', 'Пакистан': r'Pakistani?', 'Саудовская Аравия': r'Saudi(?: Arabian?)?', 'НАТО': r'\bNATO\b', 'Польша': r'Poland|Polish', 'Финляндия': r'Finland|Finnish',
     'Прибалтика': r'Estonian?|Latvian?|Lithuanian?', 'Венесуэла': r'Venezuelan?', 'Мексика': r'Mexic\w+', 'Катар': r'Qatari?', 'ОАЭ': r'\bUAE\b|Emirat\w+', 'Турция': r'Turkey|Turkish|Türkiye', 'Германия': r'Germany?', 'Франция': r'France|French', 'Британия': r'\bUK\b|Britain|British'}
ANY = '(?:' + '|'.join(C.values()) + ')'
HIT = r"(?:has |have )?(?:launch(?:es|ed)? |carr(?:ies|ied) out |conduct(?:s|ed)? )?(?:(?:military|air|missile|major|massive|new|drone) ?)*(?:strikes? (?:on|against|in)|strikes?|struck|attacks? on|attacks?|attacked|bombs|bombed|bombing of|invades|invaded|invasion of|declares? war on|declared war on)"
WAR = re.compile(rf"({ANY})(?:'s|’s)?\s+(?:forces\s+|military\s+|troops\s+)?{HIT}\s+(?:\w+\s+){{0,3}}?({ANY})", I)
BIG = r'Binance|Coinbase|Bybit|OKX|Kraken|Bitget|KuCoin|Gemini|Crypto\.com|Upbit|Bithumb|Bitfinex|Bitstamp|Robinhood|BitGo|Tether|Circle|Ledger|Lido|Aave|Uniswap|Hyperliquid|MakerDAO|Sky|Ethereum|Solana|Fireblocks'
HACKW = r"\bhack(?:ed|s)?\b|exploit(?:ed|s)?\b|drain(?:ed|s)|\bheist\b|\bstol(?:e|en)\b|breached"
def usd(t):
    v = 0
    for a, u in re.findall(r'\$\s?([\d,.]+)\s*(trillion|billion|million|bn|tn|[bmt])\b', t, I):
        try: x = float(a.replace(',', '').rstrip('.'))
        except ValueError: continue
        v = max(v, x * {'t': 1e12, 'b': 1e9, 'm': 1e6}[u[0].lower()])
    return v
def _c(s): return next((k for k, r in C.items() if re.fullmatch(r, s, I)), s)
PERIOD = re.compile(r'\bQ[1-4]\b|\bin 20\d\d\b|record|this year|last year|per year|annual|monthly|months\b|(?:a|this|last|per) (?:month|week)\b|weekly|total', I)
def classify(t):
    """заголовок → (вид, ключ события, подпись) или None"""
    if SOFT.search(t): return None
    m = WAR.search(t)
    if m and _c(m[1]) != _c(m[2]): return 'war', 'war:' + '-'.join(sorted((_c(m[1]), _c(m[2])))), 'удар по стране'
    if re.search(r'declares? war|nuclear (?:strike|attack|weapon used|detonat\w+|test\b)|martial law (?:declared|imposed)|declares? martial law|(?:closes?|closed|blockades?|shuts?) (?:the )?(?:Strait of )?Hormuz|blockades? (?:of )?Taiwan', t, I): return 'war', 'war2:' + re.search(r'war|nuclear|martial|Hormuz|Taiwan', t, I)[0].lower(), 'война'
    v = usd(t)
    if re.search(HACKW, t, I) and not PERIOD.search(t):
        n = re.search(BIG, t, I)
        if v >= 50e6 or (n and v == 0 and re.search(rf'(?:{BIG})\b.{{0,40}}(?:{HACKW})', t, I) and re.search(r'confirm|hit|suffer|hacked|halt', t, I)):
            return 'hack', 'hack:' + (n[0].lower() if n else re.sub(r'\W+', '', t.split()[0]).lower()), 'взлом'
    if v >= 1e9 and re.search(r'\bmoves?\b|\bmoved\b|transfer(?:s|red)\b|sends?\b|\bsells?\b|dumps?\b', t, I) and re.search(r'mt\.? ?gox|government|dormant|whale|satoshi|wallets?\b|unknown', t, I) and re.search(r'bitcoin|btc|ether', t, I) and not PERIOD.search(t):
        n = re.search(r'mt\.? ?gox|government|satoshi|dormant|whale', t, I); return 'move', 'move:' + (re.sub(r'\W', '', n[0].lower()) if n else 'wallet'), 'огромный перевод'
    if re.search(rf'(?:{BIG})\b.{{0,30}}(?:halts?|suspends?|freez\w+|pauses?|stops?)\b.{{0,20}}(?:withdrawals|trading|redemptions)|(?:{BIG})\b.{{0,30}}(?:files? for bankruptcy|insolven\w+)', t, I): return 'stop', 'stop:' + re.search(BIG, t, I)[0].lower(), 'биржа остановилась'
    if re.search(r'\b(?:USDT|USDC|Tether|Circle)\b.{0,40}(?:depeg\w*|loses? (?:its )?(?:dollar )?peg|off peg)', t, I): return 'peg', 'peg', 'стейблкоин потерял доллар'
    if re.search(r'emergency (?:rate|cut|meeting).{0,40}\b(?:Fed|FOMC|Federal Reserve)\b|\b(?:Fed|FOMC|Federal Reserve)\b.{0,40}(?:emergency|unscheduled) (?:rate|cut|meeting)|Fed(?:eral Reserve)? chair\w*.{0,30}(?:resigns|fired|ousted|steps down)|(?:fires|ousts) (?:the )?Fed(?:eral Reserve)? chair|\bU\.?S\.? (?:defaults|debt default)', t, I): return 'fed', 'fed', 'ФРС и доллар'
    if re.search(r'\bbank\b.{0,40}(?:collapses|collapsed|fails\b|seized by|placed in receivership)|regulators (?:seize|close|shut)\w* .{0,40}\bbank', t, I): return 'bank', 'bank', 'крах банка'
    if v >= 1e9 and re.search(r'liquidat(?:ions|ed)', t, I) and not PERIOD.search(t): return 'crash', 'crash', 'обвал'
    p = re.search(r'\b(?:bitcoin|btc)\b.{0,25}(?:crash\w*|plung\w+|tumbl\w+|plummet\w*|soars?|surges?|jumps?).{0,15}?(\d+(?:\.\d+)?)%', t, I)
    if p and float(p[1]) >= 10 and not PERIOD.search(t): return 'crash', 'crash', 'резкое движение цены'
    if re.search(r"^(?:\bU\.?S\.?|China|EU|European Union|India|Senate|Congress)\s+(?:bans?|outlaws?) .{0,20}(?:bitcoin|crypto|stablecoins)", t, I): return 'ban', 'ban', 'запрет'
    if re.search(r'quantum.{0,40}(?:breaks|cracks|broke|cracked) .{0,20}(?:bitcoin|ECDSA|secp256k1|256-bit)', t, I): return 'quantum', 'quantum', 'квантовый взлом'
    return good(t, v)
# 30.12 (311; Shinobi_Di: «важно как негативные, так и позитивные, но чтобы не спамить») — хорошие события того же масштаба
LAWM = r'(?:crypto|bitcoin|digital[- ]asset|stablecoin|CLARITY|market structure)'
def good(t, v):
    m = re.search(rf"({ANY})\W+(?:and\W+)?({ANY})\b.{{0,40}}\b(?:sign|agree|reach|strike|announce|seal|declare)\w*\b.{{0,30}}(?:ceasefire|truce|peace (?:deal|agreement|treaty|accord)|trade (?:deal|agreement))", t, I) \
        or re.search(rf"(?:ceasefire|truce|peace (?:deal|agreement|treaty|accord)|trade (?:deal|agreement)) (?:between|with) (?:the )?({ANY})\W+and\W+(?:the )?({ANY})\b.{{0,30}}(?:signed|agreed|reached|takes effect|begins)", t, I)
    if m and _c(m[1]) != _c(m[2]) and not re.search(r"holiday|temporary|planned|prisoner|swap|ahead of|won't|not |reject|violat|broke|collapse|hours?\b|\bdays?\b", t, I): return 'peace', 'peace:' + '-'.join(sorted((_c(m[1]), _c(m[2])))), 'мир или торговая сделка'
    if v >= 1e9 and re.search(r'\b(?:buys?|bought|acquires?|acquired|purchases?|purchased|adds?|added)\b.{0,40}(?:bitcoin|btc)', t, I) and not PERIOD.search(t) and not re.search(r'unrealized|despite|buyback|loss|option', t, I): return 'buy', 'buy:' + re.sub(r'\W', '', t.split()[0]).lower(), 'огромная покупка'
    if re.search(rf"({ANY}|EU|Germany|Brazil|Treasury|central bank)\b.{{0,40}}(?:buys?|bought|creates?|establishes|launches|approves|adopts)\b.{{0,25}}(?:strategic bitcoin reserve|bitcoin reserve|bitcoin as (?:legal tender|a reserve))", t, I): return 'state', 'state', 'государство берёт биткоин'
    if re.search(rf"\b(?:Senate|House|Congress|EU Parliament|European Parliament)\b\s+(?:votes to |approves?|passes|passed|clears?)\b.{{0,60}}{LAWM}|\b(?:Trump|president)\b.{{0,12}}\bsigns?\b.{{0,60}}{LAWM}|{LAWM}.{{0,40}}(?:signed into law|becomes law|passes (?:the )?(?:Senate|House|Congress))", t, I) and not re.search(r'committee|panel|commissioner|state senate', t, I): return 'law', 'law', 'важный закон для крипты'
    if re.search(rf"\b(?:China|India|Russia|South Korea|UK|Japan)\b.{{0,15}}(?:lifts?|ends?|scraps?|reverses?)\b.{{0,20}}\bban\b.{{0,20}}(?:crypto|bitcoin)|(?:lifts?|ends?|scraps?)\b.{{0,12}}(?:crypto|bitcoin).{{0,10}}\bban\b", t, I): return 'unban', 'unban', 'сняли запрет'
    if v >= 1e9 and re.search(r'\bETFs?\b.{0,60}\binflows?\b|\binflows?\b.{0,60}\bETFs?\b', t, I) and re.search(r'bitcoin|btc|spot', t, I) and re.search(r'dai(?:ly|y)|single[- ]day|one[- ]day|in a day|record', t, I) and not re.search(r'weekly|month|year|\bweeks?\b|\b20\d\d\b|outflow', t, I): return 'flow', 'flow', 'рекордный приток в ETF'
    if re.search(r'\b(?:bitcoin|btc)\b.{0,40}\b(?:hits?|sets?|reaches|breaks?|surges? to|soars? to|climbs? to|notches|smashes)\b.{0,30}(?:all[- ]time high|record high|new record|new high)', t, I) and not re.search(r'difficulty|hash|fear|dominance|open interest|hacks?', t, I): return 'ath', 'ath', 'новый максимум биткоина'
    return None
GOOD = {'peace', 'buy', 'state', 'law', 'unban', 'flow', 'ath'}; BAD = {'war', 'hack', 'stop', 'peg', 'bank', 'ban', 'quantum'}
def mark(kind, titles):
    """знак: 🟢 обычно хорошо для рынка, 🔴 обычно плохо, ⚪ бывает по-разному (переводы, ФРС)"""
    if kind == 'crash': return '🟢' if any(re.search(r'soar|surg|jump', t, I) for t in titles) else '🔴'
    return '🟢' if kind in GOOD else '🔴' if kind in BAD else '⚪'
# первоисточнику с именем верим одному, но подписываем «пока один источник»; войне — только два издания (там больше шума)
TRUST = {'Reuters', 'BBC World', 'The Block', 'CoinDesk'}
COOL = {'war': 14, 'hack': 14, 'move': 3, 'stop': 7, 'peg': 3, 'crash': 2, 'peace': 14, 'buy': 7, 'state': 7, 'law': 5, 'flow': 7, 'ath': 14}   # дней тишины по тому же событию
def events(raw, now, hours=6):
    """свежие заголовки → [{kind,key,label,items,single}] — по ключу события, самое старое первым"""
    G = {}
    for r in sorted(raw, key=lambda r: r.get('t') or ''):
        if not r.get('t') or not 0 <= (now - dt.datetime.strptime(r['t'], '%Y-%m-%d %H:%M')).total_seconds() <= hours * 3600: continue
        k = classify(r['title']); strict = bool(k)
        if not k:   # «мир осуждает удар США по Кубе» — не повод для срочного, но подтверждение от второго издания
            m = WAR.search(r['title'])
            if not m or '?' in r['title'] or re.search(r'could|would|may|might|threat|warn|simulat|plan', r['title'], I) or _c(m[1]) == _c(m[2]): continue
            k = ('war', 'war:' + '-'.join(sorted((_c(m[1]), _c(m[2])))), 'удар по стране')
        # Reuters приходит и через Google News — это одно издание, не два
        s = 'Reuters' if r['title'].endswith('- Reuters') else r['title'].rsplit(' - ', 1)[-1] if r['src'] == 'Google News World' and ' - ' in r['title'] else r['src']
        g = G.setdefault(k[1], {'kind': k[0], 'key': k[1], 'label': k[2], 'items': [], 'pub': set(), 'strict': False}); g['strict'] |= strict; g['items'].insert(0, r) if strict and not any(classify(i['title']) for i in g['items']) else g['items'].append(r); g['pub'].add(s)
    return [dict(g, single=len(g['pub']) < 2) for g in G.values() if g['strict'] and (len(g['pub']) >= 2 or (g['kind'] not in ('war', 'peace') and (g['pub'] & TRUST or any(re.search(r'\bconfirms?\b', i['title'], I) for i in g['items']))))]
def pick(raw, seen, now, quiet=False):
    """новые громкие события. seen {ключ: [начало эпизода, последнее упоминание, отправлено]}: пока о событии пишут, эпизод длится —
    идущая война или старый взлом не повторяются; новый эпизод — только после COOL дней тишины"""
    f = '%Y-%m-%d %H:%M'; ns = now.strftime(f); out = []
    for r in sorted(raw, key=lambda r: r.get('t') or ''):
        k = classify(r['title']) if r.get('t') and r['t'] <= ns else None
        if not k: continue
        e = seen.get(k[1])
        if not e or (dt.datetime.strptime(r['t'], f) - dt.datetime.strptime(e[1], f)).total_seconds() >= COOL.get(k[0], 7) * 86400: seen[k[1]] = [r['t'], r['t'], quiet]
        elif r['t'] > e[1]: e[1] = r['t']
    for e in events(raw, now):
        x = seen.get(e['key'])
        if x and not x[2] and (now - dt.datetime.strptime(x[0], f)).total_seconds() <= 12 * 3600: x[2] = True; out.append(e)
    return out
if __name__ == '__main__':
    A = [x for x in json.load(open(sys.argv[1])) if x.get('t')]; seen = {}
    t = dt.datetime.strptime(min(x['t'] for x in A), '%Y-%m-%d %H:%M'); end = dt.datetime.strptime(max(x['t'] for x in A), '%Y-%m-%d %H:%M') + dt.timedelta(hours=1)
    while t <= end:
        for e in pick(A, seen, t): print('СРОЧНО', mark(e['kind'], [i['title'] for i in e['items']]), t.strftime('%d.%m %H:%M'), e['kind'], e['key'], '| один источник' if e['single'] else '| ' + ', '.join(sorted(e['pub'])), '|', e['items'][0]['title'][:120])
        t += dt.timedelta(minutes=30)
    print('— все совпавшие заголовки:')
    for x in A:
        k = classify(x['title'])
        if k: print('  ', x['t'][5:], x['src'][:14], k[1], '|', x['title'][:130])
