# Взаимодействие систем без заглядывания: T2 (тайминг) × режим S/S2 (направление) × MVRV (размер). Вход назавтра.
src=open('/home/claude/hist/stress_bt.py').read().split("V={}")[0]
src='\n'.join(l for l in src.split('\n') if not l.strip().startswith('print('))
exec(src)
import csv
MVd={}
with open('/home/claude/btc-data/data/coinmetrics_btc.csv') as f:
  r=csv.reader(f);h=next(r);ix=h.index('CapMVRVCur')
  for x in r:
    if x[ix]:MVd[x[0]]=float(x[ix])
mvv=[MVd.get(s) for s in d]
s50=[None]*n;a=0
for i in range(n):
  a+=c[i]
  if i>=50:a-=c[i-50]
  if i>=49:s50[i]=a/50
def bull(i):return sma[i] is not None and c[i]>sma[i]
def beartr(i):return sma[i] is not None and s50[i] is not None and i>=20 and sma[i-20] is not None and c[i]<sma[i] and s50[i]<sma[i] and sma[i]<sma[i-20]
def run3(a0,a1,flt=None,size=None):
  bal=1000.;peak=1000.;mdd=0;i=0;nt=0
  while i<n-2:
    if d[i]<a0 or d[i]>a1:i+=1;continue
    dr=tr(i)
    if dr==0 or (dr>0 and kn(i)) or nfp(i):i+=1;continue
    if flt and not flt(i,dr):i+=1;continue
    k=i+1;e=c[k];mg=0.12*w(i,dr)*(size(i,dr) if size else 1);nom=bal*mg*5;stp=e*(1-dr*0.05);ex=None;add=None
    for j in range(k+1,min(n,k+15)):
      if (dr>0 and L[j]<=stp) or (dr<0 and H[j]>=stp):ex=(j,stp);break
      if add is None and dr*(c[j]/e-1)>0.10:add=c[j];stp=e
    if ex is None:
      if k+14<n:ex=(k+14,c[k+14])
      else:break
    j,px=ex;pnl=nom*dr*(px/e-1)-nom*0.0011
    if add:pnl+=0.5*(nom*dr*(px/add-1)-nom*0.0011)
    bal+=pnl;nt+=1;peak=max(peak,bal);mdd=max(mdd,1-bal/peak);i=j+1
  return round(bal),nt,round(100*mdd)
F={
 'T2 как есть':(None,None),
 'C1 режим: лонг только выше 200д, шорт только в медв. тренде':(lambda i,dr:(dr>0 and bull(i)) or (dr<0 and beartr(i)),None),
 'C2 мягкий режим: против режима — половина размера':(None,lambda i,dr:1 if ((dr>0 and bull(i)) or (dr<0 and not bull(i))) else 0.5),
 'C3 MVRV-размер: лонг ×1,5 при MVRV<1,2, ×0,5 при >2,5; шорт наоборот':(None,lambda i,dr:(1.5 if (mvv[i] or 2)<1.2 else 0.5 if (mvv[i] or 0)>2.5 else 1) if dr>0 else (0.5 if (mvv[i] or 2)<1.2 else 1.5 if (mvv[i] or 0)>2.5 else 1)),
 'C4 = C2 + C3':(None,lambda i,dr:(1 if ((dr>0 and bull(i)) or (dr<0 and not bull(i))) else 0.5)*((1.5 if (mvv[i] or 2)<1.2 else 0.5 if (mvv[i] or 0)>2.5 else 1) if dr>0 else (0.5 if (mvv[i] or 2)<1.2 else 1.5 if (mvv[i] or 0)>2.5 else 1))),
}
P=(('2015-06-01','2019-12-31'),('2020-01-01','2026-12-05'),('2015-06-01','2018-12-31'),('2019-01-01','2022-12-31'),('2023-01-01','2026-12-05'),('2015-06-01','2026-12-05'))
print('(баланс, сделок, просадка%) · 2015–19 | 2020–26 | трети | весь')
base=None
for k,(f,sz) in F.items():
  r=[run3(a,b,f,sz) for a,b in P]
  if base is None:base=r
  win=sum(r[j][0]>base[j][0] for j in (2,3,4))
  print(f'  {k:62}',r,'' if k=='T2 как есть' else f'лучше T2 в третях {win}/3')

