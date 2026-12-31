# 23.12.2026 — ГОЛОСОВОЕ К ПЛАНОВЫМ ВЫПУСКАМ В TELEGRAM (Shinobi_Di: «в Телеграме прослушать нету кнопки… давай голосовой,
# это не надо никуда переходить»; «пусть приходит на 10 минут позже, но зато придёт вместе»).
# Цепочка tg.yml: shot (tg_shot.py с VOICE_PREP=1 готовит выпуск в .tgv/ и ничего не шлёт) → say (параллельные задачи,
# голос Kairos по кускам, тот же клон book/voice/ref.wav, что и у книги) → send (график + текст + голосовое одним заходом,
# потом отметка «уже отправлено»). Голос не вышел (хоть один кусок) — выпуск уходит без голосового, текст не теряется.
# Ключи — только из секретов (TG_TOKEN, TG_CHAT), токен не печатается.
import os, sys, re, json, html, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'build'))
import voice_text as V

EMO = re.compile('[\U0001F000-\U0001FFFF\u2300-\u23FF\u2600-\u2604\u2606-\u27BF\u2B00-\u2BFF\uFE0F\u200D]')
WD = {'пн': 'понедельник', 'вт': 'вторник', 'ср': 'среда', 'чт': 'четверг', 'пт': 'пятница', 'сб': 'суббота', 'вс': 'воскресенье'}
KV = {'1': 'первый', '2': 'второй', '3': 'третий', '4': 'четвёртый'}

def clean(s):
    """строка выпуска (HTML Telegram) → обычный текст без тегов, ссылок и эмодзи"""
    s = re.sub(r'<a [^>]*>.*?</a>', '', s)
    s = html.unescape(re.sub(r'<[^>]+>', '', s))
    s = EMO.sub(' ', s)
    return re.sub(r'\s+', ' ', s).strip(' —-·')

def spoken(s):
    """правки «для уха» до voice_text.say: K/M, тильды, г/г, время, сокращения"""
    s = re.sub(r'\s*\(C\+E\+T3\+O\)', '', s).replace('C+E+T3+O', 'C, E, T3 и O')
    s = re.sub(r'★-сдел(\w*)', r'сдел\1 по звезде', s)
    s = re.sub(r'\$(\d[\d,]*)\s*([KMB])\s*[–—]\s*\$?(\d[\d,]*)\s*\2\b', r'от $\1\2 до $\3\2', s)   # диапазон: обе цены целиком
    s = re.sub(r'(\d)\s*K\b', r'\1 тыс.', s); s = re.sub(r'(\d)\s*M\b', r'\1 млн', s); s = re.sub(r'(\d)\s*B\b', r'\1 млрд', s)
    s = re.sub(r'(\d) (тыс\.|млн|млрд)\s*([–—])\s*', r'\1\3', s)          # «$44,6 тыс.–45,9 тыс.» → «$44,6–45,9 тыс.»
    s = s.replace('≈', ' примерно ').replace('~', 'около ')
    s = re.sub(r'\bг/г\b', 'год к году', s); s = re.sub(r'\bм/м\b', 'месяц к месяцу', s)
    s = re.sub(r'\b([1-4]) кв\.', lambda m: KV[m.group(1)] + ' квартал', s)
    s = re.sub(r'\b(пн|вт|ср|чт|пт|сб|вс)\s+(?=\d)', lambda m: WD[m.group(1)] + ', ', s)
    s = re.sub(r'\((\d{2})[–—](\d{2}) UTC\)', lambda m: f'(с {int(m.group(1))} до {int(m.group(2))} часов по Гринвичу)', s)
    s = re.sub(r'\b(\d{1,2}):(\d{2})\b', lambda m: f"{int(m.group(1))} " + (V._plural(int(m.group(1)), 'час', 'часа', 'часов') if m.group(2) == '00' else m.group(2)), s)
    s = re.sub(r'\bUTC\b', 'по Гринвичу', s)
    for a, b in (('ФРС', 'эф-эр-эс'), ('ВВП', 'вэ-вэ-пэ'), ('США', 'сэ-шэ-а'), ('Гааги', 'по Гааге')):
        s = re.sub(r'(?<![А-Яа-яЁё])' + a + r'(?![А-Яа-яЁё])', b, s)
    s = re.sub(r'(?<=[А-Яа-яЁёA-Za-z])/(?=[А-Яа-яЁёA-Za-z])', ', ', s)
    s = re.sub(r'\s+', ' ', s).strip(); s = s[:1].upper() + s[1:]
    return s if s.endswith(('.', '!', '?', '…', ':')) else s + '.'

