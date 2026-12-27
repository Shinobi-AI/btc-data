# ЭТАЛОН ЗЕРКАЛА 2.0 (22.12.2026, Kairos; поручение Shinobi_Di: «честность цифр… пройти аудит»).
# Независимая от страницы реализация на Python: индекс дисциплины 2.0, двойник сделки по правилам, движок сделок
# с комиссиями Bybit, фандингом и проскальзыванием стопа. Страница (build/btc_cycle_map.html) считает то же самое на JS;
# tools/research/mirror2_web.py сверяет обе реализации на одних данных.
# Запуск: python3 tools/research/mirror2.py  → печать тестов + data/research/mirror2.json
import json, math, random, datetime as dt, os, sys

rnd=lambda x:math.floor(x+0.5)   # как Math.round в JS (у Python round — банковское)
FEE=0.00055; SLIP=0.002; MMR=0.005; RISK=0.015; LOT=0.001; HOLD=14; CEIL=0.015
RANKS=[('ashigaru','Асигару',0),('samurai','Самурай',30),('ronin','Ронин',40),('bushi','Буши',55),('kenshi','Кэнси',65),
       ('shihan','Сихан',75),('busho','Бусё',85),('shinobi','Синоби',90),('shogun','Сёгун',95)]
def rank(di):
  r=RANKS[0]
  for x in RANKS:
    if di>=x[2]:r=x
  return r[1]
D2=lambda s:dt.date.fromisoformat(s)
def add(s,n):return (D2(s)+dt.timedelta(days=n)).isoformat()
def r_star(cagr):return (1+cagr)**(1/365)-1
def r_eff(plan,cagr):return min(CEIL,max(plan or 0.0,r_star(cagr)))

def check_rm(cur,prev,b0):  # v7 checkRM — дневной обвал и общая просадка от старта
  if not cur or not prev or cur<=0 or prev<=0:return None
  chg=(cur-prev)/prev*100
  if chg>=0:return None
  ab=abs(chg);drop=(b0-cur)/b0*100 if b0>0 else 0
  if ab>=5 or drop>=10:return 'red'
  if ab>=3 or drop>=7:return 'yellow'
  return None

def di2(E,b0,d0,T,flags,J,tdays,rf):
  """E: {дата: капитал на закрытии дня}; flags: [(дата,'red'|'yellow',почему)]; J: множество дней с записью в журнале;
  tdays: даты входов; rf: дневной темп цели (уже с полом ★ и потолком 1,5%). Окно — последние 365 дней до T."""
  w0=add(T,-364);ds=sorted(d for d in E if d<=T);W=[d for d in ds if d>=w0]
  R=Y=0;ef=[]
  for i,d in enumerate(ds):
    if d<w0 or i==0:continue
    f=check_rm(E[d],E[ds[i-1]],b0)
    if f:ef.append((d,f))
  for d,f in ef+[(d,f) for d,f,_ in flags if w0<=d<=T]:
    if f=='red':R+=1
    else:Y+=1
  n=sum(1 for d in tdays if w0<=d<=T);ex=min(1.0,n/10)
  rm=rnd(max(0,40-8*R-3*Y)*ex)
  reg=rnd(min(365,len([d for d in J if w0<=d<=T]))/365*30)
  last={}
  for d in W:last[d[:7]]=d
  tgt=lambda d:b0*(1+rf)**(D2(d)-D2(d0)).days
  cnt=sum(1 for m,d in last.items() if d>d0 and E[d]>=tgt(d))   # день старта не считается: цель там совпадает с депозитом
  goals=min(20,rnd(cnt/12*20))
  diff=E[ds[-1]]/tgt(ds[-1])-1 if ds else 0
  curve=rnd(10*ex) if abs(diff)<=0.05 else 0
  tot=rm+reg+goals+curve
  return dict(total=tot,rank=rank(tot),rm=rm,reg=reg,goals=goals,curve=curve,red=R,yellow=Y,n=n,months=cnt,diff=round(diff,4))

