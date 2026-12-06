# Индекс принудительных продаж (Kairos 06.12.2026): MVRV + кредит (NFCI) + пособия; быстрая/медленная; проверка и взаимодействие с трендом T2
import csv,json,bisect,math,datetime as dt
D='/home/claude/btc-data/data/'
J=json.load(open('/home/claude/btc/tools/data.json'))
def rd(f):
  with open(D+f) as h:r=csv.reader(h);hd=next(r);return hd,[x for x in r if x]
hd,cm=rd('coinmetrics_btc.csv');I={k:i for i,k in enumerate(hd)}
MV={x[0]:float(x[I['CapMVRVCur']]) for x in cm}
rows=[tuple(r[:4]) for r in J['hist']]+[tuple(r[:4]) for r in J['dayx']]+[tuple(r[:4]) for r in J['day']]
seen=set();R=[]
for r in rows:
  if r[0] in seen:continue
  seen.add(r[0]);R.append(r)
R.sort();d=[r[0] for r in R];H=[r[1] for r in R];L=[r[2] for r in R];c=[r[3] for r in R];n=len(c)
def ser(f,lag):
  _,x=rd(f);p=sorted((dt.date.fromisoformat(a[0])+dt.timedelta(days=lag),float(a[1])) for a in x if a[1] not in('','.'));ks=[q[0] for q in p]
  o=[]
  for s in d:
    j=bisect.bisect_right(ks,dt.date.fromisoformat(s))-1;o.append(p[j][1] if j>=0 else None)
  return o
nf=ser('fred_NFCI.csv',7);ic=ser('fred_ICSA.csv',5)
mv=[MV.get(s) for s in d]
ic26=[None if i<182 or ic[i] is None else ic[i]/min(v for v in ic[i-182:i+1] if v)-1 for i in range(n)]
def prank(a,i,hist):  # доля прошлых значений ≤ текущего (без заглядывания)
  v=a[i];h=hist
  if v is None or len(h)<365:return None
  return bisect.bisect_right(h,v)/len(h)
import bisect as B
hm,hn,hl=[],[],[];Ridx=[None]*n
for i in range(n):
  rm=prank(mv,i,hm) if mv[i] else None;rn=prank(nf,i,hn);rl=prank(ic26,i,hl)
  if None not in (rm,rn,rl):Ridx[i]=((rm+(1-rn)+(1-rl))/3-0.5)*200
  if mv[i]:B.insort(hm,mv[i])
  if nf[i] is not None:B.insort(hn,nf[i])
  if ic26[i] is not None:B.insort(hl,ic26[i])
def ema(a,k):
  o=[None]*n;e=None;al=2/(k+1)
  for i,v in enumerate(a):
    if v is None:continue
    e=v if e is None else e+al*(v-e);o[i]=e
  return o
