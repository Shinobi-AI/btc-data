# «Игра на понижение» для BTC: кто будет продавать принудительно — проверка на истории 2014–2026
import csv, math, bisect, json, datetime as dt
D='/home/claude/btc-data/data/'
def rd(f):
  with open(D+f) as h: r=csv.reader(h); hd=next(r); return hd,[x for x in r if x]
hd,cm=rd('coinmetrics_btc.csv'); I={k:i for i,k in enumerate(hd)}
days=[r[0] for r in cm]; px=[float(r[I['PriceUSD']]) for r in cm]
mvrv=[float(r[I['CapMVRVCur']]) for r in cm]; hr=[float(r[I['HashRate']] or 'nan') for r in cm]; iss=[float(r[I['IssTotUSD']] or 'nan') for r in cm]
n=len(days); idx={d:i for i,d in enumerate(days)}
def sma(a,k):
  o=[None]*len(a);s=0
  for i,v in enumerate(a):
    s+=v
    if i>=k: s-=a[i-k]
    if i>=k-1: o[i]=s/k
  return o
# weekly/irregular series → daily (последнее известное значение; публикация с задержкой 7 дн для недельных)
def daily(f,col=1,lag=0):
  h,r=rd(f);pts=sorted((dt.date.fromisoformat(x[0])+dt.timedelta(days=lag),float(x[col])) for x in r if x[col] not in('','.'))
  ks=[p[0] for p in pts];o=[None]*n
  for i,d in enumerate(days):
    j=bisect.bisect_right(ks,dt.date.fromisoformat(d))-1
    if j>=0:o[i]=pts[j][1]
  return o
stl=daily('fred_STLFSI4.csv',lag=7); nfci=daily('fred_NFCI.csv',lag=7); icsa=daily('fred_ICSA.csv',lag=5)
stab=daily('stablecoins_total.csv')
# индикаторы
rp=[px[i]/mvrv[i] for i in range(n)]                       # реализованная цена (средняя цена входа сети)
hr30,hr60=sma(hr,30),sma(hr,60)
ribbon=[None if hr60[i] is None else (1 if hr30[i]<hr60[i] else 0) for i in range(n)]   # 1 = капитуляция майнеров
hp=[iss[i]/hr[i] if hr[i]>0 else None for i in range(n)]    # hashprice: доход на единицу хешрейта
def chg(a,k):return [None if i<k or a[i] is None or a[i-k] in(None,0) else a[i]/a[i-k]-1 for i in range(n)]
hp365=chg(hp,365)
icsa26=[None if i<182 or icsa[i] is None or icsa[i-182] is None else icsa[i]/min(x for x in icsa[i-182:i+1] if x)-1 for i in range(n)]  # рост пособий от минимума за полгода
stab30=chg(stab,30)
IND={'MVRV':mvrv,'Цена/реализ.':[px[i]/rp[i] for i in range(n)],'Hash ribbon (1=капитуляция)':ribbon,'Hashprice за год':hp365,
     'Стресс STLFSI4':stl,'Фин.условия NFCI':nfci,'Пособия от мин. 26 нед':icsa26,'Стейблкоины 30д':stab30}
# цели: доходность через 30/90/180 дней и «обвал ≥30% в ближайшие 90 дней»
def fwd(i,k):return px[i+k]/px[i]-1 if i+k<n else None
def crash(i,k=90):
  if i+k>=n:return None
  return 1 if min(px[i+1:i+k+1])/px[i]-1<=-0.30 else 0
start=idx['2014-01-01']
def report(name,a,splits=(('2014–2019','2014-01-01','2019-12-31'),('2020–2026','2020-01-01','2026-12-31'))):
  out={'name':name}
  for lab,a0,a1 in splits:
    I0,I1=idx.get(a0,0),min(idx.get(a1,n-1),n-1)
    vals=[(i,a[i]) for i in range(max(I0,start),I1+1) if a[i] is not None]
    if len(vals)<200: out[lab]='мало данных';continue
    # квинтили по ВСЕМУ отрезку (описательно) — группы: низ 20%, середина, верх 20%
    sv=sorted(v for _,v in vals);lo=sv[int(len(sv)*.2)];hi=sv[int(len(sv)*.8)]
    if name.startswith('Hash ribbon'):groups={'капитуляция':[i for i,v in vals if v==1],'норма':[i for i,v in vals if v==0]}
    else:groups={'низ 20%':[i for i,v in vals if v<=lo],'середина':[i for i,v in vals if lo<v<hi],'верх 20%':[i for i,v in vals if v>=hi]}
    res={}
    for g,ii in groups.items():
      f90=[fwd(i,90) for i in ii if fwd(i,90) is not None];f180=[fwd(i,180) for i in ii if fwd(i,180) is not None];cr=[crash(i) for i in ii if crash(i) is not None]
      if not f90:continue
      med=lambda z:sorted(z)[len(z)//2]
      res[g]={'дней':len(ii),'90д медиана':round(med(f90)*100),'180д медиана':round(med(f180)*100) if f180 else None,'обвал≥30% за 90д':round(sum(cr)/len(cr)*100) if cr else None,'порог':(round(lo,3),round(hi,3)) if 'низ' in g else None}
    base=[crash(i) for i in range(max(I0,start),I1+1) if crash(i) is not None]
    res['база']={'обвал≥30% за 90д':round(sum(base)/len(base)*100)}
    out[lab]=res
  return out
R=[report(k,v) for k,v in IND.items()]
for r in R:
  print('\n=== '+r['name'])
  for lab in ('2014–2019','2020–2026'):
    x=r.get(lab);print(' ',lab, x if isinstance(x,str) else '')
    if isinstance(x,dict):
      for g,v in x.items():print('    ',g,v)
# сейчас
i=n-1;print('\nСЕЙЧАС',days[i],'цена',round(px[i]),'реализ.цена',round(rp[i]),'MVRV',round(mvrv[i],3),'ribbon',ribbon[i],'hashprice за год',hp365[i] and round(hp365[i]*100),'%','STLFSI4',stl[i],'NFCI',nfci[i],'пособия от мин',icsa26[i] and round(icsa26[i]*100,1),'%','стейблы 30д',stab30[i] and round(stab30[i]*100,1),'%')
json.dump({'now':{'d':days[i],'px':px[i],'rp':rp[i],'mvrv':mvrv[i],'ribbon':ribbon[i],'hp365':hp365[i],'stl':stl[i],'nfci':nfci[i],'icsa26':icsa26[i],'stab30':stab30[i]},'R':R},open('/home/claude/hist/burry_out.json','w'),ensure_ascii=False)
