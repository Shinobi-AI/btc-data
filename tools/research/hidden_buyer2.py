# ГИПОТЕЗА Shinobi_Di «СКРЫТЫЙ ПОКУПАТЕЛЬ», ВЕРСИЯ 2 — его формулировка 17.12.2026 06:12:
# «По этим всплескам очень хорошо ложится линия по вершинам — наклонная, и при её пробитии, если пробитие выше шума
#  и последнего всплеска, я понимаю, что это хороший лонг… там может быть и пролив, борода из красных свечей, но всё
#  равно впоследствии рост». Версия 1 (hidden_buyer.py) не поймала образец 16.12: порог шёл от медианы за 120 свечей.
#
# ПРАВИЛА ЗАПИСАНЫ ДО ЗАПУСКА; это последняя попытка формализации, результат принимается любым:
#  • Данные: спот Binance BTC/ETH/SOL-USDT, 4Ч и 1Ч, 2020 … сейчас (как в версии 1). d = 2 × покупки по рынку − объём ($).
#  • Шум окна = медиана |d| за 24 свечи до текущей. Всплеск — локальный максимум зелёной дельты (не ниже 2 соседей слева
#    и тех соседей справа, что уже были до текущей свечи — без заглядывания) и d > 2 × шум.
#  • Формация к свече j: в окне [j−24, j−1] три самых больших всплеска, по времени их высоты СНИЖАЮТСЯ (каждый ниже
#    предыдущего) — по ним наклонная (через первый и третий).
#  • Ритм (добавлено Shinobi_Di 17.12 06:14 до запуска): промежутки между всплесками не меньше 3 свечей и примерно равны —
#    короткий ÷ длинный ≥ 0,6 (образец 16.12: 7 и 6 свечей). Отдельно печатается та же формация без условия ритма.
#  • Сигнал на свече j: после третьего всплеска прошло не больше 6 свечей, и d[j] > наклонной в точке j, d[j] > третьего
#    (последнего) всплеска, d[j] > 2 × шум. Пауза после сигнала 12 свечей.
#  • Сделка LONG: вход — открытие следующей свечи; стоп — минимум формации (24 свечи) −0,2% (пролив-«борода» внутри
#    формации не выбивает); тейк 2R; срок 18 свечей; стоп и тейк в одной свече — стоп; комиссия 0,055%×2.
#  • Направление без стопов: доходность от входа через 6 / 12 / 18 свечей (4Ч: 24/48/72ч).
#  • База: вход на любой свече, где d > 2 × шум и d > максимума зелёной дельты за 24 свечи (просто «большая зелёная»),
#    с теми же выходами. И база «все свечи» для направления.
#  • Проверка образца: должен ловиться BTC 4Ч сигнал 16.12.2026 20:00 UTC или 17.12 00:00 (первая свеча после спора).
import os,sys,json,time,datetime as dt
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hidden_buyer import load,ts

def run(A,mode='form',W=24,fee=0.0011,even=True):
  t,o,h,l,c,qv,tb=A.T;d=2*tb-qv;n=len(c)
  from numpy.lib.stride_tricks import sliding_window_view as sw
  noise=np.full(n,np.nan);noise[W:]=np.median(sw(np.abs(d),W),1)[:n-W]          # медиана |d| за 24 свечи ДО j
  out=[];cool=-1
  for j in range(W+30,n-19):
    if j<cool or not np.isfinite(noise[j]) or d[j]<=2*noise[j]:continue
    if mode=='base':
      if d[j]<=d[j-W:j].max():continue
    else:
      # локальный максимум без заглядывания: справа сравниваем только со свечами до j (свеча j — это пробой)
      idx=np.arange(j-W,j);sp=np.array([k for k in idx if d[k]>2*noise[j] and d[k]>0 and d[k]>=d[k-2:k].max() and all(d[k]>=d[m] for m in (k+1,k+2) if m<j)],dtype=int)
      if len(sp)<3:continue
      s3=np.sort(sp[np.argsort(d[sp])[-3:]]);v=d[s3]
      if not (v[0]>v[1]>v[2]):continue
      g1,g2=s3[1]-s3[0],s3[2]-s3[1]                    # 17.12 06:14 Shinobi_Di: «всплески распределены через примерно равное время»
      if min(g1,g2)<3:continue                          # между всплесками есть шум
      if even and min(g1,g2)/max(g1,g2)<0.6:continue     # промежутки примерно равны (образец 16.12: 7 и 6 свечей → 0,86)
      if j-s3[2]>6:continue
      line=v[0]+(v[2]-v[0])*(j-s3[0])/(s3[2]-s3[0])
      if not (d[j]>line and d[j]>v[2]):continue
    e=o[j+1];stp=l[j-W+1:j+1].min()*0.998;R=e-stp
    if R<=0:continue
    tp=e+2*R;res=None
    for k in range(j+1,j+19):
      if l[k]<=stp:res=-1.0;break
      if h[k]>=tp:res=2.0;break
    if res is None:res=float((c[j+18]-e)/R)
    fw=[round(float(c[j+q]/e-1)*100,2) for q in (6,12,18)]
    out.append((int(t[j]),round(res-fee*e/R,3),fw,round(float(R/e*100),2)));cool=j+12
  return out

