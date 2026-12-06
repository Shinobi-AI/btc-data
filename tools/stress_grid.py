# Перебор настроек индекса стресса: состав, быстрая/медленная, пороги; события пересечений. Устойчиво = одинаково в 2016–19 и 2020–26.
import csv,json,bisect,datetime as dt,itertools
D='/home/claude/btc-data/data/';J=json.load(open('/home/claude/btc/tools/data.json'))
def rd(f):
  with open(D+f) as h:r=csv.reader(h);hd=next(r);return hd,[x for x in r if x]
hd,cm=rd('coinmetrics_btc.csv');I={k:i for i,k in enumerate(hd)};MV={x[0]:float(x[I['CapMVRVCur']]) for x in cm}
rows={}
for r in J['hist']+J['dayx']+J['day']:rows.setdefault(r[0],r)
d=sorted(rows);c=[rows[s][3] for s in d];L=[rows[s][2] for s in d];n=len(d)
def ser(f,lag):
  _,x=rd(f);p=sorted((dt.date.fromisoformat(a[0])+dt.timedelta(days=lag),float(a[1])) for a in x if a[1] not in('','.'));ks=[q[0] for q in p];o=[]
  for s in d:j=bisect.bisect_right(ks,dt.date.fromisoformat(s))-1;o.append(p[j][1] if j>=0 else None)
  return o
nf=ser('fred_NFCI.csv',7);ic=ser('fred_ICSA.csv',5);mv=[MV.get(s) for s in d]
ic26=[None if i<182 or ic[i] is None else ic[i]/min(v for v in ic[i-182:i+1] if v)-1 for i in range(n)]
def ranks(a,inv=False):
  h=[];o=[None]*n
  for i,v in enumerate(a):
    if v is not None and len(h)>=365:r=bisect.bisect_right(h,v)/len(h);o[i]=1-r if inv else r
    if v is not None:bisect.insort(h,v)
  return o
RM,RN,RL=ranks(mv),ranks(nf,True),ranks(ic26,True)
def comp(parts):
  o=[None]*n
  for i in range(n):
    v=[p[i] for p in parts]
    if None not in v:o[i]=(sum(v)/len(v)-0.5)*200
  return o
VAR={'M+N+L':comp([RM,RN,RL]),'M':comp([RM]),'N':comp([RN]),'L':comp([RL]),'M+N':comp([RM,RN]),'M+L':comp([RM,RL]),'N+L':comp([RN,RL])}
def ema(a,k):
  o=[None]*n;e=None;al=2/(k+1)
  for i,v in enumerate(a):
    if v is None:continue
    e=v if e is None else e+al*(v-e);o[i]=e
  return o
crash=[None if i+90>=n else int(min(L[i+1:i+91])/c[i]-1<=-0.30) for i in range(n)]
f90=[None if i+90>=n else c[i+90]/c[i]-1 for i in range(n)]
H=(('2016-06-01','2019-12-31'),('2020-01-01','2026-12-31'))
win=[[i for i in range(n) if a<=d[i]<=b] for a,b in H]
base_cr=[sum(crash[i] for i in w if crash[i] is not None)/len([i for i in w if crash[i] is not None]) for w in win]
med=lambda z:sorted(z)[len(z)//2]
base_f=[med([f90[i] for i in w if f90[i] is not None]) for w in win]
res=[];ev=[]
cache={}
for vn,idx in VAR.items():
  for k in (3,5,7,10,14,20,30,45,60,90):cache[(vn,k)]=ema(idx,k)
  for fk,sk in itertools.product((3,5,7,10,14),(20,30,45,60,90)):
    if fk>=sk:continue
    F,S=cache[(vn,fk)],cache[(vn,sk)]
    for T in (20,30,40):
      out=[]
      for h,w in enumerate(win):
        hi=[crash[i] for i in w if S[i] is not None and S[i]>=T and crash[i] is not None];lo=[crash[i] for i in w if S[i] is not None and S[i]<=-T and crash[i] is not None]
        out.append((len(hi),sum(hi)/len(hi)/base_cr[h] if len(hi)>60 else None,len(lo),sum(lo)/len(lo)/base_cr[h] if len(lo)>60 else None))
      if all(o[1] is not None and o[3] is not None for o in out):
        sep=min(o[1] for o in out)-max(o[3] for o in out)  # устойчивое разделение: худший «верх» минус худший «низ»
        res.append((round(sep,2),vn,fk,sk,T,[(o[0],round(o[1],2),o[2],round(o[3],2)) for o in out]))
    # события пересечений быстрой и медленной по зонам медленной
    for zone,zf in (('низ<-30',lambda v:v<=-30),('середина',lambda v:-30<v<30),('верх>+30',lambda v:v>=30)):
      for dirn in (1,-1):
        st=[]
        for h,w in enumerate(win):
          ii=[i for i in w if i>0 and None not in (F[i],S[i],F[i-1],S[i-1]) and zf(S[i]) and ((dirn>0 and F[i-1]<=S[i-1] and F[i]>S[i]) or (dirn<0 and F[i-1]>=S[i-1] and F[i]<S[i]))]
          # не чаще раза в 30 дней
          sel=[];last=-99
          for i in ii:
            if i-last>=30:sel.append(i);last=i
          r=[f90[i] for i in sel if f90[i] is not None];cr=[crash[i] for i in sel if crash[i] is not None]
          st.append((len(r),round((med(r)-base_f[h])*100) if r else None,round(100*sum(cr)/len(cr)) if cr else None))
        if all(x[0]>=5 for x in st) and all(x[1] is not None for x in st) and (st[0][1]>0)==(st[1][1]>0) and min(abs(st[0][1]),abs(st[1][1]))>=10:
          ev.append((min(abs(st[0][1]),abs(st[1][1])),vn,fk,sk,zone,'вверх' if dirn>0 else 'вниз',st))
print('База: обвал≥30%/90д',[round(100*b) for b in base_cr],'медиана 90д',[round(100*b) for b in base_f])
print('\nТОП-12 по устойчивому разделению риска (верх/база минус низ/база в худшей половине):')
for r in sorted(res,reverse=True)[:12]:print(' ',r)
print('\nТекущая M+N+L 7/30 T30:',[r for r in res if r[1:5]==('M+N+L',7,30,30)])
print('\nПересечения быстрой/медленной, устойчивые в обеих половинах (n≥5, сдвиг 90д от базы ≥10 п.п., один знак):',len(ev))
for e in sorted(ev,reverse=True)[:15]:print(' ',e)