def _js(f):
    try: return json.load(open(os.path.join(HERE, '..', f), encoding='utf-8'))
    except Exception: return {}

def nums(t): return len(re.findall(r'\d[\d   .,]*', t))

def say_ok(x, most=9):
    """текст, который Kairos написал для уха: список фраз, без тегов и ссылок, цифр немного"""
    if not isinstance(x, list): return None
    x = [clean(str(t)) for t in x if str(t).strip()]; n = sum(map(len, x)); k = sum(map(nums, x))
    if not 300 <= n <= 2400 or k > most or any('http' in t for t in x): print(f'текст для голоса не подошёл: {n} зн, чисел {k}'); return None
    return [spoken(t) for t in x]

def _ev(e):
    e = re.sub(r'^\d\d\.\d\d ', '', e)
    for a, b in (('NFP', 'отчёт по рынку труда в США'), ('CPI', 'данные по инфляции в США'), ('PCE', 'данные по инфляции в США'), ('FOMC', 'решение ФРС по ставке')):
        if a in e: return b
    return e

def _move(x, pt):
    a = abs(x)
    if a < 0.7: return f'{pt} почти не изменился'
    return f"{pt} {'немного' if a < 2 else 'заметно' if a < 5 else 'резко'} {'вырос' if x > 0 else 'снизился'}"

def plain(L, slot, info):
    """запасной путь: Kairos не успел написать текст для уха — складываем общую картину сами, словами вместо цифр"""
    D = _js('build/data.json'); C = (D.get('conf') or {}).get('now') or {}; px = info.get('lp') or info['c']; out = []
    x = (info['lp'] / info['c'] - 1) * 100 if info.get('lp') else info['ch']
    out.append(f"Главное. Биткоин около ${round(px / 1000)} тыс., {_move(x, 'со вчерашнего дня')}.")
    try:
        w = (px / D['day'][-7][3] - 1) * 100
        out.append(f"{_move(w, 'За неделю он')}.")
    except Exception: pass
    bg = []
    if C.get('wind'): bg.append('деньги в мире дешёвые, это попутный ветер' if C['wind'] > 0 else 'деньги в мире дорогие, это встречный ветер')
    e = C.get('etf5')
    if e is not None: bg.append('в биржевые фонды биткоина деньги приходят' if e > 150 else 'из биржевых фондов биткоина деньги уходят' if e < -150 else 'в биржевых фондах тихо')
    if bg: out.append('Фон: ' + ', '.join(bg) + '.')
    T = []
    for k, r in enumerate(L):
        if 'Новости с прошлого выпуска</b>' in r:
            for q in L[k + 1:]:
                if not q or q.startswith('<i>'): break
                T.append(clean(re.split(r' — <a ', q)[0]))
    T.sort(key=nums)                                               # сначала то, что легко понять на слух
    if T: out.append('Из новостей.'); out += [spoken(t) for t in T[:3]]
    else: out.append('Новых важных новостей нет.')
    V_ = ((_js('data/views.json').get('items') or [None])[0]) or {}; P = V_.get('p') or {}
    if V_.get('slot') == slot and P:
        lean = P.get('up', 0) - P.get('down', 0)
        out.append('Мой взгляд на сутки: ' + ('скорее боковик' if P.get('flat', 0) >= max(P.get('up', 0), P.get('down', 0)) else 'скорее рост' if lean > 0 else 'скорее снижение')
                   + ('' if abs(lean) < 5 else ', с небольшим перевесом ' + ('вверх' if lean > 0 else 'вниз')) + '.')
    out.append('Вывод: ' + ('робот увидел сигнал, дальше решают его правила.' if info.get('sig') else 'новой звезды нет, поэтому робот ждёт. Торопиться некуда.'))
    return out

