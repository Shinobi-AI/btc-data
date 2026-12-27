"""21.12.2026: озвучка книги голосом Kairos (Shinobi_Di выбрал пробу №4 — клон «живого рассказчика»).
Общие правила для сборки (book.py) и для робота озвучки (.github/workflows/voice.yml):
- chapters(html) — те же элементы главы и в том же порядке, что берёт страница для подсветки
  (h3, h4, p, li, blockquote внутри свитка, кроме рисунков и таблиц, без пустых); оглавление не читаем;
- хэш главы = версия голоса + тексты элементов; страница включает файл голоса, только если хэш совпал,
  иначе читает голосом телефона, пока робот не переозвучит главу;
- say(t) — как читать вслух: имена, сокращения, деньги, проценты, даты, числа словами.
Ник произносится «Шиноби — пауза — Ди» (Shinobi_Di, 21.12); с 22.12 в озвучке — просто «Шиноби» (Shinobi_Di: «вместо Шиноби Ди говорить просто Шиноби»).
Числа после «около, от, до, из, больше…» — в родительном падеже, даты и годы — порядковыми (22.12: Shinobi_Di — «запинается»)."""
import re, hashlib
from html.parser import HTMLParser

VOICE_VER = 'kairos-v2'                      # сменить — переозвучить всю книгу (v2, 22.12: «Шиноби», падежи чисел, даты порядковыми)
REF_TEXT = ("А моя работа — другая. Вместе с Шиноби — Ди я пишу и проверяю правила, ищу в них ошибки "
            "и разбираю каждую закрытую сделку. Одного я сделать не могу: поменять правило на ходу. "
            "Так я защищаю счёт от самого себя: моя слабость — не страх и не жадность, а соблазн подогнать правило под историю.")
SEL = {'h3', 'h4', 'p', 'li', 'blockquote'}