def summ(res,lab):
  if not res:return {'lab':lab,'n':0}
  r=np.array([x[1] for x in res]);F=np.array([x[2] for x in res]);yr=np.array([time.gmtime(x[0]/1000).tm_year for x in res])
  g=np.random.default_rng(17);bs=[g.choice(r,len(r)).mean() for _ in range(2000)]
  return {'lab':lab,'n':len(r),'avgR':round(float(r.mean()),3),'ci95':[round(float(np.percentile(bs,2.5)),3),round(float(np.percentile(bs,97.5)),3)],
          'в_плюс':round(float((r>0).mean()),2),'стоп_%_медиана':round(float(np.median([x[3] for x in res])),2),
          'направление_%_через_6/12/18':[round(float(F[:,q].mean()),2) for q in range(3)],'доля_вверх_6/12/18':[round(float((F[:,q]>0).mean()),2) for q in range(3)],
          '2020_23':[int((yr<=2023).sum()),round(float(r[yr<=2023].mean()),3) if (yr<=2023).any() else None],
          '2024_26':[int((yr>=2024).sum()),round(float(r[yr>=2024].mean()),3) if (yr>=2024).any() else None]}

def allbars(A):
  c=A[:,4];o=A[:,1];n=len(c);F=np.array([[c[j+q]/o[j+1]-1 for q in (6,12,18)] for j in range(60,n-19,3)])*100
  return {'lab':'все свечи (каждая 3-я)','n':len(F),'направление_%_через_6/12/18':[round(float(F[:,q].mean()),2) for q in range(3)],'доля_вверх_6/12/18':[round(float((F[:,q]>0).mean()),2) for q in range(3)]}

if __name__=='__main__':
  OUT={'main':[],'пул':{},'случаи':{}};P={'form':[],'base':[]}
  for sym in ('BTCUSDT','ETHUSDT','SOLUSDT'):
    for iv in ('4h','1h'):
      A=load(sym,iv);print('==',sym,iv,len(A),ts(A[0,0]),'…',ts(A[-1,0]))
      f=run(A,'form');f0=run(A,'form',even=False);b=run(A,'base');P['form']+=f;P['base']+=b;P.setdefault('f0',[]);P['f0']+=f0
      if sym=='BTCUSDT' and iv=='4h':
        hit=[ts(x[0]) for x in f if x[0]>=int(dt.datetime(2026,12,16,tzinfo=dt.timezone.utc).timestamp()*1000)]
        print('ОБРАЗЕЦ: сигналы с 16.12.2026:',hit or 'НЕТ');OUT['образец']=hit
      for lab,res in (('ФОРМАЦИЯ v2 (с ритмом)',f),('то же без ритма',f0),('база: просто большая зелёная',b)):
        S=summ(res,f'{sym} {iv} {lab}');OUT['main'].append(S);print(json.dumps(S,ensure_ascii=False))
      S=allbars(A);S['lab']=f'{sym} {iv} '+S['lab'];OUT['main'].append(S);print(json.dumps(S,ensure_ascii=False))
      OUT['случаи'][f'{sym} {iv}']=[[ts(x[0]),x[1],x[2]] for x in f]
  for m,lab in (('form','ВСЕ: ФОРМАЦИЯ v2 (с ритмом)'),('f0','ВСЕ: без ритма'),('base','ВСЕ: база')):OUT['пул'][m]=summ(P[m],lab);print('ПУЛ',json.dumps(OUT['пул'][m],ensure_ascii=False))
  os.makedirs('data/research',exist_ok=True);json.dump(OUT,open('data/research/hidden_buyer2.json','w'),ensure_ascii=False,indent=1)
