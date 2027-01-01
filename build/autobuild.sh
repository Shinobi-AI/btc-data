#!/bin/bash
# Автосборка страницы без Kairos (10.12.2026): данные робота → счета → вставка в страницу → index.html.
set -e
cd "$(dirname "$0")"
python3 robot_sync.py ..          # свежие данные робота (свечи, ETF, фандинг, деривативы, стресс, S/S2)
python3 paper.py                  # все счета и реплей (вход на следующем закрытии)
python3 shadow.py >/dev/null || echo '⚠ тень стопов не посчитана'   # 22.12: наблюдение, на сигналы не влияет
python3 macro_compass.py          # макро-компас: ветер и пометки (фон, на сигналы не влияет)
python3 prints.py || echo '⚠ отпечатки дельты не посчитаны'   # 17.12: наблюдение, на сигналы не влияет
python3 confluence.py || echo "⚠ совокупность факторов не посчитана"   # 17.12: наблюдение, на сигналы не влияет
python3 trendlines.py || echo "⚠ авто-наклонные не посчитаны"   # 20.12: наблюдение, на сигналы не влияет
python3 ranges.py || echo "⚠ блоки не посчитаны"   # 20.12: наблюдение, на сигналы не влияет
python3 watch4h.py || echo "⚠ журнал 4Ч не обновлён"   # 21.12: после каждой закрытой свечи 4Ч, наблюдение, на сигналы не влияет
python3 views.py || echo "⚠ взгляды Kairos не сверены"   # 27.12: журнал «Взгляд Kairos», зачёт через 24 ч, наблюдение
python3 skill.py || echo "⚠ навык не обновлён"   # 02.01.2027: 🥋 Навык Kairos (data/skill.json), на сигналы не влияет
python3 hyp.py || echo "⚠ гипотезы не обновлены"   # 19.12: таблица «в работе», сработавшие разборы → дневник
python3 visits.py || echo "⚠ заходы не записаны"   # 01.01.2027: число заходов по дням для графика у счётчика
python3 book.py || echo "⚠ книга не собрана"   # 20.12: вкладка «Книга» (book/kodeks.md), на сигналы не влияет
python3 updater.py validate data.json
python3 check_invariants.py        # 14.12: ключевые решения закона на месте (защита от правки старой копии)
(cd .. && python3 tools/research/exit_audit.py >/dev/null) || { echo '✘ аудит входов/стопов/сроков: есть замечания (tools/research/exit_audit.py)'; exit 1; }   # 15.12
python3 updater.py inject btc_cycle_map.html data.json
{ cat head.html; cat btc_cycle_map.html; printf '</body></html>'; } > ../index.html
(cd .. && python3 tools/tests/test_math.py >/dev/null) || { echo '✘ тесты математики (tools/tests/test_math.py): формула движка или индикатора сломана'; exit 1; }   # 16.12 (аудит DeepSeek №2); 17.12 — после сборки index.html, чтобы браузерная часть проверяла свежую страницу
python3 - <<'P'
import json;D=json.load(open('data.json'));print('сборка: день',D['day'][-1][0],'| C',D['replay']['C']['bal'],'| E',D['replay']['E']['bal'])
P