def speech(L, slot, now, info):
    """выпуск → куски текста для голоса. 31.12.2026 (314; Shinobi_Di: «много цифр проговаривается, сложно представить… общее понимание, куда
    движется, какой фон, вывод; перестрой подачу»): говорим смысл, цифры остаются в тексте и на карте. Основа — поле say взгляда Kairos
    (docs/README_KAIROS.md → «Текст для голоса»); нет его — plain(). Срочное про робота и день события добавляем сами, по данным."""
    nm = {'утро': 'Утренний', 'обед': 'Дневной', 'вечер': 'Вечерний'}.get(slot, 'Новый')
    out = [f"Kairos. {nm} выпуск, {now[:5]}."]
    VW = _js('data/views.json'); VI = (VW.get('items') or [{}])[0] or {}
    import datetime as _d
    from zoneinfo import ZoneInfo
    H = _d.datetime.now(ZoneInfo('Europe/Amsterdam')); today = H.strftime('%Y-%m-%d')
    body = say_ok(VI.get('say')) if VI.get('id') == f'{today}-{slot}' and VI.get('say') else None
    print('голос: текст Kairos' if body else 'голос: запасной текст'); out += body or plain(L, slot, info)
    if info.get('sig'): out.append('Робот на учебном счёте принял новое решение. Почему и чем кончилось, разберём после закрытия сделки.')
    elif info.get('pos') and any(q.get('dir') for q in info['pos']): out.append('У робота открыта учебная сделка, он ведёт её по своим правилам.')
    if info.get('ev'): out.append(spoken('Впереди важное событие: ' + '; '.join(_ev(e) for e in info['ev'][:2]) + '. Новых входов в эти дни нет'))
    if slot == 'вечер':
        for k, on, head in (('weekly', H.weekday() == 6 and (VW.get('weekly') or {}).get('id') == H.strftime('%G-W%V'), 'Коротко о неделе.'),
                            ('monthly', H.day == 1 and (VW.get('monthly') or {}).get('id') == (H.replace(day=1) - _d.timedelta(days=1)).strftime('%Y-%m'), 'Коротко о месяце.')):
            if not on: continue
            z = say_ok(VW[k].get('say')); z = z or [spoken(clean(VW[k]['lines'][-1]))]
            out += [head] + z
    out.append('Цифры и источники — на сайте, во вкладке «Новости». Это журнал учебного робота, а не совет. Сначала дисциплина, потом результат.')
    return [x for x in out if len(x) > 2]

def chunks(items, target=190, most=18):
    """куски для параллельной озвучки: ~target знаков (≈ 3 минуты счёта на сервере), не больше most задач"""
    while True:
        pcs = []
        for it in items: pcs += V.sentences(it, lim=target) if len(it) > target else [it]
        C, cur = [], []
        for p in pcs:
            if cur and sum(map(len, cur)) + len(p) > target: C.append(cur); cur = []
            cur.append(p)
        if cur: C.append(cur)
        if len(C) <= most: return C
        target = int(target * 1.25)

def say(k):
    """кусок k → /tmp/tgvparts/p{k}.wav голосом Kairos (как build/voice_say.py)"""
    import numpy as np, soundfile as sf, torch, time
    from num2words import num2words
    from qwen_tts import Qwen3TTSModel
    R = json.load(open('.tgv/rel.json')); part = R['chunks'][k]
    torch.set_num_threads(os.cpu_count() or 4); torch.manual_seed(13)
    REF = os.path.join(HERE, '..', 'book', 'voice', 'ref.wav')
    m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.float32)
    kw = {'ref_audio': REF, 'ref_text': V.REF_TEXT}
    if hasattr(m, 'create_voice_clone_prompt'):
        try: kw = {'voice_clone_prompt': m.create_voice_clone_prompt(ref_audio=REF, ref_text=V.REF_TEXT)}
        except Exception as e: print('образец голоса без кэша:', e)
    n2w = lambda x, **kk: num2words(x, lang='ru', **kk)
    pcs, sr, t0 = [], None, time.time()
    for raw in part:
        txt = V.say(raw, n2w); print('→', txt, flush=True)
        for s in V.sentences(txt):
            wavs, sr = m.generate_voice_clone(text=s, language='Russian', **kw)
            pcs.append(np.asarray(wavs[0], dtype=np.float32)); pcs.append(np.zeros(int(sr * 0.22), np.float32))
        pcs.append(np.zeros(int(sr * 0.3), np.float32))
    os.makedirs('/tmp/tgvparts', exist_ok=True)
    sf.write(f'/tmp/tgvparts/p{k:02d}.wav', np.concatenate(pcs), sr)
    print(f'кусок {k}: {sum(map(len, part))} зн за {time.time() - t0:.0f} с')

