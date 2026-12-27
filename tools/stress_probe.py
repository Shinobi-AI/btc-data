"""27.12.2026: проба автоударений (Shinobi_Di: «ударения бывают не туда, по одному править долго — надо автоматизировать»).
Silero Stress (MIT, pip silero-stress: ~4 млн словоформ, омографы по контексту) расставляет «+» перед ударной гласной;
переводим в знак U+0300 после гласной — именно его наш голос (Qwen3-TTS) слушается (проверено на «дэмо/бìржи/биржевы̀х»).
Вход: notes/ranks.txt, строки из аргумента (по умолчанию 0,4,8 — Асигару, Кэнси, Сёгун). Выход: notes/ranks_stress.txt."""
import re, sys
from silero_stress import load_accentor
acc = load_accentor()
L = [l.strip() for l in open('notes/ranks.txt', encoding='utf-8') if l.strip()]
idx = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else '0,4,8').split(',')]
V = 'аеиоуыэюяАЕИОУЫЭЮЯ'
out = []
for i in idx:
    s = acc(L[i])
    s = re.sub(r'\+([' + V + '])', lambda m: m.group(1) + '\u0300', s).replace('+', '')
    out.append(s); print(i, s, flush=True)
open('notes/ranks_stress.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
