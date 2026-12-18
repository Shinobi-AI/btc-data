# АУДИТ DeepSeek №4, аналог walk-forward (18.12.2026, «делай» — Shinobi_Di): ВЫБОР СОСТАВА ВСЛЕПУЮ.
# Вопрос: если бы в конце 2024 года мы выбирали состав фаворита, видя ТОЛЬКО 2024 год, — что бы выбрали и как бы
# это отработало в 2025–2026? Если и так выбрался бы C+E (+T3/+O) и он хорош на «будущем» — довод против подгонки.
#
# ПРАВИЛА ЗАПИСАНЫ ДО ЗАПУСКА, результат принимается любым:
#  • Кандидаты: все 15 непустых наборов из систем C, E, T3, O. Расчёт — единый движок build/pf_engine.py
#    с издержками фаворита (риск 1,5%, ≤3 позиций, стоп-кран −11%, комиссия, фандинг, проскальзывание стопа 0,2%).
#  • Окно выбора: 11.01.2024 – 31.12.2024. Окно проверки: 01.01.2025 – последний день данных. Счёт в каждом окне — с $1000.
#    Сделки окна — только открытые в нём; движок видит цены только этого окна.
#  • Правило выбора (главное): максимум «доходность / максимальная просадка» в окне выбора.
#    Для устойчивости печатается и выбор по чистой доходности — но решает главное правило.
#  • Ответ: место выбранного набора среди 15 в окне проверки, его итог против среднего по 15 и против фаворита C+E+T3+O.
#  • Оговорка: сами системы C, E, T3, O придуманы, глядя на всю историю; тест проверяет только ВЫБОР СОСТАВА.
import json,sys,os,itertools
sys.path.insert(0,'build')
import pf_engine
D=json.load(open('build/data.json'));RP=D['replay']
OH={}
for r in (D.get('hist') or [])+(D.get('dayx') or [])+D['day']:OH[r[0]]=(r[1],r[2],r[3])
FD={k:v for k,v in D.get('funding',[])}
SYS=('C','E','T3','O');TR0,TR1,TE0='2024-01-11','2024-12-31','2025-01-01'
last=max(OH)

def run(ks,a,b):
  oh={d:v for d,v in OH.items() if a<=d<=b}
  src=[(k,[t for t in RP[k]['trades'] if a<=t['d']<=b]) for k in ks]
  r=pf_engine.run(src,oh,FD,a,risk=0.015,cap=0.015,brake=0.11,slip=0.002)
  s=r.get('stats') or {};ret=s.get('ret');dd=s.get('dd_day') or 0
  return {'ret':ret,'dd':dd,'score':(ret/dd if dd>0 else (ret or 0)*100),'n':s.get('n'),'bal':round(r['bal'],2)}

rows=[]
for m in range(1,5):
  for ks in itertools.combinations(SYS,m):
    a=run(ks,TR0,TR1);b=run(ks,TE0,last)
    rows.append({'набор':'+'.join(ks),'выбор':a,'проверка':b})
pick=max(rows,key=lambda r:r['выбор']['score']);pick2=max(rows,key=lambda r:r['выбор']['ret'] or -9)
test_sorted=sorted(rows,key=lambda r:-(r['проверка']['ret'] or -9))
place=lambda r:1+test_sorted.index(r)
avg=sum(r['проверка']['ret'] for r in rows)/len(rows)
pf=[r for r in rows if r['набор']=='C+E+T3+O'][0]
out={'окна':{'выбор':[TR0,TR1],'проверка':[TE0,last]},
     'выбран_по_доходность_просадка':{'набор':pick['набор'],'в_окне_выбора':pick['выбор'],'на_проверке':pick['проверка'],'место_на_проверке':place(pick)},
     'выбран_по_доходности':{'набор':pick2['набор'],'на_проверке':pick2['проверка'],'место_на_проверке':place(pick2)},
     'фаворит_C+E+T3+O':{'в_окне_выбора':pf['выбор'],'на_проверке':pf['проверка'],'место_на_проверке':place(pf),
                         'место_в_окне_выбора':1+sorted(rows,key=lambda r:-r['выбор']['score']).index(pf)},
     'среднее_15_на_проверке_ret':round(avg,4),
     'все':sorted(rows,key=lambda r:-r['выбор']['score'])}
print(json.dumps({k:v for k,v in out.items() if k!='все'},ensure_ascii=False,indent=1))
for r in out['все']:print(f"{r['набор']:10s} выбор ret {r['выбор']['ret']:+.3f} dd {r['выбор']['dd']:.3f} score {r['выбор']['score']:6.2f} | проверка ret {r['проверка']['ret']:+.3f} dd {r['проверка']['dd']:.3f} n {r['проверка']['n']}")
os.makedirs('data/research',exist_ok=True);json.dump(out,open('data/research/blind_pick.json','w'),ensure_ascii=False,indent=1)