def build_voice():
    """склейка кусков → .tgv/out/release.ogg (OGG/Opus — «голосовое» в Telegram); нет хоть одного куска — None"""
    import numpy as np, soundfile as sf
    R = json.load(open('.tgv/rel.json')); P = [f'/tmp/tgvparts/p{k:02d}.wav' for k in range(len(R['chunks']))]
    miss = [p for p in P if not os.path.exists(p)]
    if miss: print('голос не готов, нет кусков:', len(miss), 'из', len(P), '— выпуск уйдёт без голосового'); return None, 0
    W, sr = [], None
    for p in P:
        w, sr = sf.read(p, dtype='float32'); W.append(w)
    a = np.concatenate(W); a = a / max(1.0, float(np.abs(a).max()) / 0.95)
    os.makedirs('.tgv/out', exist_ok=True); out = '.tgv/out/release.ogg'
    try:
        sf.write(out, a, sr, format='OGG', subtype='OPUS')
    except Exception as e:                                   # запасной путь: ffmpeg из pip
        print('opus через soundfile не вышел:', e)
        import subprocess, imageio_ffmpeg
        sf.write('/tmp/tgv.wav', a, sr)
        r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', '/tmp/tgv.wav', '-c:a', 'libopus', '-b:a', '32k', '-ac', '1', out])
        if r.returncode:
            out = '.tgv/out/release.mp3'
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', '/tmp/tgv.wav', '-b:a', '64k', '-ac', '1', out], check=True)
    d = len(a) / sr; print(f'голосовое: {d:.0f} с, {os.path.getsize(out) // 1024} КБ'); return out, int(round(d))

