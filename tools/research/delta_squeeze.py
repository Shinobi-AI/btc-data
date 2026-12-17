# НЕЗАВИСИМЫЙ ТЕСТ ФОРМАЦИИ Shinobi_Di «ВЖИМ У УРОВНЯ» НА ДЕЛЬТЕ (17.12.2026)
#
# ПРАВИЛА ЗАПИСАНЫ ДО ЗАПУСКА (предрегистрация) и после результатов не меняются. Сетка в конце — только показать
# устойчивость, лучший вариант из неё НЕ выбирается.
#
# Данные: Binance USDⓈ-M фьючерс BTCUSDT, свечи 3 мин, 2023-01…2026-11 (data.binance.vision, с taker buy).
# Дельта свечи d = 2 × (покупки по рынку в $) − (весь объём в $).
#
# LONG (зеркально SHORT):
#  1. Уровень L = минимум цены за 20 ч, не считая последнего часа; касаний уровня (минимум свечи в пределах +0,10%)
#     не меньше 2, разнесённых хотя бы на 30 мин.
#  2. Цена у уровня: минимум последних 3 ч — в пределах −0,20…+0,30% от L, и за эти 3 ч ни одного закрытия ниже L −0,15%
#     (уровень держит).
#  3. В последние 3 ч: три самых больших зелёных пика дельты (локальные максимумы ±3 свечи) по времени убывают
#     (каждый ≤ 85% предыдущего), три самых больших красных пика по модулю растут (каждый ≥ 115% предыдущего).
#  4. Сигнал: зелёная дельта текущей свечи выше линии через первый и последний зелёный пик, закрытие ≥ L.
#  5. Вход — открытие следующей свечи. Стоп — минимум последних 3 ч −0,05%. Тейк 2R. Срок 4 ч (80 свечей), затем выход
#     по закрытию. Если стоп и тейк в одной свече — считаем стоп. Комиссия 0,055% × 2, проскальзывание стопа 0,02%.
#     Риск (вход − стоп) от 0,10% до 1,5% цены, иначе пропуск. После сигнала 3 ч пауза.
#
# БАЗА для сравнения (без дельты): пункты 1, 2, 5 те же, сигнал — первая свеча с зелёной дельтой (d > 0) и закрытием ≥ L.
# Так видно, что добавляет именно формация дельты, а что даёт просто «уровень держит».
#
# Итог в R: +2 — тейк, −1 — стоп, минус комиссии (отдельно показан итог без комиссий: на 3м комиссия может съедать
# заметную долю R, и важно видеть, есть ли преимущество само по себе). Делим на 2023–2024 и 2025–2026 (вторая половина — проверка).
import os,sys,io,zipfile,json,urllib.request,time
import numpy as np

CACHE=os.environ.get('DS_CACHE','/tmp/bnb3m')
os.makedirs(CACHE,exist_ok=True)
MONTHS=[f'{y}-{m:02d}' for y in range(2023,2027) for m in range(1,13) if (y,m)<=(2026,11)]

def load():
  rows=[]
  for ym in MONTHS:
    fn=f'{CACHE}/BTCUSDT-3m-{ym}.zip'
    if not os.path.exists(fn):
      url=f'https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/3m/BTCUSDT-3m-{ym}.zip'
      for k in range(4):
        try:urllib.request.urlretrieve(url,fn);break
        except Exception as e:
          print('повтор',ym,e,file=sys.stderr);time.sleep(3)
      else:print('нет месяца',ym,file=sys.stderr);continue
    z=zipfile.ZipFile(fn);txt=z.read(z.namelist()[0]).decode()
    for ln in txt.splitlines():
      if not ln or not ln[0].isdigit():continue
      p=ln.split(',');rows.append((int(p[0]),float(p[1]),float(p[2]),float(p[3]),float(p[4]),float(p[7]),float(p[10])))
  a=np.array(rows);a=a[np.argsort(a[:,0])];_,u=np.unique(a[:,0],return_index=True);a=a[u]
  return a

def peaks(d,sign,w=3):
  # локальные экстремумы дельты нужного знака (±w свечей)
  from numpy.lib.stride_tricks import sliding_window_view as sw
  x=d*sign;pad=np.pad(x,(w,w),constant_values=-np.inf);win=sw(pad,2*w+1)
  return np.where((x>0)&(x>=win.max(1)))[0]

