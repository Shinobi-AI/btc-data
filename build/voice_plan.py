"""21.12.2026: робот озвучки, шаг 1 — какие главы озвучить заново (хэш текста ≠ хэш в book/voice/index.json).
Длинную главу режем на куски ~1300 знаков (≈75 с звука, ≈15 мин счёта на сервере), куски идут параллельно."""
import json, os, sys
import book, voice_text as V
LIM = 1300
def plan(force=''):
    txt = open(book.SRC, encoding='utf-8').read()
    D = json.load(open(os.path.join(os.path.dirname(__file__), 'data.json')))
    C = V.chapters(book.md(txt).replace('<!--TRADES-->', book.trades_html(D)))
    try: IX = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'book', 'voice', 'index.json'), encoding='utf-8'))
    except Exception: IX = {}
    F = {x.strip() for x in force.split(',') if x.strip()}
    jobs = []
    for c in C:
        if not ('all' in F or c['file'] in F or IX.get(c['key'], {}).get('h') != c['hash']): continue
        a, n, p = 0, 0, 0
        for i, t in enumerate(c['items']):
            L = len(V.say(t))
            if n and n + L > LIM: jobs.append({'f': c['file'], 'p': p, 'a': a, 'b': i}); p += 1; a, n = i, 0
            n += L
        jobs.append({'f': c['file'], 'p': p, 'a': a, 'b': len(c['items'])})
    return C, jobs
if __name__ == '__main__':
    C, J = plan(sys.argv[1] if len(sys.argv) > 1 else '')
    print('глав:', len(C), 'кусков к озвучке:', len(J), sorted({j['f'] for j in J}))
    o = os.environ.get('GITHUB_OUTPUT')
    if o:
        with open(o, 'a') as f:
            f.write('matrix=' + json.dumps({'include': J}) + '\n'); f.write('any=' + ('yes' if J else 'no') + '\n')
