# АУДИТ DeepSeek №4 (18.12.2026): «не лучше ли стратегия случайной?» и «поправка на множественные сравнения».
#
# ПРАВИЛА ЗАПИСАНЫ ДО ЗАПУСКА, результат принимается любым:
#  • ТЕСТ ВРЕМЕНИ ВХОДА. Сделки реплея (C, E, T3, O и фаворит) пересчитываются по ОДНОМУ упрощённому правилу выхода,
#    одинаковому для настоящих и случайных входов: вход — открытие дня входа; стоп на том же % от входа, что у сделки
#    (у T3 со «стопом на цене 1-го входа» — медиана стопов системы); выход по стопу (проскальзывание 0,2%)
#    или по закрытию через H дней (H системы: C/E/T3 — 14, O — 7); комиссия 0,11% за круг. Итог в R (доля стопа).
#  • СЛУЧАЙНЫЕ ВХОДЫ: те же сделки, то же направление, тот же стоп и срок, но дата входа — случайная в том же
#    периоде (с 11.01.2024). 4000 повторов. p = доля повторов, где средний R случайных ≥ среднего R настоящих.
#    Так видно, есть ли умение выбирать МОМЕНТ входа сверх простого «шорт/лонг в этот период».
#  • МНОЖЕСТВЕННЫЕ СРАВНЕНИЯ: по p каждой системы — поправки Бонферрони и Бенджамини–Хохберга на 5 систем и
#    «сколько сравнений выдержал бы» результат при уровне 0,05 (сколько вариантов могли перебирать, не теряя вывода).
#  • Оговорки: даты ETF-эпохи 2024–2026; направление и стоп берутся у настоящих сделок, поэтому тест меряет
#    только выбор момента; это всё ещё та же история, на которой выбирали правила.
import json,csv,datetime as dt,os
import numpy as np

D=json.load(open('build/data.json'));R=D['replay']
rows=[r for r in csv.DictReader(open('data/btc_daily.csv'))]
dates=[r['date'] for r in rows];ix={d:i for i,d in enumerate(dates)}
O=np.array([float(r['open']) for r in rows]);Hh=np.array([float(r['high']) for r in rows]);L=np.array([float(r['low']) for r in rows]);C=np.array([float(r['close']) for r in rows])
FEE=0.0011;SLIP=0.002;START=ix['2024-01-11']
HOLD={'C':14,'E':14,'T3':14,'O':7}

def sim(i,dr,sp,H):
  e=O[i];stop=e*(1-dr*sp)
  for k in range(i,min(i+H,len(C))):
    if dr>0 and L[k]<=stop:x=stop*(1-SLIP);break
    if dr<0 and Hh[k]>=stop:x=stop*(1+SLIP);break
  else:x=C[min(i+H-1,len(C)-1)]
  ret=dr*(x-e)/e-FEE
  return ret/sp

def trades(key):
  T=R[key]['trades'];sps=[abs(t['e']-t['stp'])/t['e'] for t in T if t['stp']!=t['e']];med=float(np.median(sps)) if sps else 0.05
  out=[]
  for t in T:
    if t['d'] not in ix:continue
    sp=abs(t['e']-t['stp'])/t['e'] if t['stp']!=t['e'] else med
    out.append((ix[t['d']],t['dir'],max(sp,0.005),HOLD.get(t['src'],14)))
  return out

g=np.random.default_rng(23);res={}
for key,lab in (('PF','фаворит C+E+T3+O'),('Cc','C'),('Ec','E'),('T3c','T3'),('Oc','O')):
  T=trades(key);real=float(np.mean([sim(i,dr,sp,H) for i,dr,sp,H in T]))
  hi=len(C)-15;sims=[]
  for _ in range(4000):
    sims.append(np.mean([sim(int(g.integers(START,hi)),dr,sp,H) for _,dr,sp,H in T]))
  sims=np.array(sims);p=float((sims>=real).mean())
  res[lab]={'n':len(T),'R_настоящие':round(real,3),'R_случайные_ср':round(float(sims.mean()),3),'случайные_95%':[round(float(np.percentile(sims,2.5)),3),round(float(np.percentile(sims,97.5)),3)],'p':round(max(p,1/4000),4)}
  print(lab,res[lab])
# поправки на множественные сравнения (5 систем)
labs=list(res);ps=np.array([res[k]['p'] for k in labs]);m=len(ps)
order=np.argsort(ps);bh=np.empty(m);prev=1.0
for rank,j in reversed(list(enumerate(order,1))):
  prev=min(prev,ps[j]*m/rank);bh[j]=prev
for k,j in zip(labs,range(m)):
  res[k]['p_бонферрони']=round(min(1,ps[j]*m),4);res[k]['p_BH']=round(float(bh[j]),4)
  res[k]['выдержит_сравнений_при_0.05']=int(0.05/ps[j]) if ps[j]>0 else None
  res[k]['вывод']='лучше случайных входов (после поправки)' if bh[j]<0.05 else 'не отличить от случайных входов'
print(json.dumps(res,ensure_ascii=False,indent=1))
os.makedirs('data/research',exist_ok=True);json.dump(res,open('data/research/random_bench.json','w'),ensure_ascii=False,indent=1)
