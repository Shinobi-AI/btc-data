"""21.12.2026: робот озвучки, шаг 1 — какие главы озвучить заново (хэш текста ≠ хэш в book/voice/index.json).
27.12 (258): ОЗВУЧКА ПО АБЗАЦАМ (Shinobi_Di: «может не всю главу, а только изменение? а то ждём по полчаса»). Каждый абзац хранится
отдельной записью в кэше GitHub (VCACHE, ключ — voice_text.item_key: текст абзаца + версия голоса). В изменённой главе озвучиваются
только абзацы, которых нет в кэше; остальные берутся готовыми, склейка — в voice_merge.py. Пустой кэш (первый запуск, кэш стёрт) —
озвучивается глава целиком, как раньше. Ручной force — переозвучить главы целиком, не глядя в кэш.
Новые абзацы режем на куски ~1300 знаков (≈75 с звука, ≈15 мин счёта на сервере), куски идут параллельно."""
import json, os, sys
import book, voice_text as V
LIM = 1300
VCACHE = os.path.expanduser(os.environ.get('VCACHE', '~/vcache'))
def cached():
    try: return {f[:-5] for f in os.listdir(VCACHE) if f.endswith('.flac')}
    except Exception: return set()
def plan(force=''):
    txt = open(book.SRC, encoding='utf-8').read()
    D = json.load(open(os.path.join(os.path.dirname(__file__), 'data.json')))
    C = V.chapters(book.md(txt).replace('<!--TRADES-->', book.trades_html(D)))
    try: IX = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'book', 'voice', 'index.json'), encoding='utf-8'))
    except Exception: IX = {}
    F = {x.strip() for x in force.split(',') if x.strip()}
    have = cached(); jobs = []; queued = set()
    for c in C:
        forced = 'all' in F or c['file'] in F
        c['need'] = forced or IX.get(c['key'], {}).get('h') != c['hash']
        if not c['need']: continue
        ids = [i for i, t in enumerate(c['items']) if forced or (V.item_key(t) not in have and V.item_key(t) not in queued)]
        queued |= {V.item_key(c['items'][i]) for i in ids}          # одинаковый абзац в двух главах озвучиваем один раз
        p, cur, n = 0, [], 0
        for i in ids:
            L = len(V.say(c['items'][i]))
            if cur and n + L > LIM: jobs.append({'f': c['file'], 'p': p, 'ids': ','.join(map(str, cur))}); p += 1; cur, n = [], 0
            cur.append(i); n += L
        if cur: jobs.append({'f': c['file'], 'p': p, 'ids': ','.join(map(str, cur))})
    return C, jobs
if __name__ == '__main__':
    C, J = plan(sys.argv[1] if len(sys.argv) > 1 else '')
    need = [c['file'] for c in C if c.get('need')]
    print('глав:', len(C), 'менять:', need, '· абзацев в кэше:', len(cached()), '· кусков к озвучке:', len(J),
          '· абзацев:', sum(len(j['ids'].split(',')) for j in J))
    o = os.environ.get('GITHUB_OUTPUT')
    if o:
        with open(o, 'a') as f:
            f.write('matrix=' + json.dumps({'include': J or [{'f': 'none', 'p': 0, 'ids': ''}]}) + '\n')
            f.write('any=' + ('yes' if need else 'no') + '\n'); f.write('say=' + ('yes' if J else 'no') + '\n')
