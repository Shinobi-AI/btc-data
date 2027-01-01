#!/usr/bin/env python3
# 02.01.2027 НАВЫК KAIROS (Shinobi_Di: «накопительный навык для анализа рынка и принятия решения… не дневник, а структура, которая
# каждый раз отшлифовывается»). Источник — data/skill.json (правит Kairos по разделу «🥋 Навык» в docs/README_KAIROS.md).
# Здесь: проверка, что навык не расползся в дневник, и живые цифры (data.json → skill). На сигналы, счета и риск не влияет.
import json
S = json.load(open('../data/skill.json')); D = json.load(open('data.json')); V = D.get('views') or {}
ids = ['cal', 'bg', 'pic', 'who', 'news', 'sum', 'act', 'chk']; er = []
if [s['id'] for s in S['steps']] != ids: er.append('шаги и их порядок постоянные: ' + ' '.join(ids))
for s in S['steps']:
    if not 1 <= len(s['do']) <= 3: er.append(f"{s['id']}: действий должно быть 1–3")
    if any(len(x) > 130 for x in s['do']) or len(s.get('why', '')) > 200: er.append(f"{s['id']}: слишком длинно")
    if s['st'] not in ('law', 'ok', 'try'): er.append(f"{s['id']}: статус law/ok/try")
if len(S.get('no', [])) > 5 or len(S['rules']) > 3: er.append('«не берём» до 5, правил до 3')
if S['log'][0]['v'] != S['ver']: er.append('у новой версии нет записи в log')
if er: raise SystemExit('✘ навык: ' + '; '.join(er))
F = V.get('factors') or {}; NM = {'wind': 'ветер', 'etf': 'фонды', 'tl': 'пробои', 'print': 'отпечаток', 'fund': 'фандинг', 'news': 'новости'}
for s in S['steps']: s['live'] = [[NM[k], F[k]['ok'], F[k]['n']] for k in s.get('live', []) if k in F]
# как работает каждая версия навыка: взгляды с полем sk (номер версии), только засчитанные
sk = {x['id']: x.get('sk') for x in json.load(open('../data/views.json'))['items']}; B = {k: v / 100 for k, v in (V.get('base') or {}).items()}; G = {}
for x in V.get('items', []):
    v = sk.get(x['id'])
    if not v or 'brier' not in x: continue
    g = G.setdefault(str(v), [0, 0, 0., 0.]); g[0] += 1; g[1] += bool(x.get('hit')); g[2] += x['brier']; g[3] += sum((B.get(k, 0) - (k == x['out'])) ** 2 for k in ('up', 'flat', 'down'))
S['res'] = {v: {'n': g[0], 'hit': g[1], 'bss': round(1 - g[2] / g[3], 3) if g[3] else None} for v, g in G.items()}
S['log'] = S['log'][:6]; D['skill'] = S
json.dump(D, open('data.json', 'w'), ensure_ascii=False, separators=(',', ':')); print('навык: версия', S['ver'], '· шагов', len(S['steps']), '· засчитано по версиям', S['res'] or 'пока нет')