def run(A,side=1,M=60,W=400,K=20,touch=0.001,zlo=0.002,zhi=0.003,hold=0.0015,base=False,fee=0.0011,slip=0.0002):
  t,o,h,l,c,qv,tb=A.T;d=2*tb-qv;n=len(c)
  if side<0:  # зеркало для SHORT: переворачиваем цену
    o,h,l,c=-o,-l,-h,-c;d=-d
  from numpy.lib.stride_tricks import sliding_window_view as sw
  pg=peaks(d,1);pr=peaks(d,-1)
  res=[];cool=-1;i=W+1
  lowW=np.full(n,np.nan);lowW[W:]=sw(l,W-K+1).min(1)[:n-W]  # минимум [i-W, i-K]
  while i<n-81:
    if i<cool:i+=1;continue
    L=lowW[i]
    if not np.isfinite(L):i+=1;continue
    lo3=l[i-M+1:i+1].min();ref=abs(L)
    near=(lo3>=L-zlo*ref) and (lo3<=L+zhi*ref)
    if not near or c[i-M+1:i+1].min()<L-hold*ref or c[i]<L:i+=1;continue
    seg=l[i-W:i+1];tch=np.where(seg<=L+touch*ref)[0]
    if len(tch)<2 or tch[-1]-tch[0]<10:i+=1;continue
    if base:
      if d[i]<=0:i+=1;continue
    else:
      g=pg[(pg>=i-M+1)&(pg<i)];r=pr[(pr>=i-M+1)&(pr<i)]
      if len(g)<3 or len(r)<3:i+=1;continue
      g=np.sort(g[np.argsort(d[g])[-3:]]);r=np.sort(r[np.argsort(-d[r])[-3:]])
      gv=d[g];rv=-d[r]
      if not (gv[1]<=0.85*gv[0] and gv[2]<=0.85*gv[1] and rv[1]>=1.15*rv[0] and rv[2]>=1.15*rv[1]):i+=1;continue
      line=gv[0]+(gv[2]-gv[0])*(i-g[0])/max(1,g[2]-g[0])
      if not (d[i]>0 and d[i]>line):i+=1;continue
    e=o[i+1];stp=lo3-0.0005*ref;R=e-stp
    if R<=0.001*abs(e) or R>0.015*abs(e):i+=1;continue
    tp=e+2*R;out=None
    for j in range(i+1,min(n,i+81)):
      if l[j]<=stp:out=(stp-slip*abs(stp)-e)/R;break
      if h[j]>=tp:out=2.0;break
    else:out=(c[min(n-1,i+80)]-e)/R
    gross=out;out-=fee*abs(e)/R
    res.append((int(t[i]),round(float(out),4),round(float(gross),4),round(float(R/abs(e)*100),3)));cool=i+M;i+=1
  return res

def summ(res,lab):
  if not res:return {'lab':lab,'n':0}
  r=np.array([x[1] for x in res]);yr=np.array([time.gmtime(x[0]/1000).tm_year for x in res])
  pf=r[r>0].sum()/max(1e-9,-r[r<0].sum())
  # 95% интервал средней (бутстрэп)
  g=np.random.default_rng(17);bs=np.array([g.choice(r,len(r)).mean() for _ in range(3000)])
  S={'lab':lab,'n':len(r),'win':round(float((r>0).mean()),3),'avgR':round(float(r.mean()),3),'ci':[round(float(np.percentile(bs,2.5)),3),round(float(np.percentile(bs,97.5)),3)],
     'pf':round(float(pf),2),'sumR':round(float(r.sum()),1),
     'avgR_без_комиссий':round(float(np.mean([x[2] for x in res])),3),'стоп_%_медиана':round(float(np.median([x[3] for x in res])),3),
     'by_year':{int(y):[int((yr==y).sum()),round(float(r[yr==y].mean()),3)] for y in sorted(set(yr))},
     'IS_2023_24':[int((yr<=2024).sum()),round(float(r[yr<=2024].mean()),3) if (yr<=2024).any() else None],
     'OOS_2025_26':[int((yr>=2025).sum()),round(float(r[yr>=2025].mean()),3) if (yr>=2025).any() else None]}
  return S

if __name__=='__main__':
  A=load();print('свечей',len(A),'с',time.strftime('%Y-%m-%d',time.gmtime(A[0,0]/1000)),'по',time.strftime('%Y-%m-%d',time.gmtime(A[-1,0]/1000)))
  OUT={'rules':'см. шапку tools/research/delta_squeeze.py','main':[],'grid':[]}
  for side,nm in ((1,'LONG'),(-1,'SHORT')):
    for base in (False,True):
      S=summ(run(A,side,base=base),f"{nm} {'БАЗА (уровень без дельты)' if base else 'ФОРМАЦИЯ'}");OUT['main'].append(S);print(json.dumps(S,ensure_ascii=False))
  for M in (40,60,90):
    for zhi in (0.002,0.003,0.005):
      S=summ(run(A,1,M=M,zhi=zhi),f'LONG формация M={M} zone=+{zhi*100:.1f}%');OUT['grid'].append(S);print('сетка',json.dumps({k:S.get(k) for k in ('lab','n','win','avgR','ci','IS_2023_24','OOS_2025_26')},ensure_ascii=False))
  os.makedirs('data/research',exist_ok=True);json.dump(OUT,open('data/research/delta_squeeze.json','w'),ensure_ascii=False,indent=1)
