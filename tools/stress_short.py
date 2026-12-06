_src=open('stress_pick.py').read().split("def hedge")[0]
_src='\n'.join(l for l in _src.split('\n') if not l.startswith(('show(','print(')))
exec(_src)
H_=[r[1] for r in [rows[s] for s in d]]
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
bears=evs(lambda v:v>=30,-1)
def sim(a0,a1,mode,hold=90,stop=None,conf=False,lev=1.0):
  # между сигналами держим BTC (как S); после ▼: кэш или шорт
  bal=1000.;pk=1000;mdd=0;i=0;shorts=0;sw=0
  state=1;until=-1;entry=None
  for i in range(n-1):
    if d[i]<a0 or d[i]>a1:continue
    if i in bears:until=i+hold;entry=None
    if i<until:
      want=0
      if mode=='short':
        ok=(not conf) or (m[i]<0 and sma[i] is not None and c[i]<sma[i])
        if ok:want=-1
      if want==-1 and entry is None and state!=-1:entry=c[i];shorts+=1
      if want==-1 and stop and entry and c[i]>=entry*(1+stop):want=0;until=i  # стоп — выходим в BTC
    else:want=1;entry=None
    if want!=state:bal*=1-0.001;state=want
    r=c[i+1]/c[i]-1;bal*=1+state*r*(lev if state<0 else 1)
    pk=max(pk,bal);mdd=max(mdd,1-bal/pk)
  return round(bal),round(100*mdd),shorts
P=(('2016-06-01','2019-12-31'),('2020-01-01','2026-12-31'),('2016-06-01','2026-12-31'))
def row(nm,**kw):print(f'  {nm:46}',[sim(a,b,**kw) for a,b in P])
print('(баланс, просадка %, шортов) — 2016–19 | 2020–26 | весь период')
row('S: кэш 90 дн.',mode='cash')
row('шорт 90 дн.',mode='short')
row('шорт 30 дн., потом кэш до 90',mode='short',hold=30)
row('шорт 90 дн., стоп +10%',mode='short',stop=0.10)
row('шорт только при MACD<0 и цена<200д',mode='short',conf=True)
row('шорт при MACD<0 и <200д, стоп +10%',mode='short',conf=True,stop=0.10)
row('шорт при MACD<0 и <200д, 60 дн.',mode='short',conf=True,hold=60)
print('  просто держать                                 ',[ (round(1000*c[max(i for i in range(n) if d[i]<=b)]/c[min(i for i in range(n) if d[i]>=a)])) for a,b in P])
