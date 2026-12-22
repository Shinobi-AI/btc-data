# 22.12.2026: проверка ТЕКСТА для голоса Kairos (Shinobi_Di: «запинается, ударение не туда, вместо Шиноби Ди — просто Шиноби»).
# Числа: падеж после «около/от/до/из/больше…», даты и годы — порядковыми. Здесь — проверка, что num2words на сервере понимает
# case= и to=, и список всех абзацев, где озвучка чисел изменилась. Итог — data/research/voice_text_check.json.
import json, subprocess, sys
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'num2words'], check=True)
sys.path.insert(0, 'build')
from num2words import num2words
import voice_plan, voice_text as V
n2w = lambda x, **k: num2words(x, lang='ru', **k)
old = lambda x, **k: num2words(x, lang='ru')
sup = {}
for nm, f in [('4 род.', lambda: n2w(4, case='genitive')), ('43600 род.', lambda: n2w(43600, case='genitive')), ('0,8 род.', lambda: n2w(0.8, case='genitive')),
              ('17 поряд. род.', lambda: n2w(17, to='ordinal', case='genitive')), ('2024 поряд. род.', lambda: n2w(2024, to='ordinal', case='genitive')),
              ('2022 поряд. предл.', lambda: n2w(2022, to='ordinal', case='prepositional')), ('2026 поряд. им.', lambda: n2w(2026, to='ordinal'))]:
    try: sup[nm] = f()
    except Exception as e: sup[nm] = 'ОШИБКА: ' + repr(e)[:120]
for k, v in sup.items(): print(k, '→', v)
C, _ = voice_plan.plan()
diff = []
for c in C:
    for i, raw in enumerate(c['items']):
        a, b = V.say(raw, old), V.say(raw, n2w)
        if a != b: diff.append({'f': c['key'], 'i': i, 'было': a, 'стало': b})
print('абзацев с изменённым чтением чисел:', len(diff))
for d in diff[:40]: print('\n', d['f'], d['i'], '\n  было:', d['было'][:300], '\n  стало:', d['стало'][:300])
json.dump({'support': sup, 'diff': diff}, open('data/research/voice_text_check.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
