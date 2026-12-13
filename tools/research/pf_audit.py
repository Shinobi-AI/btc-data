# 13.12.2026 (аудит портфеля, Kairos). Запуск: python3 tools/research/pf_audit.py build/data.json
# Независимая перепроверка портфеля C/E/T3/O: внутридневная просадка (вся позиция — BTC, поэтому худшая точка дня = min(эквити на Low, эквити на High)),
# комиссия на входе, фандинг по дням удержания (и для T3 тоже), проскальзывание на стопах, реальный риск T3.
import json,re,itertools,sys
D=json.load(open(sys.argv[1]))
RP=D['replay'];FROM='2024-01-11';FEE=0.0011
OH={}
for r in (D.get('hist') or [])+D.get('dayx',[])+D['day']:OH[r[0]]=(r[1],r[2],r[3])
days=sorted(d for d in OH if d>=FROM)
FD={k:v for k,v in D['funding']}
def risk_of(k,t):
  if k=='T3':return float(re.search(r'риск ([\d.]+)%',t['why']).group(1))/100
  return 0.015
def sigs(k,cap=None):
  out=[]
  for t in RP[k]['trades']:
    if t['d']<FROM:continue
    st=abs(t['stp']/t['e']-1) if k!='T3' else 0.05
    r=risk_of(k,t)
    if cap and k=='T3':r=min(r,cap)   # срез касается только T3 (у C/E/O и так 1,5%)
    out.append(dict(t,src=k,st=st,r=r))
  return out
def pos_val(t,j,p,slip,close_out=False):
  """стоимость позиции t (без учёта баланса) в день j при цене p"""
  nom=t['nom'];dr=t['dir'];e=t['e']
  v=nom*dr*(p/e-1)
  if t.get('add') and j>=t['addd']:v+=0.5*nom*dr*(p/t['add']-1)
  fu=-nom*dr*sum(FD.get(x,0.0) for x in t['fdays'] if x<=j)
  fee=nom*FEE*(1.5 if t.get('add') else 1)
  return v+fu-fee
def run(keys,maxpos=3,slip=0.0,cap=None,intraday=True,costs=True):
  ev=sorted(itertools.chain(*[sigs(k,cap) for k in keys]),key=lambda t:(t['d'],t['src']))
  B=1000.;opn=[];done=[];skip=0;eqw={};eqc={};ei=0;expo=[]
  for d in days:
    H,L,C=OH[d]
    for t in [t for t in opn if t['xd']<=d]:
      x=t['x']
      if t['how'] in('стоп','безубыток'):x=x*(1-t['dir']*slip)
      pnl=pos_val(t,t['xd'],x,slip) if costs else t['nom']*t['dir']*(x/t['e']-1)+(0.5*t['nom']*t['dir']*(x/t['add']-1) if t.get('add') else 0)
      B+=pnl;t['pnlp']=pnl;opn.remove(t);done.append(t)
    while ei<len(ev) and ev[ei]['d']<=d:
      t=dict(ev[ei]);ei+=1
      if t['d']<d:continue
      if len(opn)>=maxpos:skip+=1;continue
      t['nom']=B*t['r']/t['st'];t['fdays']=[x for x in days if t['d']<x<=t['xd']]
      if t['src']=='T3' and 'добор' in t['why']:
        for x in days:
          if t['d']<x<=t['xd'] and t['dir']*(OH[x][2]/t['e']-1)>0.10:t['add']=OH[x][2];t['addd']=x;break
      opn.append(t)
    def eq(p,useclose=False):
      u=0
      for t in opn:
        q=p
        if not useclose:  # не хуже стопа (стоп сработал бы)
          stp=t['e'] if t.get('add') and d>=t.get('addd','9') else t['stp']
          if t['dir']>0 and q<stp:q=stp*(1-slip)
          if t['dir']<0 and q>stp:q=stp*(1+slip)
        u+=pos_val(t,d,q,slip) if costs else t['nom']*t['dir']*(q/t['e']-1)
      return B+u
    eqc[d]=eq(C,True)
    eqw[d]=min(eq(L),eq(H),eqc[d]) if intraday else eqc[d]
    if len(opn)>=2:expo.append(len(set(t['dir'] for t in opn))==1)
  def mdd(v):
    pk=0;m=0
    for x in v:pk=max(pk,x);m=max(m,1-x/pk)
    return m
  # пик берём по закрытиям, дно — по худшей точке дня
  pk=0;mw=0
  for d in days:
    pk=max(pk,eqc[d]);mw=max(mw,1-eqw[d]/pk)
  v=[eqc[d] for d in days];yrs=len(days)/365
  half={}
  for a,b in(('2024-01-11','2025-01-01'),('2025-01-01','2027-01-01')):
    s=[eqc[d] for d in days if a<=d<b];half[a[:4]]=s[-1]/s[0]-1
  w30=min(v[i+30]/v[i]-1 for i in range(len(v)-30))
  maxr=max((t['r'] for t in done),default=0)
  # максимум одновременного риска по стопам (в % от баланса в момент)
  return dict(bal=v[-1],cagr=(v[-1]/1000)**(1/yrs)-1,ddc=mdd(v),ddw=mw,w30=w30,n=len(done),skip=skip,half=half,
              same=(sum(expo)/len(expo) if expo else 0),nexp=len(expo),maxr=maxr,done=done)
