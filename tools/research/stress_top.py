exec(open('stress_short2.py').read().split("A=('2016")[0])
Sx=S  # медленная стресса
hi20=[max(H_[max(0,i-20):i]) if i>=20 else None for i in range(n)]
def simX(a0,a1,longexit,reent,shortout=False,trail=None):
  bal=1000.;pk=1000;mdd=0;state=1;until=-1;entry=None;out=False;lp=None;st0=None;e0=None
  def mv(state,i,bal):return bal*(1+state*(c[i+1]/c[i]-1))
  # моделируем статические отрезки: считаем по дням, но шорт/лонг без перебалансировки -> через цену входа
  pos=None;seg_e=None;segbal=bal
  eq=[];ns=0
  for i in range(n-1):
    if d[i]<a0 or d[i]>a1:continue
    if seg_e is None:seg_e=c[i];segbal=bal;lp=c[i]
    li=i
    if i in bears:until=i+120
    if i<until:
      want=state if state==-1 else 0
      if state!=-1 and sma50[i] is not None and c[i]<sma50[i]:want=-1
      if state==-1:
        if c[i]>=entry*1.15:want=0
        elif hi20[i] and c[i]>hi20[i]:want=0
    else:
      # вне окна стресса: лонг, но с выходом по тренду
      if state==1:
        lp=max(lp or c[i],c[i])
        ex=False
        if longexit=='200д' and sma[i] and c[i]<sma[i]:ex=True
        if longexit=='трейл' and c[i]<lp*(1-trail):ex=True
        if longexit=='пробой' and lo20[i] and c[i]<lo20[i] and m[i]<0:ex=True
        if longexit=='50<200' and sma50[i] and sma[i] and sma50[i]<sma[i]:ex=True
        want=0 if ex else 1
        if want==0 and shortout and Sx[i] is not None and Sx[i]>=0:want=-1
      else:
        ok=(reent=='нет')
        if reent=='200д':ok=sma[i] and c[i]>sma[i]
        if reent=='50д+MACD':ok=sma50[i] and c[i]>sma50[i] and m[i]>0
        if reent=='пробой':ok=hi20[i] and c[i]>hi20[i] and m[i]>0
        if reent=='50>200':ok=sma50[i] and sma[i] and sma50[i]>sma[i]
        want=1 if ok else (0 if state==-1 else state)
        if want==1:lp=c[i]
    if want!=state:
      # закрыть отрезок
      if state!=0:bal=segbal*(1+state*(c[i]/seg_e-1))*(1-0.001)
      state=want;seg_e=c[i];segbal=bal
      if want==-1:entry=c[i];ns+=1
    cur=segbal*(1+state*(c[i+1]/seg_e-1)) if state!=0 else bal
    pk=max(pk,cur);mdd=max(mdd,1-cur/pk)
  final=segbal*(1+state*(c[li+1]/seg_e-1)) if state!=0 else bal
  return round(final),round(100*mdd)
P3=(('2016-06-01','2018-12-31'),('2019-01-01','2022-12-31'),('2023-01-01','2026-12-31'))
P2=(('2016-06-01','2019-12-31'),('2020-01-01','2026-12-31'),('2016-06-01','2026-12-31'))
cur=lambda a,b:simX(a,b,'нет','нет')
print('Текущий S:',[cur(a,b) for a,b in P2],' трети',[cur(a,b) for a,b in P3])
res=[]
for le,re_ in (('200д','200д'),('пробой','пробой'),('пробой','50д+MACD'),('50<200','50>200'),('трейл','50д+MACD'),('трейл','200д')):
  for tr in ((0.2,0.25,0.3,0.35) if le=='трейл' else (None,)):
    for so in (False,True):
      h=[simX(a,b,le,re_,so,tr) for a,b in P2];t=[simX(a,b,le,re_,so,tr) for a,b in P3]
      base=[cur(a,b) for a,b in P3];wins=sum(t[k][0]>base[k][0] for k in range(3))
      print(f'  выход {le}{"" if tr is None else " "+str(int(tr*100))+"%"} / вход {re_} / шорт вне окна при стрессе≥0: {"да" if so else "нет"} →',h,'трети',t,f'лучше в {wins}/3')
