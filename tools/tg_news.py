# Каждый час: новые ПОДТВЕРЖДЁННЫЕ Kairos новости → одним сообщением в Telegram (06.12.2026).
# Проверку на подлинность делает Kairos (сверка с первоисточниками) и пишет в data/news_verified.json; этот скрипт только отправляет.
import os, sys, json, urllib.request, urllib.parse, urllib.error, html as H
T = os.environ.get('TG_TOKEN', '').strip()
if not T: print('нет TG_TOKEN'); sys.exit(0)
API = f'https://api.telegram.org/bot{T}/'
KB='{"inline_keyboard":[[{"text":"📊 Открыть карту","url":"https://shinobi-ai.github.io/btc-data/"}]]}'
def call(m, d): 
    with urllib.request.urlopen(API + m, data=urllib.parse.urlencode(d).encode(), timeout=30) as r: return json.load(r)
chat = os.environ.get('TG_CHAT', '').strip() or (open('.tg/chat').read().strip() if os.path.exists('.tg/chat') else '')
if not chat: print('нет chat_id — сначала tg-shots'); sys.exit(0)
# 17.12.2026: в Telegram новости уходят тремя выпусками (tools/tg_shot.py: утро/обед/вечер, со скрином и кнопкой).
# Здесь каждый час только собираем ленту data/news_tg.json (она же лента сайта); TG_SEND=1 — старое поведение (сразу в ТГ).
SEND = os.environ.get('TG_SEND', '1') == '1'
SF = '.tgn/sent.json'; sent = set(json.load(open(SF))) if os.path.exists(SF) else None
items = json.load(open('data/news_verified.json')).get('items', [])
# АВТОПРОВЕРКА без Kairos (10.12.2026): событие считается подтверждённым, если о нём независимо пишут 2+ разных издания
# (совпадают ключевые слова и числа в заголовках за последние 8 часов). Это не сверка с первоисточником — так и подписано.
import re, datetime as dt
STOP=set('with from that this will after amid into over says said than have been more what when your their about could would which while where just also only bitcoin btc crypto price prices market markets'.split())
# 26.12.2026 (Shinobi_Di: «нам нужен результат — чтобы люди новости читали»): фильтр выпуска был уже фильтра сборщика (news.py KEY) —
# заголовки про доллар, стейблкоины, китов, Binance/Coinbase, обвал и ралли сборщик брал, а сюда они не проходили. Теперь здесь
# всё, что берёт сборщик, плюс свои слова (jobs, nfp, payroll, tariff). Меняешь KEY в news.py — дополни и эту строку.
REL=re.compile(r'bitcoin|btc|etf|blackrock|ibit|microstrategy|strategy|saylor|fed|fomc|powell|cpi|inflation|rate|treasury|dollar|sec|regulat|hack|exploit|quantum|stablecoin|tether|usdc|liquidat|crash|rally|whale|binance|coinbase|metaplanet|jobs|nfp|payroll|tariff', re.I)
# 28.12.2026: громкие политические события из мировых лент (news.py WORLD/GEO) — тоже проходят в ленту
REL=re.compile(REL.pattern+r'|attack|airstrike|\bstrikes?\b|\bstruck\b|missile|bomb|invasion|invade|troops|\bwar\b|sanction|tariff|embargo|nuclear|\bcoup\b|ceasefire|blockade|martial law|state of emergency|terror|assassinat|government shutdown|evacuat|explosion|drone',re.I)
def toks(t): return {w for w in re.findall(r"[a-z]{4,}|\d+(?:\.\d+)?[kmb%]?", t.lower()) if w not in STOP}
raw=json.load(open('data/news_raw.json'))
now=dt.datetime.utcnow(); fresh=[r for r in raw if r.get('t') and (now-dt.datetime.strptime(r['t'],'%Y-%m-%d %H:%M')).total_seconds()<24*3600 and REL.search(r['title'])]
clusters=[]
for r in fresh:
    T=toks(r['title'])
    for c in clusters:
        if len(T & c['T'])>=3 or (T and len(T & c['T'])/len(T | c['T'])>=0.34): c['items'].append(r); c['T']|=T; break
    else: clusters.append({'T':set(T),'items':[r]})