def line(name,r):
  print(f"{name:34} ${r['bal']:6.0f} год {r['cagr']*100:4.0f}%  DD закр {r['ddc']*100:4.1f}%  DD внутри дня {r['ddw']*100:4.1f}%  30дн {r['w30']*100:5.1f}%  сд {r['n']:3} проп {r['skip']:2}  2024 {r['half']['2024']*100:+4.0f}% 25–26 {r['half']['2025']*100:+4.0f}%")
combos=[['C','E'],['C','E','T3'],['C','E','O'],['C','E','T3','O']]
print('=== A. Как в portfolio.py (закрытия, без начисления расходов по открытым) ===')
for k in combos:line('+'.join(k),run(k,intraday=False,costs=True))
print('\n=== B. Внутридневная просадка + комиссии + фандинг (T3 тоже) ===')
R={}
for k in combos:R['+'.join(k)]=r=run(k);line('+'.join(k),r)
print('\n=== C. B + проскальзывание 0,3% на стопах ===')
for k in combos:line('+'.join(k),run(k,slip=0.003))
print('\n=== D. B, но T3 ограничен риском 1,5% — ТАК ТЕПЕРЬ В ФАВОРИТЕ (paper.py merge_pf) ===')
for k in combos[1:2]+combos[3:]:line('+'.join(k)+' (T3≤1,5%)',run(k,cap=0.015))
print('\n=== E. Компоненты по отдельности (тот же счёт $1000, B-метод) ===')
for k in ['C','E','T3','O']:
  r=run([k]);dn=r['done'];w=[t for t in dn if t['pnlp']>0];gp=sum(t['pnlp'] for t in w);gl=-sum(t['pnlp'] for t in dn if t['pnlp']<=0)
  top=max(dn,key=lambda t:t['pnlp'])
  line(k,r);print(f"{'':34} побед {len(w)}/{len(dn)}  PF {gp/gl if gl else 99:.2f}  лучшая сделка {top['d']} ${top['pnlp']:.0f} = {top['pnlp']/(r['bal']-1000)*100:.0f}% всей прибыли  макс. риск сделки {r['maxr']*100:.1f}%")
print('\n=== F. Совместная экспозиция (B-метод) ===')
for k,r in R.items():print(f"{k:14} дней с ≥2 позициями: {r['nexp']:4}, из них все в одну сторону: {r['same']*100:.0f}%")
print('\n=== G. Без лучшей сделки каждого компонента (устойчивость) ===')
for k in combos[1:]:
  base=run(k)
  # убираем лучшую сделку T3 и O
  for drop in [x for x in ('T3','O') if x in k]:
    best=max([t for t in base['done'] if t['src']==drop],key=lambda t:t['pnlp'])
    keep=RP[drop]['trades'];RP[drop]['trades']=[t for t in keep if t['d']!=best['d']]
    line('+'.join(k)+f' без лучшей {drop} ({best["d"]})',run(k));RP[drop]['trades']=keep