class _X(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.skip = 0; s.cur = None; s.items = []
    def handle_starttag(s, tag, a):
        A = dict(a)
        if tag in ('figure', 'table'): s.skip += 1
        if tag == 'br' and s.cur: s.cur[3].append(' ')
        if tag in SEL and not s.skip and s.cur is None:
            s.cur = [tag, A.get('id') or '', A.get('class') or '', []]
    def handle_startendtag(s, tag, a):
        if tag == 'br' and s.cur: s.cur[3].append(' ')
    def handle_endtag(s, tag):
        if tag in ('figure', 'table'): s.skip = max(0, s.skip - 1)
        if s.cur and tag == s.cur[0]:
            t = ' '.join(''.join(s.cur[3]).split())
            if t: s.items.append((s.cur[0], s.cur[1], s.cur[2], t))
            s.cur = None
    def handle_data(s, d):
        if s.cur: s.cur[3].append(d)


def item_key(t):
    """27.12 (258): ключ записи ОДНОГО абзаца (озвучка по абзацам — Shinobi_Di: «а то ждём по полчаса»). От текста и версии голоса,
    не от номера и не от главы: перенос абзаца или новая нумерация глав запись не ломают."""
    return hashlib.sha1((VOICE_VER + '\n' + t).encode()).hexdigest()[:16]


def head_item(i, t):
    """заголовок или первая строка — после неё пауза длиннее (0,75 с вместо 0,45)"""
    return i == 0 or len(t) < 60 and not t.endswith(('.', '!', '?', '…', ':'))


def chapters(html):
    """[{key, file, items:[текст элемента], hash}] — по свиткам; ключ = id заголовка (ch-N) или его текст"""
    x = _X(); x.feed(html); x.close()
    out = []; cur = None
    for i, (tag, id_, cls, t) in enumerate(x.items):
        if tag == 'h3' and 'bk2' in cls:
            key = id_ or t
            f = id_ or ('prolog' if t == 'Пролог' else 'sec-' + hashlib.md5(t.encode()).hexdigest()[:6])
            cur = {'key': key, 'file': f, 'items': []}; out.append(cur)
        if cur is None: continue
        cur['items'].append(t)
    res = []
    for c in out:
        if c['key'] == 'Оглавление': continue          # оглавление не читаем (страница тоже)
        c['hash'] = hashlib.sha1((VOICE_VER + '\n' + '\n'.join(c['items'])).encode()).hexdigest()[:16]
        res.append(c)
    return res


# ---------- как читать вслух ----------
LAT = [('Shinobi_Di', 'Шиноби'), ('ShinobiAI', 'Шиноби Эй-Ай'), ('Kairos', 'Кайрос'), ('MACD', 'макди'),
       ('BTCUSDT', 'биткоин к доллару'), ('USDT', 'ю-эс-ди-ти'), ('BTC', 'биткоин'), ('ETF', 'и-ти-эф'), ('Bybit', 'Байбит'),
       ('Zanshin', 'Дзансин'), ('PCE', 'пи-си-и'), ('NFP', 'эн-эф-пи'), ('CPI', 'си-пи-ай'), ('FOMC', 'эф-оу-эм-си'),
       ('Realmsforge', 'Рэлмсфордж'), ('WLD', 'вэ-эл-дэ'), ('DXY', 'ди-экс-уай'), ('TradingView', 'Трейдинг Вью'),
       ('Telegram', 'Телеграм'), ('GitHub', 'ГитХаб'), ('Capital.com', 'Кэпитал ком'), ('Bitstamp', 'Битстэмп'),
       ('Binance', 'Бинанс'), ('API', 'эй-пи-ай'), ('ADA', 'ада'), ('TON', 'тон'), ('NOT', 'нот'), ('LONG', 'лонг'),
       ('SHORT', 'шорт'), ('T3', 'тэ три'), ('AMR', 'эй-эм-ар'), ('IP', 'ай-пи'), ('Grok', 'Грок'),
       ('UTAD', 'ю-ти-эй-ди'), ('LPSY', 'эл-пи-эс-уай'), ('PSY', 'пи-эс-уай'), ('LPS', 'эл-пи-эс'), ('SOS', 'эс-оу-эс'),
       ('SOW', 'эс-оу-дабл-ю'), ('SC', 'эс-си'), ('AR', 'эй-ар'), ('ST', 'эс-ти'), ('PS', 'пи-эс'), ('BC', 'би-си'), ('FTX', 'эф-ти-экс'),   # 27.12 (259): глава 3 «Язык рынка»
       ('C', 'Си'), ('E', 'Е'), ('O', 'О')]                # системы робота C, E, O — отдельными буквами (22.12)
# 22.12: УДАРЕНИЯ — слово, которое голос читает не так, → как писать для голоса. Пополняется по замечаниям Shinobi_Di
# («глава, слово»); меняется только звук, текст книги прежний. Проба 22.12 (tools/research/voice_stress_test.py, 11 слов:
# Шиноби, Катана, Кюдо, Дзансин, Асигару, Сёгун, Сихан, Кэнси, Кайрос, замок): Shinobi_Di — «везде первый вариант (как в книге)
# правильно». Знак ударения «́» голосу НЕ помогает — исправлять через ё или другое написание слова, и сначала пробой на слух.
# 26.12 (пробы промо, Shinobi_Di на слух): помогает ГРАВИС — латинская буква с обратным знаком на ударной гласной (Шинòби,
# бìржи) или знак U+0300 после «ы»; «демо» голос правильно читает только как «дэмо».
STRESS = {'демо': 'дэмо', 'Демо': 'Дэмо', 'биржи': 'б\u00ecржи', 'Биржи': 'Б\u00ecржи', 'биржевых': 'биржев\u044b\u0300х'}
MON = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря']
ROM = {'I': 'первая', 'II': 'вторая', 'III': 'третья', 'IV': 'четвёртая', 'V': 'пятая', 'VI': 'шестая'}


def _plural(n, one, few, many):
    n = abs(int(n)); k = n % 100; d = n % 10
    return many if 11 <= k <= 14 else one if d == 1 else few if 2 <= d <= 4 else many


# 22.12: падеж числа по слову перед ним (родительный — самый частый случай в книге: «около $4» → «около четырёх долларов»)
GEN = {'около', 'от', 'до', 'из', 'без', 'для', 'у', 'свыше', 'более', 'менее', 'больше', 'меньше', 'после', 'кроме', 'против',
       'среди', 'выше', 'ниже', 'дороже', 'дешевле', 'вместо', 'возле', 'с', 'со'}   # «с $256» — «с двухсот пятидесяти шести долларов»
ORD = '\ue001'                                    # метка: следующее число — порядковое в родительном («17 декабря» → «семнадцатого декабря»)
GENM = '\ue002'                                   # метка: число в родительном (вторая половина диапазона после «из 10–15»)
ORDN = '\ue003'                                   # метка: порядковое среднего рода («с 15 по 20 декабря» → «по двадцатое»)
def _gen_before(s, i):
    if i and s[i - 1] == GENM: return True
    m = re.search(r'([А-Яа-яЁё]+)[\s\u00a0]*(?:минус[\s\u00a0]+|плюс[\s\u00a0]+)?$', s[max(0, i - 30):i])
    return bool(m and m.group(1).lower() in GEN)
def _unit(n, dec, gen, nom1, nom2, nom5, gen1, gen5):
    if dec: return gen1                            # дробь: «1,5 доллара», «около 0,8 процента»
    one = n % 10 == 1 and n % 100 != 11
    if gen: return gen1 if one else gen5
    return nom1 if one else nom2 if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else nom5


def say(t, n2w=None):
    """текст элемента → текст для голоса; n2w — функция «число словами» (num2words на сервере, принимает case= и to=), без неё цифры остаются"""
    for a, b in LAT: t = re.sub(r'(?<![A-Za-z])' + re.escape(a) + r'(?![A-Za-z])', b, t)
    for a, b in STRESS.items(): t = re.sub(r'(?<![А-Яа-яЁё])' + re.escape(a) + r'(?![А-Яа-яЁё])', b, t)
    t = re.sub(r'\b[Чч]асть (VI|IV|V|I{1,3})\b', lambda m: 'Часть ' + ROM[m.group(1)], t)
    t = re.sub(r'\b(\d{1,2})\.(\d{2})(?:\.(\d{4}))?(?=[\s.,;:)!?]|$)', lambda m: ORD + m.group(1) + ' ' + MON[int(m.group(2)) - 1] + (' ' + m.group(3) + ' года' if m.group(3) else '') if 1 <= int(m.group(2)) <= 12 else m.group(0), t)
    t = re.sub(r'\b([Сс])[\s\u00a0]+(\d{1,2})[\s\u00a0]+по[\s\u00a0]+(\d{1,2})(?=[\s\u00a0]+(?:' + '|'.join(MON) + r')\b)', lambda m: m.group(1) + ' ' + ORD + m.group(2) + ' по ' + ORDN + m.group(3), t)
    t = re.sub(r'(?<![\d.,\ue003])(\d{1,2})(?=[\s\u00a0]+(?:' + '|'.join(MON) + r')\b)', lambda m: (ORD if not m.string[max(0, m.start() - 1):m.start()] in (ORD, ORDN) else '') + m.group(1), t)   # «15 декабря» в тексте
    t = re.sub(r'(\d+)-часов', lambda m: {'1': 'одно', '4': 'четырёх', '12': 'двенадцати'}.get(m.group(1), m.group(1) + '-') + 'часов', t)
    t = re.sub(r'(\d+)-недельн', lambda m: {'200': 'двухсот'}.get(m.group(1), m.group(1) + '-') + 'недельн', t)
    t = re.sub(r'\b4Ч, 1Д\b', 'четыре часа, один день', t)
    t = re.sub(r'\b4Ч\b', 'четыре часа', t); t = re.sub(r'\b1Д\b', 'дневной', t); t = re.sub(r'\b1Н\b', 'недельный', t); t = re.sub(r'\b1М\b', 'месячный', t)
    t = re.sub(r'(\d)R\b', r'\1 эр', t)
    num = r'(\d{1,3}(?:[ \u00a0]\d{3})+|\d+)(?:,(\d+))?'
    def money(m):
        sign, a, b, mult = m.group(1) or '', m.group(2), m.group(3), m.group(4)
        n = int(a.replace(' ', '').replace('\u00a0', '')); g = _gen_before(m.string, m.start()); mu = (mult or '').strip()
        if mu:
            w = {'тыс.': ('тысяча', 'тысячи', 'тысяч', 'тысячи', 'тысяч'), 'млн': ('миллион', 'миллиона', 'миллионов', 'миллиона', 'миллионов'),
                 'млрд': ('миллиард', 'миллиарда', 'миллиардов', 'миллиарда', 'миллиардов')}[mu]
            return f'{sign}{a}{","+b if b else ""} {_unit(n, bool(b), g, *w)} долларов' + ('.' if m.group(5) and mu == 'тыс.' else '')
        if b and len(b) == 2 and not g: return f'{sign}{a} {_plural(n,"доллар","доллара","долларов")} {b} {_plural(int(b),"цент","цента","центов")}'
        return f'{sign}{a}{","+b if b else ""} ' + _unit(n, bool(b), g, 'доллар', 'доллара', 'долларов', 'доллара', 'долларов')
    def mrange(m):
        w = {'тыс.': ' тысяч', 'млн': ' миллионов', 'млрд': ' миллиардов'}.get((m.group(5) or '').strip(), '')
        n = int(m.group(3).replace(' ', '').replace('\u00a0', ''))
        return f"{m.group(1)}, {m.group(3)}{','+m.group(4) if m.group(4) else ''}{w} " + ('долларов' if w else _plural(n, 'доллар', 'доллара', 'долларов')) + ('.' if m.group(6) and w == ' тысяч' else '')
    t = re.sub(r'\$' + num + r'\s*[–—]\s*\$?' + num + r'(\s*(?:тыс\.|млн|млрд))?(?=(\s+[А-ЯЁA-Z]))?', mrange, t)
    t = re.sub(r'([−-]\s*)?\$' + num + r'(\s*(?:тыс\.|млн|млрд))?(?=(\s+[А-ЯЁA-Z]))?', money, t)
    t = re.sub(r'(?<![\d,])(\d{4})\s*[–—]\s*(\d{4})(?!\d)', r'с \1 года по \2 год', t)
    t = re.sub(r'(?<![\d,])(\d+)\s*[–—]\s*(\d+)', lambda m: m.group(1) + ', ' + (GENM if _gen_before(m.string, m.start()) else '') + m.group(2), t)
    t = re.sub(num + r'\s*%', lambda m: m.group(0)[:-1].rstrip() + ' ' + _unit(int(m.group(1).replace(' ', '').replace('\u00a0', '')), bool(m.group(2)), _gen_before(m.string, m.start()), 'процент', 'процента', 'процентов', 'процента', 'процентов'), t)
    t = re.sub(r'−\s*(?=\d)', 'минус ', t); t = re.sub(r'\+(?=\d)', 'плюс ', t)
    t = re.sub(r'×\s*(?=\d)', 'икс ', t).replace('×', ' на ')
    t = re.sub(r'\s*\(★\)', '', t)                   # «Звезда (★)» — не читать слово дважды
    t = re.sub(r'\bпо\s*★', 'по звезде', t); t = re.sub(r'\bк\s*★', 'к звезде', t); t = re.sub(r'\b[сС]\s*★', 'со звездой', t)
    t = re.sub(r'\b(от|до|у|без|для|из|после|нет)\s*★', r'\1 звезды', t, flags=re.I)
    t = re.sub(r'\)\s*/\s*', ') делить на ', t); t = re.sub(r'\s\+\s', ' плюс ', t)
    t = t.replace('★', ' звезда ').replace('→', ', ').replace('≤', ' не больше ').replace('≥', ' не меньше ').replace('№', 'номер ').replace('=', ' равно ').replace('·', ',')
    t = re.sub(r'[*_#|▼▲•✓⏳🛡🔊📒]', ' ', t)
    t = re.sub(r'[\U0001F000-\U0001FFFF\u2600-\u27BF]', ' ', t)
    if n2w:
        def nw(m):
            a, b = m.group(1).replace(' ', '').replace('\u00a0', ''), m.group(2)
            s, i = m.string, m.start(); x = float(a + '.' + b) if b else int(a)
            ym = re.match(r'[\s\u00a0]+год(а|у|ом)?\b', s[m.end():m.end() + 10])
            if i and s[i - 1] == ORD: kw = dict(to='ordinal', case='genitive')
            elif i and s[i - 1] == ORDN:
                for k in (dict(to='ordinal', case='accusative', gender='n'), dict(to='ordinal')):
                    try:
                        w = n2w(x, **k)
                        return w if 'gender' in k else re.sub(r'третий$', 'третье', re.sub(r'(ый|ой)$', 'ое', w))
                    except Exception: continue
            elif ym and not b and 1000 <= x <= 2999: kw = dict(to='ordinal', case={'а': 'genitive', 'у': 'prepositional', 'ом': 'instrumental'}.get(ym.group(1) or '', 'nominative'))
            elif _gen_before(s, i): kw = dict(case='genitive')
            else: kw = {}
            for k in (kw, {}):                         # num2words без падежей — как раньше, именительный
                try: return n2w(x, **k)
                except Exception: continue
            return m.group(0)
        t = re.sub(r'(?<![\w.])' + num + r'(?![\w])', nw, t)
    t = re.sub(r'\bодна тысяча\b', 'тысяча', t); t = re.sub(r'\bодной тысячи\b', 'тысячи', t)
    for z in (ORD, GENM, ORDN): t = t.replace(z, '')
    return re.sub(r'\s+', ' ', t).strip()


def sentences(t, lim=320):
    """режем текст на куски до ~lim знаков по предложениям (длинное предложение — по запятым)"""
    out = []
    for s in re.findall(r'[^.!?…]+[.!?…]*[»"]?\s*', t) or [t]:
        s = s.strip()
        if not s: continue
        if len(s) > lim:
            cur = ''
            for w in re.split(r'(?<=[,;:—])\s+', s):
                if cur and len(cur) + len(w) > lim: out.append(cur); cur = w
                else: cur = (cur + ' ' + w).strip()
            if cur: out.append(cur)
            continue
        if out and len(out[-1]) + len(s) < lim * 0.6: out[-1] += ' ' + s
        else: out.append(s)
    return out