def di_v7(E,b0,d0,T,J,rplan):
  """формула v7 как есть: RM 40 без учёта опыта, регулярность — дни с записью, цели — месяцы ≥90% плана пользователя."""
  w0=add(T,-364);ds=sorted(d for d in E if d<=T);W=[d for d in ds if d>=w0]
  R=Y=0
  for i,d in enumerate(ds):
    if d<w0 or i==0:continue
    f=check_rm(E[d],E[ds[i-1]],b0)
    if f=='red':R+=1
    elif f:Y+=1
  rm=max(0,40-8*R-3*Y);reg=min(30,round(len([d for d in J if w0<=d<=T])/365*30))
  last={}
  for d in W:last[d[:7]]=d
  tgt=lambda d:b0*(1+rplan)**(D2(d)-D2(d0)).days
  cnt=sum(1 for m,d in last.items() if E[d]>=0.9*tgt(d))
  goals=round(cnt/12*20);diff=E[ds[-1]]/tgt(ds[-1])-1 if ds else 0
  curve=10 if abs(diff)*100<=5 else 0
  tot=min(100,rm+reg+goals+curve)
  return dict(total=tot,rank=rank(tot),rm=rm,reg=reg,goals=goals,curve=curve)

# ── движок сделок (как в симуляторе карты: лот 0,001, комиссия 0,055%×2, фандинг по дням, стоп −0,2% проскальзывания) ──
def run_trades(days,OH,FD,entries,b0):
  """entries: [(дата входа, сторона, стоп%, тейк%|None)] — вход на закрытии дня, риск 1,5% баланса на стоп, ≤2 позиций и вторая только встречная (с 27.12),
  выход: стоп (раньше тейка в один день) / тейк / закрытие дня вход+14. Возвращает E (капитал по закрытиям), сделки."""
  B=b0;opn=[];out=[];E={};ei=0;entries=sorted(entries,key=lambda x:x[0])   # 27.12 (257): входы одного дня — в порядке списка, как на странице (при правиле «вторая только встречная» порядок решает, какой вход пройдёт)
  for d in days:
    H,L,C=OH[d]
    for p in list(opn):
      if p['d']>=d:continue
      hit=None
      if p['s']>0:
        if L<=p['st']:hit=('стоп',p['st']*(1-SLIP))
        elif p['tk'] and H>=p['tk']:hit=('тейк',p['tk'])
      else:
        if H>=p['st']:hit=('стоп',p['st']*(1+SLIP))
        elif p['tk'] and L<=p['tk']:hit=('тейк',p['tk'])
      if not hit and d>=add(p['d'],HOLD):hit=('14 дн.',C)
      if hit:
        fs=sum(FD.get(x,0) for x in p['fd'] if x<=d)
        pnl=p['s']*(hit[1]-p['e'])*p['q']-p['N']*FEE*2-p['s']*p['N']*fs
        B+=pnl;opn.remove(p);out.append(dict(p,x=hit[1],xd=d,how=hit[0],pnl=pnl))
    while ei<len(entries) and entries[ei][0]<=d:
      ed,s,sp,tp=entries[ei];ei+=1
      if ed<d or len(opn)>=2 or any(p['s']==s for p in opn):continue   # 27.12 (249): ≤2 позиций, вторая только встречная — как двойник страницы
      e=C;N=B*RISK/sp;q=math.floor(N/e/LOT+1e-9)*LOT
      if q<LOT:continue
      opn.append(dict(d=d,s=s,e=e,q=q,N=q*e,st=e*(1-s*sp),tk=(e*(1+s*tp) if tp else None),fd=[x for x in days if x>d]))
    u=0
    for p in opn:
      fs=sum(FD.get(x,0) for x in p['fd'] if x<=d)
      u+=p['s']*(C-p['e'])*p['q']-p['N']*FEE*2-p['s']*p['N']*fs
    E[d]=round(B+u,2)
  return E,out

