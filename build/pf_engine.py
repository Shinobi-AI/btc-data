# ЕДИНЫЙ ДВИЖОК ПОРТФЕЛЯ (13.12.2026, Kairos; поручение Shinobi_Di после аудита GPT №4).
# Один расчёт для всего: реплей фаворита, живой счёт Kairos (paper_pf), статистика на сайте, исследования
# (tools/research/pf_audit.py, portfolio.py). Правила:
#  • один счёт; сделка — risk (1,5%) баланса на стоп в момент входа; T3 — своя «сила сигнала», но не выше 1,5%;
#  • одновременно ≤ maxpos (3); новый сигнал при полном счёте — пропуск; выходы дня раньше входов;
#  • стоп-кран: счёт (по закрытым) ниже пика на brake (11%) → новые сделки с половинным риском;
#  • фандинг FD: дата → сумма 3 выплат за сутки (UTC); источник — D['funding'] (архив Binance BTCUSDT с 2020, дни после конца
#    архива — OKX; robot_sync.py); дня нет в FD → 0 (не начисляем). Один и тот же FD — у отдельных счетов (paper.py) и у фаворита.
#  • расходы: комиссия fee (0,11% номинала = 0,055%×2, полный круг; добор T3 — ещё половина), фандинг по дням удержания у ВСЕХ
#    (D['funding']: архив Binance с 2020, дни после конца архива — OKX, три ставки за день; robot_sync.py), проскальзывание slip на стопах
#    (paper.py PF_SLIP=0,2%);
#  • хронология: вход на ЗАКРЫТИИ дня → в день входа позиция живёт только на закрытии (минимум/максимум того дня — ДО входа,
#    не считаем); со следующего дня худшая точка = минимум (LONG) / максимум (SHORT) свечи, но не хуже стопа (стоп бы сработал);
#    в день выхода по времени худшая точка дня тоже считается. Все позиции — BTC, поэтому худшая точка счёта за день =
#    min(счёт при Low, счёт при High).
#  • просадка внутри дня = от пика по закрытиям до худшей точки дня.
import re
RISK=0.015;FEE=0.0011;MAXPOS=3;BRAKE=0.11   # FEE = 0,055% × 2 — ПОЛНЫЙ КРУГ (вход + выход, тейкер Bybit), вычитается один раз на сделку
def trade_risk(t):
  if t.get('rk'):return t['rk']
  m=re.search(r'риск ([\d.]+)%',t.get('why','')) if t.get('src')=='T3' else None
  return float(m.group(1))/100 if m else RISK
