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

def speech(L, slot, now, info):
    """выпуск (строки L из tg_shot.py) → куски текста для голоса, по порядку"""
    out = [f"Kairos. {({'утро': 'Утренний', 'обед': 'Дневной', 'вечер': 'Вечерний'}).get(slot, 'Новый')} выпуск, {now[:5]}."]
    ch = f"{info['ch']:+.1f}".replace('.', ',').replace('-', '−')
    usd = lambda x: '$' + format(int(round(x)), ',').replace(',', ' ')
    if info.get('lp'):   # 23.12: сначала живая цена, потом закрытие дня, по которому решает робот
        out.append(f"Биткоин сейчас — {usd(info['lp'])}.")
        out.append(f"Закрытие дня {info['d'][8:10]}.{info['d'][5:7]} — {usd(info['c'])}, за день {ch}%.")
    else: out.append(f"Биткоин — {usd(info['c'])}, за день {ch}%.")
    evening = any('Итог дня</b>' in x for x in L)
    i, n = 2, len(L)
    while i < n:
        raw = L[i]; c = clean(raw); i += 1
        if not c or raw.startswith('<i>цена и решения') or raw.startswith('<i>закрытие дня') or 'цена сейчас' in raw or raw.startswith('<i>✅ проверено'): continue
        if 'Робот Kairos</b>' in raw:
            pos = []
            while i < n and L[i]: pos.append(clean(L[i])); i += 1
            if all(p.endswith('вне рынка') for p in pos): out.append('Робот Kairos на учебном демо-счёте: все системы вне рынка.')
            else:
                out.append('Робот Kairos на учебном демо-счёте.')
                out += [spoken(('В' + p[1:]) if p.startswith('все системы') else 'Система ' + p) for p in pos]
            continue
        if 'Новости с прошлого выпуска</b>' in raw:
            T = []
            while i < n and L[i] and not L[i].startswith('<i>'): T.append(clean(re.split(r' — <a ', L[i])[0])); i += 1
            out.append(f'Новости с прошлого выпуска: {len(T)}.')
            out += [spoken(t) for t in T[:5]]
            if len(T) > 5: out.append(f'И ещё {len(T) - 5} — в тексте выпуска.')
            continue
        if 'Отпечатки дельты' in raw:
            out.append('Отпечатки дельты на четырёх часах — наблюдение, не сигнал.')
            while i < n and L[i]:
                m = re.search(r'(покупатель|продавец) · (\d\d\.\d\d)', L[i]); a = re.search(r'ср\. цена (\$[\d ]+)', L[i]); i += 1
                if m: out.append(spoken(f"Скрытый {m.group(1)}, {m.group(2)}" + (f", средняя цена {a.group(1).strip()}" if a else '')))
            continue
        if 'Совокупность</b>' in raw:
            if evening: continue                                       # вечером то же самое скажет итог дня
            w = re.search(r'ветер (▲ попутный|▼ встречный|нейтральный)', c + raw); e = re.search(r'ETF 5 дн (нет данных|[+−]\$[\d ]+ млн)', raw)
            bits = ([f"ветер {w.group(1).strip('▲▼ ')}"] if w else []) + ([f"поток в ETF за пять дней {e.group(1)}"] if e and e.group(1) != 'нет данных' else [])
            if bits: out.append(spoken('Фон: ' + ', '.join(bits) + '. Это наблюдение, не сигнал'))
            continue
        if 'Взгляд Kairos</b>' in raw:   # 27.12: свод всех данных перед выпуском — взгляд, не сигнал
            pp = re.search(r'▲ (\d+)% · ↔ (\d+)% · ▼ (\d+)%', raw)
            if pp: out.append(f'Взгляд Kairos на сутки: рост — {pp.group(1)} процентов, боковик — {pp.group(2)}, падение — {pp.group(3)}.')
            else: out.append('Взгляд Kairos на сутки.')
            while i < n and L[i] and not L[i].startswith('<i>'): out.append(spoken(clean(L[i]))); i += 1
            if i < n and L[i].startswith('<i>'): out.append('Это взгляд, а не сигнал: робот входит только по своим правилам.'); i += 1
            continue
        if 'Месяц Kairos</b>' in raw:
            out.append('Kairos подводит итог месяца.')
            while i < n and L[i] and not L[i].startswith('<i>'): out.append(spoken(clean(L[i]))); i += 1
            continue
        if 'Неделя Kairos</b>' in raw:
            out.append('Kairos подводит итог недели.')
            while i < n and L[i] and not L[i].startswith('<i>'): out.append(spoken(clean(L[i]))); i += 1
            continue
        if 'Итог дня</b>' in raw:
            out.append('Kairos подводит итог дня.')
            while i < n and L[i] and not L[i].startswith('<i>'): out.append(spoken(clean(L[i]))); i += 1
            continue
        if raw.startswith('<i>') and 'Учебный робот' in raw:
            out.append('Это журнал решений учебного робота на демо-счёте, а не рекомендация и не сигнал к сделке. Сначала дисциплина, потом результат.'); continue
        c = c.replace('РОБОТ ПРИНЯЛ РЕШЕНИЕ', 'Робот принял решение')
        out.append(spoken(c))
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