auto=[c for c in clusters if len({i['src'] for i in c['items']})>=2]
# одна публикация — тоже шлём, но с пометкой #не_проверено и названием источника (автономно, без Kairos)
single=[c for c in clusters if len({i['src'] for i in c['items']})==1]
def ru(lines):
    # перевод заголовков на русский через GitHub Models (бесплатно с GITHUB_TOKEN); не вышло — оставляем оригинал
    tok=os.environ.get('GH_MODELS','')
    if not tok or not lines: return lines
    body={'temperature':0,'messages':[{'role':'system','content':'Переведи каждую строку на русский, сохрани числа и названия. Верни ровно столько же строк, без нумерации.'},{'role':'user','content':'\n'.join(lines)}]}
    # 27.12.2026: старый адрес Azure умер (DNS), models.github.ai с прежней версией заголовка отвечал не-JSON — 15 заголовков
    # застряли «отложенными». Перебираем версии API и модели, при сбое печатаем код и начало ответа, чтобы было видно, что не так.
    url='https://models.github.ai/inference/chat/completions'
    for ver in ('2026-03-10','2022-11-28'):
        for model in ('openai/gpt-4.1-mini','openai/gpt-4o-mini','openai/gpt-4.1-nano'):
            raw_=''
            try:
                req=urllib.request.Request(url,data=json.dumps(dict(body,model=model)).encode(),method='POST',
                  headers={'Authorization':'Bearer '+tok,'Content-Type':'application/json','Accept':'application/vnd.github+json','X-GitHub-Api-Version':ver})
                rs=urllib.request.urlopen(req,timeout=60);raw_=rs.read().decode('utf-8','replace')
                out=[o.strip() for o in json.loads(raw_)['choices'][0]['message']['content'].strip().split('\n') if o.strip()]
                if len(out)==len(lines): print('перевод:',model,ver);return out
                print('перевод: другое число строк',model,ver)
            except urllib.error.HTTPError as e:
                print('перевод не вышел:',model,ver,e.code,e.read()[:200])
            except Exception as e:
                print('перевод не вышел:',model,ver,type(e).__name__,e,repr(raw_[:160]))
    # запасной путь (11.12.2026: Google отвечал 429 — слишком много запросов с адресов GitHub):
    # 1) Google одним запросом на все строки, до 3 попыток с паузой; 2) MyMemory (бесплатно, без ключа)
    import time
    q='\n'.join(lines)
    for att in range(3):
        try:
            u='https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=ru&dt=t&q='+urllib.parse.quote(q)
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=20))
            out=[o.strip() for o in ''.join(x[0] for x in r[0] if x and x[0]).split('\n') if o.strip()]
            if len(out)==len(lines): return out
            break
        except Exception as e: print('перевод Google, попытка',att+1,':',e);time.sleep(8*(att+1))
    try:
        out=[]
        for l in lines:
            u='https://api.mymemory.translated.net/get?langpair=en|ru&q='+urllib.parse.quote(l[:480])
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=20))
            t=(r.get('responseData') or {}).get('translatedText') or ''
            if not t or 'MYMEMORY WARNING' in t.upper():raise RuntimeError(t[:80] or 'пусто')
            out.append(t)
        if len(out)==len(lines): return out
    except Exception as e: print('перевод MyMemory не вышел:',e)
    return lines