def _stopdist(t):return abs(t['stp']/t['e']-1) if t.get('src')!='T3' else 0.05
def run(srcs,OH,FD,FROM,maxpos=MAXPOS,b0=1000.,risk=RISK,cap=RISK,brake=BRAKE,slip=0.0,fee=FEE,funding=True):
  """srcs: [(имя, сделки системы)]. OH: {день:(High,Low,Close)}. FD: {день: фандинг за день}.
  Возвращает trades (с pnl в $ портфеля), skipped, bal, eq (по закрытиям), stats."""
  days=sorted(d for d in OH if d>=FROM)
  ev=[]
  for nm,T in srcs:
    for t in T:
      if t['d']>=FROM and t.get('xd'):ev.append(dict(t,src=nm))
  ev.sort(key=lambda t:(t['d'],t['src']))
  B=b0;PK=b0;opn=[];out=[];skip=[];eqc={};eqw={};ei=0
  def val(t,d,p):
    nom=t['nom'];dr=t['dir']
    v=nom*dr*(p/t['e']-1)
    if t.get('add') and d>=t['addd']:v+=0.5*nom*dr*(p/t['add']-1)
    if funding:
      fs=sum(FD.get(x,0.0) for x in t['fd'] if x<=d)
      fa=sum(FD.get(x,0.0) for x in t['fd'] if t.get('add') and t['addd']<x<=d)
      v-=nom*dr*(fs+0.5*fa)
    return v-nom*fee*(1.5 if t.get('add') and d>=t['addd'] else 1)
  def worst(t,d,p):
    stp=t['e'] if (t.get('add') and d>=t['addd']) else t['stp']
    if t['dir']>0 and p<stp:p=stp*(1-slip)
    if t['dir']<0 and p>stp:p=stp*(1+slip)
    return val(t,d,p)
  for d in days:
    H,L,C=OH[d]
    # 1) худшая точка дня — по позициям, открытым ДО этого дня (включая выходящие сегодня)
    live=[t for t in opn if t['d']<d]
    w=min(B+sum(worst(t,d,L) for t in live),B+sum(worst(t,d,H) for t in live))
    # 2) выходы дня
    for t in sorted([t for t in opn if t['xd']<=d],key=lambda t:t['xd']):
      x=t['x']
      if t.get('how') in('стоп','безубыток','стоп на цене 1-го входа'):x=x*(1-t['dir']*slip)
      pnl=val(t,t['xd'],x);B+=pnl
      opn.remove(t);t['pnl']=round(pnl,2);t['bal']=round(B,2);out.append(t)
    PK=max(PK,B)   # 14.12 (аудит GPT): пик — после ВСЕХ выходов дня, не между ними (порядок закрытий одного дня не влияет на стоп-кран)
    # 3) входы на закрытии
    while ei<len(ev) and ev[ei]['d']<=d:
      t=dict(ev[ei]);ei+=1
      if t['d']<d:continue
      if len(opn)>=maxpos:skip.append({'d':t['d'],'src':t['src'],'dir':t['dir']});continue
      r0=trade_risk(t)*risk/RISK;r=min(r0,cap)   # 14.12: параметр risk теперь реально масштабирует риск (раньше игнорировался; при risk=1,5% ничего не меняется)
      if B<=PK*(1-brake):r*=0.5;t['brake']=True
      t['be']=round(B,2);t['risk']=round(r,5);t['nom']=B*r/_stopdist(t)
      if r0>cap:t['why']=re.sub(r'риск [\d.]+%',f'риск {cap*100:.1f}% (в портфеле)',t.get('why',''))
      t['fd']=[x for x in days if t['d']<x<=t['xd']]
      if t.get('src')=='T3' and 'добор' in t.get('why',''):
        for x in t['fd']:
          if t['dir']*(OH[x][2]/t['e']-1)>0.10:t['add']=OH[x][2];t['addd']=x;break
      opn.append(t)
    c=B+sum(val(t,d,C) for t in opn)
    eqc[d]=c;eqw[d]=min(w,c)
  # 15.12 (аудит-PDF, P0): пропуск фандинга больше не молчит — дни без записи считаются нулём, но помечаются у сделки и в итоге
  fmiss=set()
  for t in out+opn:
    if funding:
      m=[x for x in t.get('fd',[]) if x not in FD]
      if m:t['fund_missing']=m;fmiss.update(m)
  for t in out:
    for k in('fd','nom'):t.pop(k,None)
  out.sort(key=lambda t:(t['d'],t['src']))
  return {'trades':out,'skipped':skip,'bal':round(B,2),'from':FROM,'eq':eqc,'stats':stats(days,eqc,eqw,len(out),len(skip),b0),
          'fund_missing':sorted(fmiss)}
def stats(days,eqc,eqw,n,nskip,b0):
  if len(days)<2:return {}
  # 14.12 (аудит GPT): сначала сравниваем день с пиком, известным ДО этого дня, потом обновляем пик закрытием.
  # Было наоборот: минимум дня сравнивался с закрытием того же дня, которое наступило ПОЗЖЕ минимума → просадка завышалась.
  pk=b0;ddc=0;ddw=0
  for d in days:
    ddc=max(ddc,1-eqc[d]/pk);ddw=max(ddw,1-eqw[d]/pk);pk=max(pk,eqc[d])
  v=[eqc[d] for d in days];yrs=len(days)/365
  s={'cagr':round((v[-1]/b0)**(1/yrs)-1,4) if yrs>=0.5 else None,'dd_day':round(ddw,4),'dd_close':round(ddc,4),
     'w30':round(min(v[i+30]/v[i]-1 for i in range(len(v)-30)),4) if len(v)>31 else None,
     'n':n,'skip':nskip,'last':days[-1],'ret':round(v[-1]/b0-1,4)}
  yrs_=sorted({d[:4] for d in days})
  if len(yrs_)>1:
    s['y']={};prev=b0
    for y in yrs_:
      last=[eqc[d] for d in days if d[:4]==y][-1];s['y'][y]=round(last/prev-1,4);prev=last
  return s