def site_voice(voice, dur, R):
    """31.12.2026 (313; Shinobi_Di: «добавь на сайт кнопку „Прослушать новости“… не надо переозвучивать, используй то, что уже есть»):
    тот же файл, что ушёл голосовым в Телеграм, → .nv/news.mp3 (айфон не везде играет OGG) + news.json; tg.yml кладёт их в ветку news-voice"""
    import subprocess, imageio_ffmpeg
    os.makedirs('.nv', exist_ok=True)
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', voice, '-c:a', 'libmp3lame', '-b:a', '48k', '-ac', '1', '.nv/news.mp3'], check=True)
    t = os.environ.get('NV_T', '').strip()[:16].replace('T', ' ') or time.strftime('%Y-%m-%d %H:%M', time.gmtime())
    json.dump({'t': t, 'slot': R['slot'], 'd': dur}, open('.nv/news.json', 'w'), ensure_ascii=False)
    print('на сайт:', t, R['slot'], os.path.getsize('.nv/news.mp3') // 1024, 'КБ')

def parts(text, n=3800):
    """28.12.2026: текст выпуска кусками до 4096 знаков (лимит Telegram). Вечерний выпуск 28.12 вырос до ~6000 знаков
    (итог дня + взгляд + 8 новостей) — Telegram ответил 400 и на HTML, и на простой текст: дошёл только график, без текста
    и голоса. Режем по строкам (теги в выпуске не переходят через строку), слишком длинную строку — по словам."""
    out, cur = [], ''
    for ln in text.split('\n'):
        while len(ln) > n:
            k = ln.rfind(' ', 0, n); k = k if k > 0 else n
            if cur: out.append(cur); cur = ''
            out.append(ln[:k]); ln = ln[k:].lstrip()
        if cur and len(cur) + 1 + len(ln) > n: out.append(cur); cur = ln
        else: cur = cur + '\n' + ln if cur else ln
    if cur.strip(): out.append(cur)
    return out

def send_text(call, chat, text, kb):
    """куски по очереди; кнопка «Открыть карту» — у последнего; не прошёл HTML — тот же кусок простым текстом"""
    ok = False; P = parts(text)
    for i, t in enumerate(P):
        d = {'chat_id': chat, 'text': t, 'parse_mode': 'HTML', 'disable_web_page_preview': 'true'}
        if i == len(P) - 1: d['reply_markup'] = kb
        try: r = call('sendMessage', d)
        except Exception as e:
            print(f'кусок {i + 1}/{len(P)}: HTML не прошёл:', e); d.pop('parse_mode'); d['text'] = re.sub('<[^>]+>', '', t)
            try: r = call('sendMessage', d)
            except Exception as e2: print(f'кусок {i + 1}/{len(P)}: и простым текстом не прошёл:', e2); r = {}
        print(f'текст {i + 1}/{len(P)} ({len(t)} зн):', 'ok' if r.get('ok') else r); ok = ok or bool(r.get('ok'))
    return {'ok': ok}

def send():
    R = json.load(open('.tgv/rel.json')); voice, dur = build_voice()
    if os.environ.get('VOICE_TEST', '') == '1':              # проба: ничего не шлём в чат, файл — в артефакт запуска
        os.makedirs('.tgv/out', exist_ok=True); open('.tgv/out/text.html', 'w').write(R['text'])
        open('.tgv/out/speech.txt', 'w').write('\n'.join(R['items'])); print('ПРОБА: в Telegram не отправлено'); return
    import subprocess, urllib.request, urllib.parse
    TOKEN = os.environ.get('TG_TOKEN', '').strip(); chat = os.environ.get('TG_CHAT', '').strip()
    if not TOKEN or not chat: print('нет TG_TOKEN/TG_CHAT — ничего не шлю'); return
    API = f'https://api.telegram.org/bot{TOKEN}/'
    def call(mth, data):
        with urllib.request.urlopen(API + mth, data=urllib.parse.urlencode(data).encode(), timeout=30) as r: return json.load(r)
    ph = subprocess.run(['curl', '-s', '-F', f'chat_id={chat}', '-F', 'photo=@.tgv/shot_chart.png', '--form-string', 'reply_markup=' + R['kb'],
                         '--form-string', 'caption=' + R['caption'], API + 'sendPhoto'], capture_output=True, text=True).stdout
    print('график', 'ok' if '"ok":true' in ph else ph[:300])
    r = send_text(call, chat, R['text'], R['kb'])            # 28.12: кусками до 4096 знаков; упал текст — голос всё равно уходит
    if voice:
        vo = subprocess.run(['curl', '-s', '-F', f'chat_id={chat}', '-F', f'voice=@{voice}', '--form-string', f'duration={dur}',
                             '--form-string', 'caption=🔊 Kairos читает выпуск', API + 'sendVoice'], capture_output=True, text=True).stdout
        print('голосовое', 'ok' if '"ok":true' in vo else vo[:300])
        if '"ok":true' in vo:
            try: site_voice(voice, dur, R)
            except Exception as e: print('на сайт не вышло:', type(e).__name__, e)   # Телеграм от этого не страдает
    if r.get('ok') or '"ok":true' in ph:                      # отметка «уже отправлено» — та же, что в конце tg_shot.py
        os.makedirs('.tgd', exist_ok=True); S = R['state']
        for f, k in (('day', 'day'), ('slots', 'slots'), ('slot_t', 'slot_t'), ('count', 'count'), ('sigs', 'sigs'), ('evs', 'evs')):
            open('.tgd/' + f, 'w').write(S[k])
        print('отмечено:', R['today'], R['slot'])

if __name__ == '__main__':
    if sys.argv[1] == 'say': say(int(sys.argv[2]))
    elif sys.argv[1] == 'send': send()
    elif sys.argv[1] == 'site':                              # разово: выпуск, который уже ушёл в Телеграм (news_voice.yml)
        R_ = json.load(open('.tgv/rel.json')); v_, d_ = build_voice()
        if not v_: sys.exit('голоса нет')
        site_voice(v_, d_, R_)