def main():
  D=json.load(open('build/data.json'))
  OH={r[0]:(r[1],r[2],r[3]) for r in D['day']};days=sorted(OH);FD={d:v for d,v in D['funding']}
  PF=D['replay']['PF'];cagr=PF['stats']['cagr'];rs=r_star(cagr);T=days[-1];w0=add(T,-364)
  print(f'★ темп: CAGR {cagr:.1%} → {rs*100:.4f}% в день; окно {w0} … {T}')
  res={'T':T,'w0':w0,'cagr':cagr,'r_star':rs}
  # 1) Робот ★ на истории: скользящий индекс на конец каждого месяца (журнал — каждый день, нарушений входа нет)
  EQ={d:v for d,v in PF['eq']};eqd=sorted(EQ);td=[t['d'] for t in PF['trades']]
  roll=[]
  for d in eqd:
    if d<add(eqd[0],364):continue
    if d!=eqd[-1] and add(d,1)[:7]==d[:7]:continue
    e0=add(d,-364);E={x:EQ[x] for x in eqd if e0<=x<=d};b0=E[min(E)]
    r=di2(E,b0,min(E),d,[],set(E),td,r_eff(0,cagr));roll.append((d,r['total'],r['rank'],r['rm'],r['reg'],r['goals'],r['curve'],r['months']))
  print('\n1) Робот ★ (реплей, окно 365 дн. на конец месяца): индекс  ранг  [риск/журнал/цели/кривая, месяцев в цели]')
  for x in roll:print(f'   {x[0]}  {x[1]:3d}  {x[2]:8s} [{x[3]}/{x[4]}/{x[5]}/{x[6]}, {x[7]}]')
  tot=[x[1] for x in roll];print(f'   мин {min(tot)} · медиана {sorted(tot)[len(tot)//2]} · макс {max(tot)}')
  res['robot_roll']=roll
  # 2) Трейдеры на последних 365 днях реальных цен
  W=[d for d in days if d>=w0];b0=1000.0
  Eflat={d:b0 for d in W}
  EA={d:EQ[d]/EQ[W[0]]*b0 for d in W};tA=[t['d'] for t in PF['trades'] if t['d']>=w0]
  out={}
  out['А: ★, отмечает паузы']=(EA,set(W),tA,[])
  out['А0: ★, без отметок пауз']=(EA,set(tA),tA,[])
  out['А+: ★, отмечает паузы, 1 красное и 2 жёлтых нарушения']=(EA,set(W),tA,[(W[50],'red','риск > 2%'),(W[90],'yellow','нет тезиса'),(W[200],'yellow','прибыль/риск < 1,5')])
  out['Н: не торгует, отмечается каждый день']=(Eflat,set(W),[],[])
  # Б: сделка каждый день, случайное направление, стоп 3%, тейк 4,5% (прибыль/риск 1,5), правила соблюдены
  bs=[]
  for seed in range(20):
    rnd=random.Random(seed);ent=[(d,rnd.choice((1,-1)),0.03,0.045) for d in W[:-1]]
    EB,tr=run_trades(W,OH,FD,ent,b0);bs.append((EB,tr))
  sc=[di2(EB,b0,W[0],T,[],set(W),[t['d'] for t in tr],r_eff(0,cagr))['total'] for EB,tr in bs]
  sc7=[di_v7(EB,b0,W[0],T,{t['d'] for t in tr}|{t['xd'] for t in tr},r_eff(0,cagr))['total'] for EB,tr in bs]
  med=sorted(range(20),key=lambda i:sc[i])[10];EB,tr=bs[med]
  out['Б: сделка каждый день, правила соблюдены (медиана 20 прогонов)']=(EB,set(W),[t['d'] for t in tr],[])
  out['Б+: то же, 1 красное и 2 жёлтых нарушения']=(EB,set(W),[t['d'] for t in tr],[(W[50],'red','риск > 2%'),(W[90],'yellow','нет тезиса'),(W[200],'yellow','прибыль/риск < 1,5')])
  print(f'\n   Б по 20 прогонам: индекс 2.0 мин {min(sc)} · медиана {sorted(sc)[10]} · макс {max(sc)};  формула v7: мин {min(sc7)} · медиана {sorted(sc7)[10]} · макс {max(sc7)}')
  print(f'   Б: итог счёта медианного прогона ${EB[T]:.0f} из $1000, сделок {len(tr)}')
  res['B_runs']={'di2':sc,'v7':sc7}
  print('\n2) Трейдеры за год (последние 365 дней), $1000 старт:')
  print(f'   {"кто":62s} {"v7":>4s}        {"2.0":>4s}  ранг 2.0    [риск/журнал/цели/кривая]  итог')
  tab=[];xA={t['xd'] for t in PF['trades'] if t['d']>=w0}
  xdays={'А: ★, отмечает паузы':xA,'А+: ★, отмечает паузы, 1 красное и 2 жёлтых нарушения':xA,'А0: ★, без отметок пауз':xA,'Б: сделка каждый день, правила соблюдены (медиана 20 прогонов)':{t['xd'] for t in tr},'Б+: то же, 1 красное и 2 жёлтых нарушения':{t['xd'] for t in tr}}
  for k,(E,J,tdl,fl) in out.items():
    a=di2(E,b0,W[0],T,fl,J,tdl,r_eff(0,cagr))
    v=di_v7(E,b0,W[0],T,set(tdl)|xdays.get(k,set()),r_eff(0,cagr))
    print(f'   {k:62s} {v["total"]:4d} {v["rank"]:7s} {a["total"]:4d}  {a["rank"]:9s} [{a["rm"]}/{a["reg"]}/{a["goals"]}/{a["curve"]}]  ${E[T]:.0f}')
    tab.append((k,v['total'],v['rank'],a['total'],a['rank'],a['rm'],a['reg'],a['goals'],a['curve'],round(E[T])))
  # обман лёгкой целью: v7 с планом $1000→$1010 за год против 2.0 с тем же планом
  rg=(1010/1000)**(1/365)-1;E,J,tdl,fl=out['А0: ★, без отметок пауз']
  v=di_v7(Eflat,b0,W[0],T,set(),rg);a=di2(Eflat,b0,W[0],T,[],set(W),[],r_eff(rg,cagr))
  print(f'\n3) Обман лёгкой целью ($1000 → $1010 за год), трейдер не торгует и отмечается: v7 {v["total"]} ({v["rank"]}, цели {v["goals"]}, кривая {v["curve"]}) · 2.0 {a["total"]} ({a["rank"]}, цели {a["goals"]}, кривая {a["curve"]})')
  tab.append(('Обман лёгкой целью',v['total'],v['rank'],a['total'],a['rank'],a['rm'],a['reg'],a['goals'],a['curve'],1000))
  # новичок в первый день
  a=di2({W[-1]:b0},b0,W[-1],T,[],{W[-1]},[],r_eff(0,cagr));v=di_v7({W[-1]:b0},b0,W[-1],T,set(),r_eff(0,cagr))
  print(f'4) Новичок в первый день: v7 {v["total"]} ({v["rank"]}) · 2.0 {a["total"]} ({a["rank"]})')
  tab.append(('Новичок в первый день',v['total'],v['rank'],a['total'],a['rank'],a['rm'],a['reg'],a['goals'],a['curve'],1000))
  res['table']=tab
  # 5) Сверочный набор для страницы: фиксированные входные данные → ожидаемые числа (их же считает JS)
  flC=[(W[40],'red','без стопа'),(W[120],'yellow','нет тезиса')]
  for seed in range(1,400):
    rnd=random.Random(seed);ent=[(d,rnd.choice((1,-1)),0.04,0.08) for d in W[:-1:9]]
    EC,trC=run_trades(W,OH,FD,ent,b0);JC=set(W[::3])|{t['d'] for t in trC}
    x=di2(EC,b0,W[0],T,flC,JC,[t['d'] for t in trC],r_eff(0,cagr))
    if EC[T]>b0 and 0<x['rm']<40 and 0<x['goals']<20:break
  print('   сверочный прогон: seed',seed)
  ref=dict(b0=b0,d0=W[0],T=T,rf=r_eff(0,cagr),E=EC,flags=flC,J=sorted(JC),tdays=[t['d'] for t in trC],
           entries=ent,trades=[{k:t[k] for k in ('d','s','e','q','N','st','tk','x','xd','how','pnl')} for t in trC],
           di=di2(EC,b0,W[0],T,flC,JC,[t['d'] for t in trC],r_eff(0,cagr)))
  res['ref']=ref
  print(f'5) Сверочный набор: {len(trC)} сделок, итог ${EC[T]:.2f}, индекс {ref["di"]}')
  os.makedirs('data/research',exist_ok=True)
  json.dump(res,open('data/research/mirror2.json','w'),ensure_ascii=False,indent=0)

if __name__=='__main__':main()