fast,slow=ema(Ridx,7),ema(Ridx,30)
def fwd(i,k):return c[i+k]/c[i]-1 if i+k<n else None
def crash(i,k=90):return None if i+k>=n else int(min(L[i+1:i+k+1])/c[i]-1<=-0.30)
med=lambda z:sorted(z)[len(z)//2] if z else None
print('Индекс риска (медленная): >0 — давление продавцов растёт, <0 — продавцы выдохлись')
for lab,a0,a1 in (('2016–2019','2016-01-01','2019-12-31'),('2020–2026','2020-01-01','2026-12-31')):
  ii=[i for i in range(n) if a0<=d[i]<=a1 and slow[i] is not None]
  base=[crash(i) for i in ii if crash(i) is not None]
  print(f'\n{lab}: база обвал≥30%/90д {round(100*sum(base)/len(base))}%')
  for g,f in (('slow < −30',lambda v:v<-30),('−30..0',lambda v:-30<=v<0),('0..+30',lambda v:0<=v<30),('> +30',lambda v:v>=30)):
    q=[i for i in ii if f(slow[i])];cr=[crash(i) for i in q if crash(i) is not None];f180=[fwd(i,180) for i in q if fwd(i,180) is not None]
    if q:print(f'  {g:12} дней {len(q):4}  обвал {round(100*sum(cr)/max(1,len(cr))):3}%  180д медиана {round(100*med(f180)) if f180 else "—"}%')
# --- взаимодействие с трендом T2 (те же правила, что в paper.py)
def emaL(a,k):
  o=[];e=a[0];al=2/(k+1)
  for v in a:e=e+al*(v-e);o.append(e)
  return o
m=[x-y for x,y in zip(emaL(c,12),emaL(c,26))]
sma=[None]*n;acc=0
for i in range(n):
  acc+=c[i]
  if i>=200:acc-=c[i-200]
  if i>=199:sma[i]=acc/200
def tr(i):
  if i<40:return 0
  if c[i]>max(H[i-20:i]) and m[i]>0 and m[i]>m[i-3]:return 1
  if c[i]<min(L[i-20:i]) and m[i]<0 and m[i]<m[i-3]:return -1
  return 0
kn=lambda i:c[i]/max(H[max(0,i-30):i+1])-1<-0.10 and m[i]<0
def w(i,dr):
  x=1.25 if (sma[i] is not None and (c[i]>sma[i])==(dr>0)) else 0.5
  return x*(0.6 if dr*(c[i]/c[i-20]-1)*100>23.2 else 1.15)
def nfp(i):
  q=dt.date.fromisoformat(d[i])
  if q.day<=7 and q.weekday()==4:return True
  q2=q+dt.timedelta(days=1);return q2.day<=7 and q2.weekday()==4
def run(a0,a1,flt=None,size=None):
  bal=1000.;peak=1000.;mdd=0;i=0;nt=0;wins=0
  while i<n-1:
    if d[i]<a0 or d[i]>a1:i+=1;continue
    dr=tr(i)
    if dr==0 or (dr>0 and kn(i)) or nfp(i):i+=1;continue
    if flt and not flt(i,dr):i+=1;continue
    e=c[i];mg=0.12*w(i,dr)*(size(i,dr) if size else 1);nom=bal*mg*5;stp=e*(1-dr*0.05);ex=None;add=None
    for j in range(i+1,min(n,i+15)):
      if (dr>0 and L[j]<=stp) or (dr<0 and H[j]>=stp):ex=(j,stp);break
      if add is None and dr*(c[j]/e-1)>0.10:add=c[j];stp=e
    if ex is None:
      if i+14<n:ex=(i+14,c[i+14])
      else:break
    j,px=ex;pnl=nom*dr*(px/e-1)-nom*0.0011
    if add:pnl+=0.5*(nom*dr*(px/add-1)-nom*0.0011)
    bal+=pnl;nt+=1;wins+=pnl>0;peak=max(peak,bal);mdd=max(mdd,1-bal/peak);i=j+1
  return round(bal),nt,round(100*mdd)
V={}
for X in (0,10,20,30):
  V[f'фильтр ±{X}']=lambda i,dr,X=X:slow[i] is not None and ((dr>0 and slow[i]<X) or (dr<0 and slow[i]>-X))
V['размер по индексу']=None
print('\nТренд T2 и индекс (подбор 2016–19 → проверка 2020–26): баланс от $1000, сделок, макс.просадка %')
print('  без индекса     ',run('2016-01-01','2019-12-31'),run('2020-01-01','2026-12-31'))
for k,f in V.items():
  if f:print(f'  {k:16}',run('2016-01-01','2019-12-31',f),run('2020-01-01','2026-12-31',f))
sz=lambda i,dr:(1 if slow[i] is None else max(0.5,min(1.5,1-dr*slow[i]/100)))
print('  размер ×(1−dir·idx/100)',run('2016-01-01','2019-12-31',size=sz),run('2020-01-01','2026-12-31',size=sz))
k=n-1
while Ridx[k] is None:k-=1
print('\nСЕЙЧАС',d[k],'индекс',round(Ridx[k]),'быстрая',round(fast[k]),'медленная',round(slow[k]),'| MVRV',mv[k],'NFCI',nf[k],'пособия от мин',round(ic26[k]*100,1),'%')
json.dump({'d':d,'fast':[None if v is None else round(v,1) for v in fast],'slow':[None if v is None else round(v,1) for v in slow]},open('/home/claude/hist/stress_series.json','w'))

# --- самостоятельный счёт S по индексу (спот, без плеча; комиссия 0,1% за смену позиции)
def acct(a0,a1,pos):
  bal=1000.;p0=0;peak=1000;mdd=0;ch=0;bh=None
  for i in range(n-1):
    if d[i]<a0 or d[i]>a1 or slow[i] is None:continue
    if bh is None:bh=c[i]
    p=pos(i)
    if p!=p0:bal*=1-0.001*abs(p-p0);ch+=1;p0=p
    bal*=1+p0*(c[i+1]/c[i]-1);peak=max(peak,bal);mdd=max(mdd,1-bal/peak)
  return round(bal),ch,round(100*mdd),round(1000*c[i]/bh)
RULES={
 'держать, если медл.<0':lambda i:1 if slow[i]<0 else 0,
 'держать, если медл.<+30':lambda i:1 if slow[i]<30 else 0,
 'держать, если быстр.>медл. и медл.<+30':lambda i:1 if (fast[i]>slow[i] and slow[i]<30) else 0,
 'лонг <0, шорт >+30 (x1)':lambda i:1 if slow[i]<0 else (-1 if slow[i]>30 else 0),
}
print('\nСчёт S по индексу: (баланс, смен позиции, просадка %, просто держать BTC)')
for k,f in RULES.items():print(f'  {k:40}',acct('2016-01-01','2019-12-31',f),acct('2020-01-01','2026-12-31',f))

# --- счёт накопления: каждую неделю $100 в BTC, но только когда медленная < порога; сравнение с покупкой каждую неделю
def dca(a0,a1,thr):
  inv=btc=0;inv2=btc2=0;last=None
  for i in range(n):
    if d[i]<a0 or d[i]>a1 or slow[i] is None:continue
    last=i
    if dt.date.fromisoformat(d[i]).weekday()!=0:continue
    inv2+=100;btc2+=100/c[i]
    if slow[i]<thr:inv+=100;btc+=100/c[i]
  e=c[last]
  return dict(вложено=inv,средняя=round(inv/btc) if btc else None,итог=f'{round((btc*e/inv-1)*100) if inv else 0:+}%',всегда_средняя=round(inv2/btc2),всегда_итог=f'{round((btc2*e/inv2-1)*100):+}%')
for thr in (-30,-15,0):
  print(f'\nНакопление при медленной < {thr}:');print('  2016–19',dca('2016-01-01','2019-12-31',thr));print('  2020–26',dca('2020-01-01','2026-12-31',thr))