# ETF-счета 2024–26 (из реплея, вход назавтра): что будет, если пропускать сделки против режима
import json
J=json.load(open('/home/claude/btc/tools/data.json'));idx={s:i for i,s in enumerate(d)}
def refilter(T,flt):
  b=1000.;bb=1000.;pk=1000;m=0;nt=0
  for t in T:
    r=t['pnl']/bb;bb=t['bal']
    i=idx.get(t['d']);
    if i is None:continue
    if flt(i-1,t['dir']):b*=1+r;nt+=1;pk=max(pk,b);m=max(m,1-b/pk)
  return round(b),nt,round(100*m)
C1=lambda i,dr:(dr>0 and bull(i)) or (dr<0 and beartr(i))
C1s=lambda i,dr:(dr>0 and bull(i)) or (dr<0 and not bull(i))
print('\nETF-счета 2024–26: (баланс, сделок, просадка%) · как есть | режим C1 | мягче: шорт везде ниже 200д')
for k in 'KACDF':
  T=J['replay'][k]['trades'];print(f'  {k}',refilter(T,lambda i,dr:True),refilter(T,C1),refilter(T,C1s))

def run3t(a0,a1,flt):
  bal=1000.;i=0;T=[]
  while i<n-2:
    if d[i]<a0 or d[i]>a1:i+=1;continue
    dr=tr(i)
    if dr==0 or (dr>0 and kn(i)) or nfp(i) or (flt and not flt(i,dr)):i+=1;continue
    k=i+1;e=c[k];mg=0.12*w(i,dr);nom=bal*mg*5;stp=e*(1-dr*0.05);ex=None;add=None
    for j in range(k+1,min(n,k+15)):
      if (dr>0 and L[j]<=stp) or (dr<0 and H[j]>=stp):ex=(j,stp);break
      if add is None and dr*(c[j]/e-1)>0.10:add=c[j];stp=e
    if ex is None:
      if k+14<n:ex=(k+14,c[k+14])
      else:break
    j,px=ex;pnl=nom*dr*(px/e-1)-nom*0.0011
    if add:pnl+=0.5*(nom*dr*(px/add-1)-nom*0.0011)
    bal+=pnl;T.append({'d':d[k],'xd':d[j],'dir':dr,'e':round(e),'x':round(px),'pnl':round(pnl,2),'bal':round(bal,2),'stp':round(stp),'mg':round(mg,3)});i=j+1
  return T
def curve(T,a0):
  out={};b=1000.
  for s in d:
    if s<a0:continue
    for t in T:
      if t['xd']==s:b=t['bal']
    out[s]=b
  return out
def mix(curves,w):
  ks=sorted(set.intersection(*[set(c_.keys()) for c_ in curves]));v=[sum(w[q]*curves[q][k]/1000 for q in range(len(curves)))*1000 for k in ks]
  pk=0;m=0
  for x in v:pk=max(pk,x);m=max(m,1-x/pk)
  return round(v[-1]),round(100*m)
a0='2024-01-11'
t2c1=curve(run3t(a0,'2026-12-05',C1),a0)
print('\nСчёт «Взаимодействие» 2024–26 (закрытые сделки): T2 с режимом + ETF-счёт, капитал пополам')
print('  T2+режим один:',mix([t2c1],[1]))
for k in 'DCF':
  ck=curve(J['replay'][k]['trades'],a0);print(f'  {k} один:',mix([ck],[1]),f'  · 50/50 с T2+режим:',mix([t2c1,ck],[.5,.5]))
ck=curve(J['replay']['K']['trades'],a0);print('  K один:',mix([ck],[1]),'  · 50/50:',mix([t2c1,ck],[.5,.5]))
