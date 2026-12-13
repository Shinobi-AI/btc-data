# Портфель систем на ОДНОМ счёте (13.12.2026, просьба Shinobi_Di «безопасно увеличить доходность»):
# каждая сделка — 1,5% депозита на стоп от баланса в момент входа; одновременно не больше 3 сделок (общий риск ≤ 4,5%).
# Доходность сделки берём из реплея системы в долях её баланса (f = pnl / баланс до сделки) — при риск-размере это и есть
# результат «1,5% на стоп», переносимый на общий счёт. Цена по дням — для просадки с учётом открытых позиций.
import json,math,itertools,sys
D=json.load(open(sys.argv[1] if len(sys.argv)>1 else 'build/data.json'))
RP=D['replay'];RISK=0.015;FROM='2024-01-11'
px={}
for r in (D.get('hist') or [])+D.get('dayx',[])+D['day']:px[r[0]]=r[3]
days=sorted(d for d in px if d>=FROM)
def fr(k):
  T=RP[k]['trades'];out=[];b=1000
  for t in T:
    out.append(dict(t,f=t['pnl']/b,src=k));b=t['bal']
  return [t for t in out if t['d']>=FROM]
def run(keys,maxpos=3):
  ev=sorted(itertools.chain(*[fr(k) for k in keys]),key=lambda t:(t['d'],t['src']))
  B=1000;opn=[];done=[];skip=0;eq={}
  ei=0
  for d in days:
    # выходы на закрытии дня — раньше входов
    for t in [t for t in opn if t['xd']<=d]:
      B+=t['f']*t['be'];opn.remove(t);done.append(t)
    while ei<len(ev) and ev[ei]['d']<=d:
      t=ev[ei];ei+=1
      if t['d']<d:continue
      if len(opn)>=maxpos:skip+=1;continue
      t=dict(t);t['be']=B;opn.append(t)
    u=0
    for t in opn:
      st=abs(t['stp']/t['e']-1) or 0.05
      u+=t['be']*RISK/st*t['dir']*(px[d]/t['e']-1)
    eq[d]=B+u
  v=[eq[d] for d in days];pk=0;dd=0
  for x in v:pk=max(pk,x);dd=max(dd,1-x/pk)
  w=min(v[i+30]/v[i]-1 for i in range(len(v)-30))
  yrs=len(days)/365
  half={}
  for a,b in (('2024-01-11','2025-01-01'),('2025-01-01','2027-01-01')):
    s=[eq[d] for d in days if a<=d<b];half[a[:4]]=s[-1]/s[0]-1
  return {'bal':v[-1],'cagr':(v[-1]/1000)**(1/yrs)-1,'dd':dd,'w30':w,'n':len(done),'skip':skip,'half':half,'eq':eq}
def dret(keys):
  r=run(keys,9);e=r['eq'];return [e[days[i]]/e[days[i-1]]-1 for i in range(1,len(days))]
def corr(a,b):
  ma,mb=sum(a)/len(a),sum(b)/len(b);sa=math.sqrt(sum((x-ma)**2 for x in a));sb=math.sqrt(sum((y-mb)**2 for y in b))
  return sum((x-ma)*(y-mb) for x,y in zip(a,b))/(sa*sb)
base=dret(['C','E'])
cands=[k for k in ('D','F','O','T3','A','B','K','T2','T') if k in RP and RP[k].get('trades')]
print('связь дневных результатов с C+E:')
for k in cands:print(f'  {k}: {corr(base,dret([k])):+.2f}  (сделок с 2024: {len(fr(k))})')
print()
for keys in (['C','E'],['C','E','T3'],['C','E','O'],['C','E','D'],['C','E','F'],['C','E','T3','O'],['C','E','T3','D'],['C','E','T3','O','D']):
  if not all(k in RP for k in keys):continue
  r=run(keys)
  print(f"{'+'.join(keys):12} ${r['bal']:7.0f}  в год {r['cagr']*100:4.0f}%  просадка {r['dd']*100:4.1f}%  худшие 30 дн {r['w30']*100:5.1f}%  сделок {r['n']:3} пропущено {r['skip']:2}  2024 {r['half']['2024']*100:+.0f}% · 2025–26 {r['half']['2025']*100:+.0f}%")