# 29.12.2026 СРОЧНОЕ С ПЕРЕСКАЗОМ (Shinobi_Di: «можешь хотя бы немножко освещать такие срочные новости, а то приходят только
# заголовки»). По заметкам изданий (заголовок + описание из news.py) GitHub Models пишет 2–4 предложения: что случилось, где, кто,
# что заявляют стороны. Строго только факты из заметок — без оценок и прогнозов; подписано «пересказ робота, Kairos не проверял».
# Модель не ответила — переводим описания статей; описаний нет — шлём как раньше, одним заголовком.
HARD = re.compile(r'attack|airstrike|\bstrikes?\b|\bstruck\b|missile|bomb|invasion|invade|\bwar\b|nuclear|\bcoup\b|martial law|blockade', re.I)
def gm(messages):
    tok = os.environ.get('GH_MODELS', '')
    if not tok: return ''
    for ver in ('2026-03-10', '2022-11-28'):
        for model in ('openai/gpt-4.1-mini', 'openai/gpt-4o-mini'):
            try:
                req = urllib.request.Request('https://models.github.ai/inference/chat/completions', method='POST',
                    data=json.dumps({'model': model, 'temperature': 0, 'messages': messages}).encode(),
                    headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json', 'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': ver})
                out = json.loads(urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace'))['choices'][0]['message']['content'].strip()
                if out: print('пересказ:', model, ver); return out
            except Exception as e: print('пересказ не вышел:', model, ver, type(e).__name__, str(e)[:120])
    return ''
BADT = re.compile(r'\blive\b|opinion|commentary|analysis|explainer|what we know|what to know|takeaways|\?|podcast|video|watch|photos|pictures|satellite images', re.I)
def ledes(c):
    # заметки сюжета по порядку: сначала свежая главная (первая в сюжете, если это прямое сообщение о событии), дальше —
    # прямые сообщения (слова удара/войны в заголовке) из Reuters → BBC → Al Jazeera → Guardian → NYT; не трансляции, не мнения, не «почему?»
    pri = {'Reuters': 0, 'BBC World': 1, 'Al Jazeera': 2, 'Guardian World': 3, 'NYT World': 4}
    its = [i for i in c['items'] if i.get('desc') and not BADT.search(i['title'])]
    hard = sorted([i for i in its if HARD.search(i['title'])], key=lambda i: (pri.get(i['src'], 9), i.get('t', '')))
    i0 = c['items'][0]
    if i0 in hard: hard.remove(i0); hard.insert(0, i0)
    return hard or sorted(its, key=lambda i: (pri.get(i['src'], 9), i.get('t', '')))
def lede(c):
    L = ledes(c); return L[0] if L else None
def cut(t, n):
    t = re.sub(r'\s+', ' ', t).strip()
    if len(t) <= n: return t
    k = max(t.rfind('. ', 0, n), t.rfind('! ', 0, n))
    return t[:k + 1] if k > n // 3 else t[:n].rsplit(' ', 1)[0] + '…'
def brief(c):
    """→ (текст, подпись) или ('', '')"""
    its = c['items'][:6]
    notes = '\n'.join(f"[{i['src']}] {i['title']}" + (f" — {i['desc']}" if i.get('desc') else '') for i in its)
    sysm = ('Ты выпускающий редактор срочных новостей. По заметкам изданий ниже напиши по-русски 2–4 коротких предложения: '
            'что произошло, где, кто это сделал и что заявляют стороны. Пиши ТОЛЬКО то, что прямо есть в заметках: ничего не '
            'добавляй от себя, без оценок, прогнозов и советов. Если издания расходятся — так и скажи. Числа, имена и названия '
            'сохраняй. Только сплошной текст, без заголовка, списков и ссылок.')
    t = gm([{'role': 'system', 'content': sysm}, {'role': 'user', 'content': notes}])
    if t: return cut(t, 700), 'Пересказ робота по заметкам изданий — Kairos ещё не проверял.'
    # модель молчит — берём начало главной заметки (её собственный лид) и переводим
    LL = ledes(c)
    if LL:
        cl = lambda x: cut(re.split(r'\s*(?:Get our breaking news|Continue reading|Sign up to)', x['desc'])[0], 330)
        pick = [LL[0]]
        for x in LL[1:]:   # вторая заметка — из другого издания и о другом (другая сторона, другой факт)
            if x['src'] != LL[0]['src'] and len(toks(x['desc']) & toks(LL[0]['desc'])) / max(1, len(toks(x['desc']))) < 0.5: pick.append(x); break
        ds = [cl(x) for x in pick]; tr = ru(ds)
        if tr and len(tr) == len(ds) and tr != ds:
            dot = lambda x: x.strip() + ('' if x.strip()[-1:] in '.!?…»"' else '.')
            txt = dot(tr[0]) + (f" {pick[1]['src']}: {dot(tr[1])}" if len(pick) > 1 else '')
            return cut(txt, 650), 'Кратко — по заметкам ' + ' и '.join(x['src'] for x in pick) + ', перевод робота; Kairos ещё не проверял.'
    return '', ''
# проба без отправки: URGENT_TEST=1 — пересказ для свежих громких сюжетов (даже уже отправленных) только в журнал запуска
if os.environ.get('URGENT_TEST') == '1':
    for c in [c for c in auto if any(i.get('cat') == 'geo' for i in c['items']) and any(HARD.search(i['title']) for i in c['items'])][:3]:
        print('ПРОБА · сюжет:', c['items'][0]['title'][:120], '| источников', len({i['src'] for i in c['items']}), '| с описанием', sum(1 for i in c['items'] if i.get('desc')))
        L_ = lede(c); print('ПРОБА · главная заметка:', (L_['src'] + ' | ' + L_['title'][:100]) if L_ else '—')
        bf_, how_ = brief(c); print('ПРОБА · текст:', bf_ or '(пусто — ушёл бы один заголовок)', '|', how_)
    sys.exit(0)
ok = [n for n in items if str(n.get('verdict', '')).lower() in ('правда', 'подтверждено')]
key = lambda n: n.get('link') or n.get('title')
if sent is None:  # первый запуск: запоминаем, что уже было, ничего не шлём
    sent = {key(n) for n in ok} | {i['link'] for c in auto+single for i in c['items']}; print('первый запуск, запомнил', len(sent))
else:
    # 13.12.2026 «новости повторяются»: защита от повторов в два слоя.
    # 1) Ссылки уже отправленного берём и из ленты data/news_tg.json (она в git — не теряется, как кэш Actions).
    try: _tg = json.load(open('data/news_tg.json'))
    except Exception: _tg = []
    for e_ in _tg:
        for s_ in e_.get('src', []):
            if len(s_) > 1 and s_[1]: sent.add(s_[1])
    # 2) Тот же СЮЖЕТ другими словами/с другого сайта — тоже повтор: сравниваем ключевые слова с уже отправленным (англ. заголовки).
    HIST = [toks(r['title']) for r in raw if r.get('link') in sent] + [toks(e_['en']) for e_ in _tg if e_.get('en')]
    _sim = lambda T, h: bool(T and h) and ((len(T & h) >= 3 and len(T & h) / len(T | h) >= 0.25) or len(T & h) / len(T | h) >= 0.5)
    seen_topic = lambda T: any(_sim(T, h) for h in HIST)
    new = [n for n in ok if key(n) not in sent and not seen_topic(toks(n.get('title', '')))][:8]
    newauto = [c for c in auto if not any(i['link'] in sent for i in c['items']) and not seen_topic(c['T'])][:6]
    newsingle = [c for c in single if not any(i['link'] in sent for i in c['items']) and not seen_topic(c['T'])][:5]
    # внутри одной отправки тоже без повторов: проверенное Kairos важнее авто-кластера про то же самое
    _nT = [toks(n.get('title', '')) for n in new]
    newauto = [c for c in newauto if not any(_sim(c['T'], h) for h in _nT)]
    newsingle = [c for c in newsingle if not any(_sim(c['T'], h) for h in _nT)]
    # переводим один раз; если перевод не вышел — такие новости откладываем до следующего запуска (не шлём по-английски)
    _o = lambda L: [c['items'][0]['title'] for c in L]
    TA = ru(_o(newauto)) if newauto else []
    if newauto and TA == _o(newauto): print('перевод не вышел — авто-новости отложены'); newauto, TA = [], []
    TS = ru(_o(newsingle)) if newsingle else []
    if newsingle and TS == _o(newsingle): print('перевод не вышел — новости из одного источника отложены'); newsingle, TS = [], []
    # 28.12.2026 СРОЧНО (Shinobi_Di: «если что-то совсем громкое, вроде удара по стране — слать сразу сообщение»). 30.12 (310): что громкое,
    # решает tools/urgent.py — война, взлом, огромный перевод, остановка биржи, стейблкоин, ФРС, банк, обвал. Смотрим всю свежую ленту, а не
    # только новые сюжеты: раньше заметка одного издания уходила в ленту, и второе подтверждение уже не делало её срочной. До 3 в сутки.
    UNOTE = {}
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import urgent
        os.makedirs('.tgn', exist_ok=True); now_ = now.strftime('%Y-%m-%d %H:%M')
        UF = '.tgn/urgent.json'; U = json.load(open(UF)) if os.path.exists(UF) else {}
        SN = '.tgn/urgent_seen.json'; first = not os.path.exists(SN); SEEN = {} if first else json.load(open(SN))
        day = now_[:10]; U = {k: v for k, v in U.items() if k >= (now - dt.timedelta(days=3)).strftime('%Y-%m-%d')}
        for e in urgent.pick(raw, SEEN, now, quiet=first):   # первый запуск — только запоминаем, что уже идёт
            if len(U.get(day, [])) >= 3: print('срочное: лимит 3 в сутки'); break
            c = {'items': e['items']}; h0 = e['items'][0]
            t2 = ru([h0['title']]); t = t2[0] if t2 else h0['title']
            bf, how = brief(c) if any(i.get('desc') for i in c['items']) else ('', '')
            for i in c['items']:
                if bf: UNOTE[i['title']] = bf
            srcs = sorted({i['src'] for i in c['items']})
            txt = (f"⚡ <b>СРОЧНО</b> {urgent.mark(e['kind'], [i['title'] for i in e['items']])} <b>{H.escape(e['label'])}</b>\n<b>{H.escape(t)}</b>\n" + (f"{H.escape(bf)}\n" if bf else '') + ' · '.join(f"<a href=\"{H.escape(next(i['link'] for i in c['items'] if i['src']==s_))}\">{H.escape(s_)}</a>" for s_ in srcs)
                   + ("\n<i>Пока один источник — ждём подтверждения.</i>" if e['single'] else '') + (f"\n<i>{H.escape(how)}</i>" if bf else '')
                   + "\n<i>🟢 обычно хорошо для рынка, 🔴 плохо, ⚪ по-разному. Это фон, не сигнал — учебный робот входит только по ★.</i>")
            r_ = call('sendMessage', {'chat_id': chat, 'text': txt, 'parse_mode': 'HTML', 'disable_web_page_preview': 'true', 'reply_markup': KB}) if os.environ.get('TG_URGENT', '1') == '1' else {'ok': 'выкл'}
            print('срочное:', e['key'], t[:80], r_.get('ok')); U.setdefault(day, []).append(h0['title'][:120])
        json.dump(U, open(UF, 'w'), ensure_ascii=False); json.dump(SEEN, open(SN, 'w'), ensure_ascii=False)
    except Exception as e_: print('срочное: ошибка', type(e_).__name__, e_)
    if new or newauto or newsingle:
        L = ['📰 <b>KAIROS · новости</b>', '']
        for n in new:
            L.append(f"• <b>{H.escape(n.get('title_ru') or n.get('title', ''))}</b>")
            if n.get('note'): L.append(f"  <i>{H.escape(n['note'][:300])}</i>")
            L.append(f"  #проверено_Kairos · {H.escape(n.get('t', ''))} · <a href=\"{H.escape(n.get('link', ''))}\">{H.escape(n.get('src', ''))}</a>")
        if newauto:
            tr = TA
            L += ['', '✅ <b>Совпадает в 2+ изданиях</b> <i>(автопроверка робота)</i>', '']
            for c, t in zip(newauto, tr):
                srcs = sorted({i['src'] for i in c['items']})
                L.append(f"• {H.escape(t)}")
                L.append('  #подтверждено_СМИ · ' + ' · '.join(f"<a href=\"{H.escape(next(i['link'] for i in c['items'] if i['src']==s_))}\">{H.escape(s_)}</a>" for s_ in srcs))
        if newsingle:
            tr = TS
            L += ['', '⚪ <b>Пока один источник</b> <i>(не проверено — читать осторожно)</i>', '']
            for c, t in zip(newsingle, tr):
                i0 = c['items'][0]
                L.append(f"• {H.escape(t)}")
                L.append(f"  #не_проверено · источник: <a href=\"{H.escape(i0['link'])}\">{H.escape(i0['src'])}</a>")
        L += ['', '<i>#проверено_Kairos — я сверил с первоисточником; #подтверждено_СМИ — робот нашёл одно событие в 2+ изданиях, без меня; #не_проверено — пока пишет только один источник. Вход — только по ★ на карте.</i>']
        # Телеграм режет сообщения длиннее 4096 знаков — делим по строкам; кнопка — под последней частью
        parts, cur = [], ''
        for ln in L:
            if len(cur) + len(ln) + 1 > 3800 and cur: parts.append(cur); cur = ''
            cur += ln + '\n'
        parts.append(cur)
        r = {'ok': 'в ТГ не шлём — уйдёт в ближайший выпуск'}
        for k, p in enumerate(parts if SEND else []):
            d_ = {'chat_id': chat, 'text': p, 'parse_mode': 'HTML', 'disable_web_page_preview': 'true'}
            if k == len(parts) - 1: d_['reply_markup'] = KB
            r = call('sendMessage', d_)
        print('в ленту', len(new) + len(newauto) + len(newsingle), '| в ТГ сразу:', SEND, r.get('ok'))
        # ЛЕНТА ДЛЯ СТРАНИЦЫ — то же, что ушло в Телеграм (11.12.2026: «новости на сайте не синхронны с ТГ»)
        now_ = __import__('datetime').datetime.utcnow().strftime('%Y-%m-%d %H:%M')
        # 26.12.2026: у проверенных Kairos 't' — время статьи (часто раньше прошлого выпуска), поэтому выпуск их не видел.
        # 'add' — когда запись попала в ленту; по нему tools/tg_shot.py выбирает новости окна.
        FE = []
        for n in new: FE.append({'t': n.get('t') or now_, 'tag': 'проверено_Kairos', 'title': n.get('title_ru') or n.get('title', ''), 'note': n.get('note', ''), 'en': n.get('title', ''), 'src': [[n.get('src', ''), n.get('link', '')]]})
        if newauto:
            for c, t in zip(newauto, TA):
                FE.append({'t': now_, 'tag': 'подтверждено_СМИ', 'title': ('🌍 ' if any(i.get('cat') == 'geo' for i in c['items']) else '') + t, 'en': c['items'][0]['title'], 'src': [[s_, next(i['link'] for i in c['items'] if i['src'] == s_)] for s_ in sorted({i['src'] for i in c['items']})]})
        if newsingle:
            for c, t in zip(newsingle, TS):
                FE.append({'t': now_, 'tag': 'не_проверено', 'title': ('🌍 ' if c['items'][0].get('cat') == 'geo' else '') + t, 'en': c['items'][0]['title'], 'src': [[c['items'][0]['src'], c['items'][0]['link']]]})
        for e_ in FE:   # пересказ срочного — и в ленту сайта
            if e_.get('en') in UNOTE: e_['note'] = UNOTE[e_['en']]
        try: old_ = json.load(open('data/news_tg.json'))
        except Exception: old_ = []
        for e_ in FE: e_['add'] = now_
        json.dump((FE + old_)[:80], open('data/news_tg.json', 'w'), ensure_ascii=False, indent=0)
        sent |= {key(n) for n in new} | {i['link'] for c in newauto+newsingle for i in c['items']}
    else: print('новых подтверждённых нет')
# ИТОГ ДНЯ от Kairos (вечерняя проверка по расписанию пишет digest в news_verified.json) — шлём один раз
try:
    DG = json.load(open('data/news_verified.json')).get('digest') or {}
    if SEND and sent is not None and DG.get('id') and 'digest:' + DG['id'] not in sent and DG.get('lines'):   # без SEND итог уходит в вечернем выпуске
        T = ['🧭 <b>KAIROS · итог дня</b>  ' + H.escape(DG.get('when', DG['id'])), ''] + [H.escape(x) for x in DG['lines']]
        T += ['', '<i>#проверено_Kairos · вход — только по ★ на карте</i>']
        r = call('sendMessage', {'chat_id': chat, 'text': '\n'.join(T)[:4000], 'parse_mode': 'HTML', 'disable_web_page_preview': 'true', 'reply_markup': KB})
        print('итог дня', r.get('ok')); sent.add('digest:' + DG['id'])
except Exception as e: print('итог дня:', e)
os.makedirs('.tgn', exist_ok=True); json.dump(sorted(sent), open(SF, 'w'))
