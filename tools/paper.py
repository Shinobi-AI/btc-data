# Бумажный счёт Kairos (с 01.12.2026, по просьбе Shinobi_Di): торгуем ТОЛЬКО сигналами карты, механически, без своего мнения.
# Правила: старт $1000; риск 1,5% депозита на стоп (с 13.12; до этого маржа 30%×5 = 7,5%); плечо x5; стоп 5% по цене; выход через 14 дней по закрытию; комиссия 0,11% от номинала;
# одна позиция за раз; вход по закрытию дня сигнала. LONG = пересечение ETF 5/20 вверх; SHORT = «покупатели выдохлись» (фильтр 0,5σ).
# Счёт B — как A + повторный вход; счёт C (03.12.2026) — как A, но сглаживание ETF 10/30 вместо 5/20;
# счёт D (04.12.2026) — LONG по 5/20 только при 10/30 выше (разрешение глобального намерения);
# счёт E (04.12.2026) — только LONG на любом пересечении 10/20 в зоне капитуляции ETF, если MACD 1Д ниже нуля и растёт.
# Запускать при каждом «обнови» ПОСЛЕ обновления data.json (дни + ETF), затем updater.py inject.
import json,statistics as st
D=json.load(open('data.json'))
P=D.get('paper') or {'start':'2026-12-01','bal0':1000,'rules':{'lev':5,'margin':0.3,'stop':0.05,'hold':14,'fee':0.0011}}
R=P['rules']
# РИСК НА СДЕЛКУ (13.12.2026, аудит GPT, решение Shinobi_Di «на твоё усмотрение»): размер позиции считается от риска,
# а не от маржи. Номинал = баланс × 1,5% ÷ расстояние до стопа → один стоп стоит 1,5% депозита (правило 1–2%).
# Раньше: маржа 30% × плечо 5 = номинал 1,5 баланса → стоп 5% стоил 7,5% депозита (в 5 раз больше правила).
# Плечо теперь влияет только на маржу (номинал ÷ плечо) и на ликвидацию, но не на размер риска.
RISK=0.015
for _a in ('paper','paper_b','paper_c','paper_d','paper_e','paper_k','paper_t2','paper_t3'):
  if isinstance(D.get(_a),dict) and isinstance(D[_a].get('rules'),dict):D[_a]['rules']['risk']=RISK
R['risk']=RISK
rows=[(r[0],r[1],r[2],r[3]) for r in D.get('dayx',[])]+[(r[0],r[1],r[2],r[3]) for r in D['day']]
dd=[r[0] for r in rows];H=[r[1] for r in rows];L=[r[2] for r in rows];c=[r[3] for r in rows];n=len(c)
def ema(a,k):
  q=2/(k+1);o=[];e=None
  for v in a:e=v if e is None else v*q+e*(1-q);o.append(e)
  return o
m=[a-b for a,b in zip(ema(c,12),ema(c,26))]
# ЛАГ ETF (05.12.2026, найдено Kairos): поток за день d публикуется ПОСЛЕ закрытия дневной свечи d (00:00 UTC),
# значит торговать по нему можно только на закрытии d+1. Раньше счета входили в тот же день — заглядывание вперёд,
# результаты были завышены (Совет $10 729 → честно $5 791; A $5 978 → $1 818).
import datetime as _dt
etf={(_dt.date.fromisoformat(a)+_dt.timedelta(days=1)).isoformat():b for a,b in D['etf']};E=sorted(etf);idx={d:i for i,d in enumerate(dd)}
# SHORT «видих» — общий для всех счетов
sh=[];k=3;Hp=[]
for i in range(40,n):
  p=i-k
  if p-k<35:continue
  sd=st.pstdev(m[max(0,p-100):p+1]) or 1
  if c[p]==max(c[p-k:p+k+1]):
    if Hp and 5<=p-Hp[-1]<=60 and c[p]>c[Hp[-1]] and m[p]<m[Hp[-1]] and m[p]>0 and abs(m[p])>=0.5*sd:sh.append((i,-1,'выдох'))
    Hp.append(p)
def setup(FK,SK,gate=False):
  # LONG по пересечению ETF FK/SK вверх + режим ETF по дням (для повторного входа счёта B)
  global sig,reg
  f=ema([etf[d] for d in E],FK);s=ema([etf[d] for d in E],SK);sig=[]
  g10=ema([etf[d] for d in E],10);g30=ema([etf[d] for d in E],30)
  for j in range(SK+1,len(E)):
    if f[j-1]-s[j-1]<=0<f[j]-s[j] and E[j] in idx and (not gate or (j>=30 and g10[j]-g30[j]>0)):sig.append((idx[E[j]],1,'ETF↑'))
  sig=sig+sh;reg={}
  for jj in range(SK+1,len(E)):
    if E[jj] in idx:reg[idx[E[jj]]]=(f[jj]-s[jj]>0, etf[E[jj]])
def setup_cap(FK=10,SK=20,lo=0.2,minh=60):
  # Счёт E (04.12.2026, гипотеза Shinobi_Di о зонах): LONG на ЛЮБОМ пересечении ETF FK/SK (вверх или вниз),
  # если медленная линия ниже нуля и в нижних 20% своей прошлой истории — «капитуляция фондов». Только LONG.
  global sig,reg
  vv=[etf[d] for d in E];f=ema(vv,FK);s=ema(vv,SK);sig=[];reg={}
  for j in range(max(SK+1,minh),len(E)):
    if E[j] not in idx:continue
    if (f[j-1]-s[j-1])*(f[j]-s[j])<=0 and f[j]!=s[j]:
      h=sorted(s[SK:j])
      i=idx[E[j]]
      # фильтр 04.12.2026: капитуляция должна быть и в цене — MACD 1Д ниже нуля и растёт (за 3 дня)
      if s[j]<0 and s[j]<=h[int(len(h)*lo)] and m[i]<0 and m[i]-m[i-3]>0:sig.append((i,1,'капитуляция ETF'))
def setup_capS(SK=20,lo=0.1,minh=60,cool=20):
  # Счёт E v2 (06.12.2026, идея Shinobi_Di «капитуляция работает в обе стороны»): SHORT, когда медленная линия ETF (EMA20 дневных
  # потоков, с лагом публикации 1 день) ВХОДИТ в зону капитуляции — ниже нуля и в нижних 10% своей прошлой истории
  # (та же зона, что на панели ETF по умолчанию). Фонды не на дне, а в начале слива — цена падает ещё ~2 недели.
  # Повторный вход в зону раньше чем через 20 дн. после прошлого — не сигнал. Проверка 2024–26 (вход назавтра, стоп 5%, 14 дн., ×5,
  # маржа 30%): 8/11, $1000 → $2 698; половины 3/5 и 5/6; со стопом 8–10% то же. LONG на выходе из зоны — слабо (5/8), не берём.
  # Перебрано ~40 вариантов; вывод держится на всех EMA20, на EMA30 слабее — кандидат, в главный счёт только после живых сделок.
  global sig,reg
  vv=[etf[d] for d in E];s=ema(vv,SK);sig=[];reg={};inz=False;last=-99
  for j in range(minh,len(E)):
    h=sorted(s[SK:j]);z=s[j]<0 and s[j]<=h[int(len(h)*lo)]
    if z and not inz and j-last>cool and E[j] in idx:sig.append((idx[E[j]],-1,'капитуляция ETF↓'));last=j
    inz=z
  # ЛОНГ-СТОРОНА (06.12.2026, «капитулируют и продавцы»): средний фандинг за 7 дней ушёл ниже нуля — толпа на фьючерсах сдалась
  # и ушла в шорты → LONG (вынос шортов). Фандинг дня d известен на закрытии d → вход на закрытии d+1. Повтор не раньше 20 дн.
  # Проверка 2020–26 (Binance): 24 случая, плюс в обеих половинах и во всех 9 вариантах стопа 5–10% / 7–21 дн. ($1 000 → $1 231–2 998);
  # шорт по тому же событию теряет 60%. Побед ~половина — прибыль даёт размер выигрышей (сквиз).
  F=D.get('funding') or [];fd=[x[0] for x in F];fv=[x[1] for x in F];prev=None;lastf=-99
  for k in range(6,len(F)):
    v=sum(fv[k-6:k+1])/7
    if prev is not None and prev>=0>v and fd[k] in idx and idx[fd[k]]-lastf>20:sig.append((idx[fd[k]],1,'фандинг < 0: шорты сдались'));lastf=idx[fd[k]]
    prev=v
  sig.sort()
def setup_oi(PT=0.05,OT=0.05,cool=7):
  # Счёт O — «рост на плечах» → SHORT (11.12.2026, исследование Kairos, Shinobi_Di: «добавляй, хочу на истории посмотреть»).
  # Цена за 7 дн. выросла >5% И открытый интерес Binance (в BTC) за те же 7 дн. вырос >5% — рост толкают новые лонги с плечом.
  # Проверка 2022–26 (вход назавтра, 7 дн.): 41 событие, верно 70.7%, половины 64%/74%; тот же рост БЕЗ условия ОИ — 50%.
  # НАБЛЮДЕНИЕ: в торговые правила — только после 10–15 живых случаев.
  global sig,reg
  import csv,os
  sig=[];reg={};oi={}
  p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data','binance_metrics_daily.csv')
  try:
    for r in csv.DictReader(open(p)):
      try:oi[r['date']]=float(r['oi_btc'])
      except Exception:pass
  except Exception as e:print('ОИ:',e);return
  last=-99
  for i in range(7,n):
    a,b=oi.get(dd[i-7]),oi.get(dd[i])
    if not a or not b:continue
    rp=c[i]/c[i-7]-1;ro=b/a-1
    if rp>PT and ro>OT and i-last>cool:sig.append((i,-1,f'рост на плечах: цена +{rp*100:.0f}%, ОИ +{ro*100:.0f}% за 7 дн.'));last=i
# Правила с 04.12.2026 (утверждено Shinobi_Di после разбора убытков; проверено по каждому счёту отдельно):
#  A, B, D — «без ножа»: не входить в LONG, если цена ниже максимума 30 дн. больше чем на 10% и MACD 1Д падает (за 3 дня);
#  C — стоп = max(5%, 2×ATR14 в %), объём уменьшается, чтобы риск в $ остался как при стопе 5%.
#  (ATR на A/B вредил: быстрые сигналы шумят сами по себе, а меньший объём срезал прибыльные тренды.)
#  Сделки до 04.12 считаются по старым правилам.
RULES2='2026-12-04'
def atrp(i):return sum(H[k]-L[k] for k in range(i-13,i+1))/14/c[i]
# НОЖ v2 (05.12.2026, разбор LONG 02.12 перед обвалом): было «MACD падает 3 дня» — в боковике после падения MACD
# подрастает к нулю, и нож пропускал лонг (02.12: цена −27% от максимума, MACD −3 701 «растёт»). Стало «MACD ниже нуля».
# Проверка 2024–26: A $1 818 → $2 614, B $1 220 → $2 058, D $2 002 → $2 168, Совет K $2 182 → $2 443; просадки ниже или те же.
# Оговорка: в бычьем 2024 Совет с новым ножом слабее ($1 963 → $1 684) — нож режет покупки откатов в росте.
def knife(i):return c[i]/max(H[max(0,i-30):i+1])-1<-0.10 and m[i]<0
# ПЕРЕГРЕВ (06.12.2026, разбор лонга ETF D 04.09.2026 на вершине → стоп): LONG по ETF не берём, если цена выше 50-дн. средней
# больше чем на 8% — фонды покупают уже после роста (догоняют). Проверка всех сигналов D 2024–26 (вход назавтра, стоп 5%, 14 дн.):
# было 18/29 в плюсе, 9 стопов, сумма +83% → стало 15/19, 3 стопа, +86%; держится в обеих половинах (2024–25 и 2025.07–26)
# и на порогах 5/8/10%. Цена: пропущен лучший лонг 08.11.2024 (+27%). Мало сделок (один цикл) — правило под наблюдением.
# Только для счёта D (комбинированный ETF, по умолчанию на графике): D $2 125 → $2 427, стопов 6 → 3, просадка 14% → 10%.
# На A, B, F, K вредит (A $2 061 → $1 969, F $2 978 → $2 309, K $2 037 → $1 574) — там НЕ включаем. При пороге 10% D хуже ($1 835).
RULES3='2026-12-06';HOTX=0.08
def hot(i):return i>=49 and c[i]/(sum(c[i-49:i+1])/50)-1>HOTX
# 06.12.2026 ПРОВЕРКА НА ЗАГЛЯДЫВАНИЕ: сигнал известен только на ЗАКРЫТИИ дня i — входим по закрытию следующего дня (i+1).
DELAY=1
# ETF: поток за день D уже сдвинут на D+1 (строка lag выше), а DELAY даёт ещё день → вход ETF-сигналов на закрытии D+2.
# Это на день осторожнее, чем нужно (поток D публикуют до закрытия D+1). Проверено 14.12 (аудит GPT): вход на D+1 —
# C $1301 (вместо $1287), E $1321 (вместо $1359), фаворит $2272 (вместо $2315) — лучше не становится; оставляем D+2.
# ПРАВИЛО СОБЫТИЙ (11.12.2026, Shinobi_Di: «чтобы ребят не путало»): накануне и в день ФРС/CPI/NFP новых входов нет —
# бумажные счета соблюдают то же правило, что и люди. Даты — из календаря D['cal'] (важность 3); в истории до ноября 2026
# календаря нет, поэтому бэктесты прошлых лет это правило не затрагивает.
import datetime as _dt
EVD=set()
for _e in D.get('cal',[]):
  if (_e.get('imp') or 0)>=3:
    _d=_dt.date.fromisoformat(_e['d']);EVD|={_d.isoformat(),(_d-_dt.timedelta(days=1)).isoformat()}
# ФАНДИНГ (11.12.2026, Shinobi_Di: «правила, фандинг и комиссии — как на бирже»): каждый день удержания позиции
# платим/получаем сумму 3 выплат за день (D['funding']: архив Binance BTCUSDT, после его конца — OKX; у Bybit ставки почти те же). LONG платит при плюсе, SHORT получает.
FD={k:v for k,v in D.get('funding',[])}
def fsum(a,b):return sum(FD.get(dd[t],0.0) for t in range(a+1,b+1))   # дни строго после входа и до дня выхода включительно
def _next(dstr):return (_dt.date.fromisoformat(dstr)+_dt.timedelta(days=DELAY)).isoformat()
def simulate(P,reentry=False,noknife=False,atr=False,hs=None,hotf=False):
  R=P['rules'];S=sorted(x for x in sig if dd[x[0]]>=P['start'] and x[0]<n)   # 10.12: сигнал последнего закрытого дня тоже виден — как «вход на следующем закрытии»
  bal=P['bal0'];trades=[];free=0;openp=None;re_left=0;stopped=False;sset={x[0]:x for x in S}
  i=0
  while i<n:
    if dd[i]<P['start'] or i<free:i+=1;continue
    x=sset.get(i);rr=reg.get(i)
    if x is None and reentry and stopped and re_left>0 and rr and rr[0] and rr[1]>=0:x=(i,1,'ETF↑ повтор');re_left-=1
    if x is None:
      if rr and not rr[0]:re_left=0
      i+=1;continue
    _,d,why=x
    if why=='ETF↑':re_left=1
    new=dd[i]>=RULES2
    if new and noknife and d>0 and knife(i):i+=1;continue
    if hotf and dd[i]>=RULES3 and d>0 and hot(i):i+=1;continue
    st=max(R['stop'],2*atrp(i)) if (new and atr) else R['stop']
    k=i+DELAY
    if (dd[k] if k<n else _next(dd[i])) in EVD:i+=1;continue   # вход выпал на день события или канун — пропуск
    if k>=n:openp={'d':dd[i],'sd':dd[i],'dir':d,'why':why+' (вход на следующем закрытии)','e':None,'stop':None,'exit_by':'—','mg':round(bal*R.get('risk',RISK)/R['stop']/R['lev'],2),'pnl_now':0};break
    e=c[k];nom=bal*R.get('risk',RISK)/st;mg=nom/R['lev'];stp=e*(1-d*st);ex=None   # 13.12: от риска
    HD=hs if (hs and d<0 and new) else R['hold']
    si=i;i=k   # 16.12: si — день сигнала (свеча закрыта), i — день входа (закрытие следующей свечи)
    for j in range(i+1,min(n,i+HD+1)):
      if (d>0 and L[j]<=stp) or (d<0 and H[j]>=stp):ex=(j,stp,'стоп');break
    if ex is None and i+HD<n:j=i+HD;ex=(j,c[j],f'{HD} дн.')
    if ex is None:openp={'d':dd[i],'sd':dd[si],'dir':d,'why':why,'e':round(e),'stop':round(stp),'exit_by':'+14 дн.','mg':round(mg,2),'fund':round(-nom*d*fsum(i,n-1),2),'pnl_now':round(nom*d*(c[-1]/e-1)-nom*d*fsum(i,n-1),2)};break
    j,px,how=ex;fu=-nom*d*fsum(i,j);pnl=nom*d*(px/e-1)-nom*R['fee']+fu;bal+=pnl
    trades.append({'d':dd[i],'sd':dd[si],'dir':d,'why':why,'e':round(e),'x':round(px),'xd':dd[j],'how':how,'pnl':round(pnl,2),'fund':round(fu,2),'bal':round(bal,2),'stp':round(stp)});free=j+1
    stopped=(how=='стоп' and d>0);i=j+1
  return bal,trades,openp
setup(5,20)
bal,trades,openp=simulate(P,noknife=True)
PB=D.get('paper_b') or {'start':P['start'],'bal0':P['bal0'],'rules':P['rules'],'note':'как A + 1 повторный LONG после стопа в день притока ETF ≥0, пока быстрая ETF выше медленной (гипотеза Shinobi_Di 03.12.2026; бэктест LONG-only 2024–26: $3 138 → $4 113, но всего 3 повторных входа)'}
bb,tb,ob=simulate(PB,True,noknife=True)
PB.update({'bal':round(bb,2),'open':ob,'trades':tb,'checked':dd[-1]});D['paper_b']=PB
P.update({'bal':round(bal,2),'open':openp,'trades':trades,'checked':dd[-1]});D['paper']=P
setup(10,30)
PC=D.get('paper_c') or {'start':P['start'],'bal0':P['bal0'],'rules':P['rules'],'note':'как A, но сглаживание ETF 10/30 вместо 5/20 (перебор 03.12.2026)'}
bc,tc,oc=simulate(PC,atr=True,hs=10)
PC.update({'bal':round(bc,2),'open':oc,'trades':tc,'checked':dd[-1]});D['paper_c']=PC
setup(5,20,gate=True)
PD=D.get('paper_d') or {'start':P['start'],'bal0':P['bal0'],'rules':P['rules'],'note':'LONG по пересечению ETF 5/20 вверх, только если 10/30 уже выше (глобальное намерение разрешает быструю реакцию; идея Shinobi_Di 04.12.2026; бэктест 2025–26: +0.42R на сделку, просадка 15% — лучшая из вариантов)'}
bd,td,od=simulate(PD,noknife=True,hs=10,hotf=True)
PD.update({'bal':round(bd,2),'open':od,'trades':td,'checked':dd[-1]});D['paper_d']=PD
setup_capS()
PE=D.get('paper_e') or {'start':P['start'],'bal0':P['bal0'],'rules':P['rules'],'note':'только LONG: любое пересечение ETF 10/20 в зоне капитуляции (медленная ниже нуля и в нижних 20% своей истории); гипотеза Shinobi_Di о зонах 04.12.2026; бэктест 2024–26: 10 сделок, 60% побед, $1000 → $1439, просадка 21%; на 7/30 с тем же стопом 5% — убыток (паника выбивает узкий стоп)'}
be,te,oe=simulate(PE)
PE['note']='Капитуляция в обе стороны (идея Shinobi_Di 06.12.2026): сдались ПОКУПАТЕЛИ — медленная линия ETF (EMA20) входит в нижние 10% истории (фонды сливают) → SHORT; сдались ПРОДАВЦЫ — средний фандинг за 7 дн. уходит ниже нуля (толпа ушла в шорты) → LONG. Стоп 5%, 14 дн., вход на следующем закрытии. До 06.12 счёт покупал капитуляцию ETF — это не работало'
PE.update({'bal':round(be,2),'open':oe,'trades':te,'checked':dd[-1]});D['paper_e']=PE
# Счёт F (04.12.2026, идея Kairos «голосование»): LONG, только если ≥2 систем из A/C/D/E дали LONG за последние 3 дня;
# SHORT — дивергенция; правила A (без ножа). Бэктест 2025–26: $1970, просадка 15% (A: $1654, 18%).
def _sd(fn):fn();return {x[0]:x for x in sig}
SA=_sd(lambda:setup(5,20));SC=_sd(lambda:setup(10,30));SDd=_sd(lambda:setup(5,20,gate=True));SE=_sd(lambda:setup_cap(10,20))
def votes(i):return sum(any((i-k) in Sx and Sx[i-k][1]>0 for k in range(3)) for Sx in (SA,SC,SDd,SE))
setup(5,20);_short=[x for x in sig if x[1]<0];sig=[]
for i in range(n):
  x=SA.get(i) or SC.get(i) or SDd.get(i) or SE.get(i)
  if x and x[1]>0 and votes(i)>=2:sig.append((i,1,f'голоса {votes(i)}/4'))
sig+=_short
PF=D.get('paper_f') or {'start':P['start'],'bal0':P['bal0'],'rules':P['rules'],'note':'LONG, только если ≥2 систем из A/C/D/E дали LONG за 3 дня (согласие быстрой и медленной реакции); SHORT — дивергенция; без ножа. Бэктест 2025–26: $1000 → $1970, просадка 15% (лучший из вариантов); 2024–26: $5437'}
bf,tf,of=simulate(PF,noknife=True)
PF.update({'bal':round(bf,2),'open':of,'trades':tf,'checked':dd[-1]});D['paper_f']=PF
print('F: баланс',PF['bal'],'| сделок',len(tf),'| открыта',of)

# ===== СОВЕТ СИСТЕМ (05.12.2026, Shinobi_Di: «нам 6 счетов не надо — нужна одна система, которая понимает, куда и почему уходят деньги») =====
# Главный счёт K. Каждый день голосуют слои:
#  ЦЕНА+ДЕНЬГИ (избиратели, окно 3 дня): A (ETF 5/20), C (ETF 10/30), D (5/20 при 10/30 выше), E (капитуляция) — за LONG;
#     «покупатели выдохлись» — за SHORT; тренд (пробой 20-дн. экстремума + MACD + ETF 10/30 в ту же сторону) — за LONG или SHORT.
#  Решение: перевес ≥1 голоса; LONG не берём «в нож».
#  МАКРО-ФИЛЬТР (сумма трёх голосов): доходность 10-летних за 2 мес. (рост >0,15 п.п. = −1, падение = +1),
#     широкий индекс доллара за 2 мес. (рост >1% = −1, падение = +1), последнее решение ФРС за 9 мес. (снижение = +1, повышение = −1).
#     Сумма ≤ −1 → LONG запрещён; сумма ≥ +1 → SHORT запрещён. Берём среднее ПРОШЛОГО месяца — без заглядывания вперёд.
#  Проверка 2024–26: база $9 013 / просадка 32% → с фильтром $10 729 / 21%; 2025–26: $2 984 → $3 078.
#     Устойчивость: лучше базы в обоих периодах в 24 из 36 настроек порогов, просадка ниже в 34 из 36.
#     Оговорка: макро помесячное, независимых наблюдений мало (~35 мес.), повышение ФРС было лишь одно (09.2026).
#  Проверено и НЕ взято: правило уровней «пробой при оттоке» как голос (результат зависит от настройки — шум).
MAC=D['macro2']
# 05.12.2026, проверка вперёд: настройки подобраны на 2024, проверены на 2025–26 (система их не видела):
#  с макро-фильтром $1 772, без него $1 920 — фильтр НЕ помог. Выключен: макро-слой показываем как информацию.
#  Причина вероятна: данные помесячные и грубые. Вернуть — после дневной истории (сервер) и новой проверки вперёд.
#  Издержки (фандинг ~0,03%/день от номинала + проскальзывание 0,5% на стопах) режут результат примерно на треть.
MACRO_FILTER=False
def _pm(d,k):
  y,mo=int(d[:4]),int(d[5:7])-k
  while mo<=0:mo+=12;y-=1
  return f"{y}-{mo:02d}"
def fed_dir(d):
  ev=[x for x in MAC['fed'] if x[0]<=d]
  if len(ev)<2:return 0
  x,r=ev[-1];age=(int(d[:4])*12+int(d[5:7]))-(int(x[:4])*12+int(x[5:7]))
  return 0 if age>9 else (1 if r<ev[-2][1] else -1)
def macro(i,K=2):
  d=dd[i];a,b=_pm(d,1),_pm(d,1+K)
  if a not in MAC['y10'] or b not in MAC['y10']:return None
  y=MAC['y10'][a]-MAC['y10'][b];u=MAC['usd'][a]/MAC['usd'][b]-1
  return {'y':(-1 if y>0.15 else 1 if y<-0.15 else 0),'u':(-1 if u>0.01 else 1 if u<-0.01 else 0),'f':fed_dir(d),
          'yv':round(y,2),'uv':round(u*100,1),'ya':MAC['y10'][a],'ma':a,'mb':b}
_vv=[etf[d] for d in E];_g10=ema(_vv,10);_g30=ema(_vv,30);_eix={E[j]:j for j in range(len(E))}
def etf_dir(i):
  js=[_eix[x] for x in E if x<=dd[i]]
  if not js:return 0
  return 1 if _g10[js[-1]]>_g30[js[-1]] else -1
def trend(i):
  if i<40:return 0
  if c[i]>max(H[i-20:i]) and m[i]>0 and m[i]>m[i-3] and etf_dir(i)>0:return 1
  if c[i]<min(L[i-20:i]) and m[i]<0 and m[i]<m[i-3] and etf_dir(i)<0:return -1
  return 0
_SH={x[0] for x in sh}
def council(i,w=3):
  vl={k:any(S.get(i-q) and S[i-q][1]>0 for q in range(w)) for k,S in (('A',SA),('C',SC),('D',SDd),('E',SE))}
  t=[trend(i-q) for q in range(w)]
  vl['T']=any(x>0 for x in t)
  vs={'Выдох':any((i-q) in _SH for q in range(w)),'T':any(x<0 for x in t)}
  lv=sum(vl.values());sv=sum(vs.values());mc=macro(i);ms=(mc['y']+mc['u']+mc['f']) if mc else 0
  d=1 if lv-sv>=1 else -1 if sv-lv>=1 else 0;why=''
  if not MACRO_FILTER:dd_=d
  elif d>0 and ms<=-1:why='макро против LONG';dd_=0
  elif d<0 and ms>=1:why='макро против SHORT';dd_=0
  else:dd_=d
  return dd_,{'long':[k for k,v in vl.items() if v],'short':[k for k,v in vs.items() if v],'lv':lv,'sv':sv,'macro':mc,'ms':ms,'raw':d,'block':why}
def _setK():
  global sig,reg
  sig=[];reg={}
  for i in range(5,n):
    d,_=council(i)
    if d:sig.append((i,d,'Совет '+('LONG' if d>0 else 'SHORT')))
_setK()
# 05.12.2026: просадку определяет размер позиции, а не набор избирателей (32 варианта проверены вперёд — лучше текущего нет).
#  Маржа 30%: просадка 33–34%; 20%: 23–24%; 15%: 17–18%. Цель Shinobi_Di — просадка ≤20% → у Совета маржа 15%.
KR=dict(P['rules'],margin=0.15)
PK=D.get('paper_k') or {'start':P['start'],'bal0':P['bal0'],'rules':KR,'note':'главный счёт: решение Совета систем (перевес ≥1 голоса) + макро-фильтр; бэктест 2024–26: $1000 → $10 729, просадка 21%'}
PK['rules']=KR
bk,tk,ok_=simulate(PK,noknife=True)
PK.update({'bal':round(bk,2),'open':ok_,'trades':tk,'checked':dd[-1]});D['paper_k']=PK
_d,_s=council(n-1);_s['dec']=_d;_s['d']=dd[-1];D['council']=_s
print('K (Совет): баланс',PK['bal'],'| сделок',len(tk),'| открыта',ok_,'| сейчас',_s)
# Реплей (04.12.2026, просьба Shinobi_Di «видеть, как алгоритм торгует»): все счета по ТЕКУЩИМ правилам на всей истории с 11.01.2024.
# Это бэктест (правила подобраны на этой же истории), а не живые сделки — живые в paper*.
_R2=RULES2;RULES2='2024-01-01';_R3=RULES3;RULES3='2024-01-01';RP={'from':'2024-01-11','built':dd[-1]}
def _rp(fn,**kw):
  fn();P0={'start':'2024-01-11','bal0':1000,'rules':P['rules']};b,t,o=simulate(P0,**kw);return {'trades':t,'open':o,'bal':round(b,2)}
RP['A']=_rp(lambda:setup(5,20),noknife=True)
RP['B']=_rp(lambda:setup(5,20),reentry=True,noknife=True)
RP['C']=_rp(lambda:setup(10,30),atr=True,hs=10)
RP['D']=_rp(lambda:setup(5,20,gate=True),noknife=True,hs=10,hotf=True)
RP['E']=_rp(lambda:setup_capS())
RP['O']=_rp(lambda:setup_oi(),atr=True,hs=7);RP['O']['note']='наблюдение: рост на плечах → SHORT'
def _setF():
  global sig
  setup(5,20);sh=[x for x in sig if x[1]<0];sig=[]
  for i in range(n):
    x=SA.get(i) or SC.get(i) or SDd.get(i) or SE.get(i)
    if x and x[1]>0 and votes(i)>=2:sig.append((i,1,f'голоса {votes(i)}/4'))
  sig+=sh
RP['F']=_rp(_setF,noknife=True)
_PR=P['rules'];P['rules']=KR;RP['K']=_rp(_setK,noknife=True);P['rules']=_PR
# ФАВОРИТ C+E НА ВЕСЬ ДЕПОЗИТ (13.12.2026, решение Shinobi_Di «использовать весь депозит, риск не трогать»):
# один общий счёт, обе системы торгуют от ВСЕГО баланса, каждая сделка — 1,5% депозита на стоп (в момент входа).
# Раньше реплей делил деньги пополам ($500 + $500) → фактически 0,75% всего депозита на сделку.
# Одновременно открыто не больше 2 сделок (C и E) → общий риск ≤ 3% (лимит закона — 4,5%).
def merge_ce(TC,TE,b0=1000,openC=None,openE=None,bC=1000,bE=1000):
  def fr(T,b):
    out=[];bb=b
    for t in T:out.append(dict(t,f=t['pnl']/bb));bb=t['bal']
    return out
  ev=[dict(t,src='C') for t in fr(TC,bC)]+[dict(t,src='E') for t in fr(TE,bE)]
  ev.sort(key=lambda t:(t['d'],t['src']))
  B=b0;opn=[];out=[]
  def close_until(day,strict):
    nonlocal B,opn
    opn.sort(key=lambda t:t['xd'])
    while opn and (opn[0]['xd']<day if strict else opn[0]['xd']<=day):
      t=opn.pop(0);pnl=round(t['f']*t['be'],2);B+=pnl;t['pnl']=pnl;t['bal']=round(B,2);out.append(t)
  for t in ev:
    close_until(t['d'],False)   # выходы на закрытии того же дня — раньше входа
    t=dict(t);t['be']=round(B,2);opn.append(t)
  close_until('9999',False)
  out.sort(key=lambda t:(t['d'],t['src']))
  res={'trades':out,'bal':round(B,2)}
  op=[]
  for nm,o,bb in (('C',openC,bC),('E',openE,bE)):
    if o and o.get('e'):op.append(dict(o,src=nm,f_now=(o.get('pnl_now') or 0)/bb,pnl_now=round((o.get('pnl_now') or 0)/bb*B,2)))
  res['open_all']=op;res['open']=op[0] if op else None
  return res
RP['CE']=dict(merge_ce(RP['C']['trades'],RP['E']['trades'],openC=RP['C'].get('open'),openE=RP['E'].get('open')),from_='2024-01-11',note='C+E на весь депозит: каждая сделка 1,5% на стоп от общего баланса')
RP['CE']['from']='2024-01-11'
_ce=merge_ce(PC['trades'],PE['trades'],openC=PC.get('open'),openE=PE.get('open'))
D['paper_ce']={'start':P['start'],'bal0':1000,'rules':dict(P['rules']),'note':'живой фаворит C+E на весь депозит: каждая сделка 1,5% от общего баланса',**_ce,'checked':dd[-1]}
print('C+E весь депозит: реплей',RP['CE']['bal'],'сделок',len(RP['CE']['trades']),'| живой',D['paper_ce']['bal'],'открыто',len(_ce['open_all']))

# ДЛИННАЯ ИСТОРИЯ (05.12.2026, просьба Shinobi_Di «реплей работает с ограниченной историей»): дневные свечи Bitstamp 2014–2023
# (файл btc_bitstamp_daily_2014_2026.csv, прислал Shinobi_Di; сверка с нашими 2024–26: медиана расхождения 0,02%) + наши 2024–26.
# На всей истории можно честно гонять только ЦЕНОВЫЕ системы — потоков ETF до 2024 не было.
# Счёт T «Тренд 12 лет»: пробой 20-дн. максимума/минимума + MACD в ту же сторону и растёт/падает 3 дня; нож v2 для LONG;
# те же правила (x5, маржа 30%, стоп 5%, 14 дн., комиссия 0,11%). Старт 01.01.2015.
import csv as _csv,os as _os
_HF='btc_bitstamp_daily_2014_2026.csv'
if _os.path.exists(_HF):
  _hr=sorted((r[1][:10],round(float(r[4])),round(float(r[5])),round(float(r[6]))) for r in list(_csv.reader(open(_HF)))[2:] if r[1][:10]<dd[0])
  D['hist']=[list(x) for x in _hr]
  _rows=_hr+[(dd[i],H[i],L[i],c[i]) for i in range(n)]
  _d=[r[0] for r in _rows];_H=[r[1] for r in _rows];_L=[r[2] for r in _rows];_c=[r[3] for r in _rows];_n=len(_c)
  _m=[a-b for a,b in zip(ema(_c,12),ema(_c,26))]
  def _tr(i):
    if i<40:return 0
    if _c[i]>max(_H[i-20:i]) and _m[i]>0 and _m[i]>_m[i-3]:return 1
    if _c[i]<min(_L[i-20:i]) and _m[i]<0 and _m[i]<_m[i-3]:return -1
    return 0
  def _kn(i):return _c[i]/max(_H[max(0,i-30):i+1])-1<-0.10 and _m[i]<0
  _R=P['rules'];bal=1000.;tr=[];i=0;op=None
  while i<_n-1:
    if _d[i]<'2015-01-01':i+=1;continue
    dr=_tr(i)
    if dr==0 or (dr>0 and _kn(i)):i+=1;continue
    if i+DELAY>=_n:op={'d':_d[i],'dir':dr,'e':None,'stop':None};break
    si=i;i+=DELAY   # вход на следующем закрытии
    e=_c[i];nom=bal*RISK/_R['stop'];stp=e*(1-dr*_R['stop']);ex=None   # 13.12: от риска
    for j in range(i+1,min(_n,i+_R['hold']+1)):
      if (dr>0 and _L[j]<=stp) or (dr<0 and _H[j]>=stp):ex=(j,stp,'стоп');break
    if ex is None and i+_R['hold']<_n:j=i+_R['hold'];ex=(j,_c[j],f"{_R['hold']} дн.")
    if ex is None:op={'d':_d[i],'dir':dr,'e':round(e),'stop':round(stp)};break
    j,px,how=ex;pnl=nom*dr*(px/e-1)-nom*_R['fee'];bal+=pnl
    tr.append({'d':_d[i],'sd':_d[si],'dir':dr,'why':'тренд '+('↑' if dr>0 else '↓'),'e':round(e),'x':round(px),'xd':_d[j],'how':how,'pnl':round(pnl,2),'bal':round(bal,2),'stp':round(stp)});i=j+1
  RP['T']={'trades':tr,'open':op,'bal':round(bal,2),'from':'2015-01-01','margin':_R['margin'],'note':'только цена, 2015–2026'}
  # T2 (05.12.2026, идея Shinobi_Di «маржа от силы сигнала», проверено): те же сигналы тренда, база маржи 12%;
  #  по большому тренду (цена с той же стороны 200-дн. средней) ×1,25, против ×0,5;
  #  «перегретый» вход (цена за 20 дн. уже ушла в сторону сделки >23,2% — верхняя треть 2015–20) ×0,6, иначе ×1,15.
  #  Перебор 576 вариантов (1Д/3Д/1Н, пробой 10–55, удержание 7–21, стоп 4–10%, средняя 100/200, маржа ровная/по силе),
  #  подбор на 2015–20, проверка на 2021–26: лучшие на подборе провалились вне его (подгонка), текущие 20/14/5%/200 — устойчивы;
  #  маржа по силе на 2021–26: $1 805 → $2 358 при той же просадке 21%. 3Д хуже, неделя — сопоставима (кандидат на потом).
  _sma=[None]*_n
  _acc=0
  for i in range(_n):
    _acc+=_c[i]
    if i>=200:_acc-=_c[i-200]
    if i>=199:_sma[i]=_acc/200
  def _w(i,dr):
    w=1.25 if (_sma[i] is not None and (_c[i]>_sma[i])==(dr>0)) else 0.5
    return w*(0.6 if dr*(_c[i]/_c[i-20]-1)*100>23.2 else 1.15)
  # 05.12.2026, мозговой штурм (проверено на 12 годах, подбор 2015–20 → проверка 2021–26):
  #  ВЗЯТО: (1) не входить накануне и в день NFP (первая пятница месяца) — правило Shinobi_Di, чуть лучше в обоих периодах;
  #  (2) добор половиной позиции при +10% в сторону сделки, стоп всей позиции — в цену первого входа:
  #      2015–20 $20 843 → $26 975 (просадка 19 → 21%), 2021–26 $2 354 → $2 962 (21 → 20%).
  #  НЕ ВЗЯТО: трейлинг 3×ATR и выход по пробою 10 дн. (не лучше), размер по волатильности (лучше только на подборе).
  #  Календарь ФРС/CPI в истории пока не учтён — нужен архив дат.
  import datetime as _dtm
  def _nfp(i):
    q=_dtm.date.fromisoformat(_d[i])
    if q.day<=7 and q.weekday()==4:return True
    q2=q+_dtm.timedelta(days=1);return q2.day<=7 and q2.weekday()==4
  # T3 «Взаимодействие» (06.12.2026): тайминг T2 + режим цены. LONG только выше 200-дн. средней, SHORT только в медвежьем тренде
  #  (цена и 50-дн. ниже 200-дн., а 200-дн. падает). Без заглядывания, вход назавтра. 2015–19 $5,4K → $6,2K, 2020–26 $5,8K → $6,6K
  #  (просадка 22% → 13%), 2015–26 $31K → $41K; лучше T2 в 2 из 3 третей. MVRV как множитель размера — хуже (не берём).
  #  ETF-счета режимом НЕ фильтруем: их сила — покупка откатов против режима (с фильтром A/C/D/F теряют 50–70%).
  _s50=[None]*_n;_a5=0
  for i in range(_n):
    _a5+=_c[i]
    if i>=50:_a5-=_c[i-50]
    if i>=49:_s50[i]=_a5/50
  def _reg(i,dr):
    if _sma[i] is None:return True
    if dr>0:return _c[i]>_sma[i]
    return _s50[i] is not None and i>=20 and _sma[i-20] is not None and _c[i]<_sma[i] and _s50[i]<_sma[i] and _sma[i]<_sma[i-20]
  def _t2(start,reg=False):
    bal=1000.;tr=[];i=0;op=None
    while i<_n-1:
      if _d[i]<start:i+=1;continue
      dr=_tr(i)
      if dr==0 or (dr>0 and _kn(i)):i+=1;continue
      if _nfp(i):i+=1;continue
      if reg and not _reg(i,dr):i+=1;continue
      w=_w(i,dr)
      if i+DELAY>=_n:op={'d':_d[i],'dir':dr,'why':'сигнал, вход на следующем закрытии','e':None,'stop':None,'exit_by':'—','mg':round(bal*RISK*w/_R['stop']/_R['lev'],2),'pnl_now':0};break
      si=i;i+=DELAY   # вход на следующем закрытии
      e=_c[i];mg=0.12*w;nom=bal*RISK*w/_R['stop'];stp=e*(1-dr*_R['stop']);ex=None;add=None   # 13.12: риск 1,5% × сила сигнала
      for j in range(i+1,min(_n,i+_R['hold']+1)):
        if (dr>0 and _L[j]<=stp) or (dr<0 and _H[j]>=stp):ex=(j,stp,'стоп' if add is None else 'стоп на цене 1-го входа');break   # 15.12 (аудит): было «безубыток», но после добора это убыток всей позиции
        if add is None and dr*(_c[j]/e-1)>0.10:add=_c[j];stp=e   # добор половиной при +10%, стоп всей позиции — в цену входа
      if ex is None and i+_R['hold']<_n:j=i+_R['hold'];ex=(j,_c[j],f"{_R['hold']} дн.")
      if ex is None:op={'d':_d[i],'sd':_d[si],'dir':dr,'why':f'тренд, риск {RISK*w/0.12*0.12*100:.1f}%'+(' + добор' if add else ''),'e':round(e),'stop':round(stp),'exit_by':'+14 дн.','mg':round(nom/_R['lev'],2),'pnl_now':round(nom*dr*(_c[-1]/e-1)+(0.5*nom*dr*(_c[-1]/add-1) if add else 0),2),'rk':RISK*w};break
      j,px,how=ex;pnl=nom*dr*(px/e-1)-nom*_R['fee']
      if add:pnl+=0.5*(nom*dr*(px/add-1)-nom*_R['fee'])
      bal+=pnl
      tr.append({'d':_d[i],'sd':_d[si],'dir':dr,'why':f"тренд {'↑' if dr>0 else '↓'} · риск {RISK*w*100:.1f}%"+(' + добор' if add else ''),'e':round(e),'x':round(px),'xd':_d[j],'how':how,'pnl':round(pnl,2),'bal':round(bal,2),'stp':round(stp),'mg':round(mg,3),'rk':RISK*w});i=j+1
    return bal,tr,op
  b2,t2,o2=_t2('2015-01-01')
  RP['T2']={'trades':t2,'open':o2,'bal':round(b2,2),'from':'2015-01-01','margin':0.12,'note':'тренд, маржа по силе (база 12%)'}
  b3,t3,o3=_t2('2015-01-01',reg=True)
  RP['T3']={'trades':t3,'open':o3,'bal':round(b3,2),'from':'2015-01-01','margin':0.12,'note':'T2 + режим цены (200/50-дн.)'}
  PT3=D.get('paper_t3') or {'start':'2026-12-07','bal0':1000,'rules':dict(P['rules'],margin=0.12),'note':'Тень «Взаимодействие»: сигналы T2, но LONG только выше 200-дн. средней, SHORT только в медвежьем тренде. Проверено на 12 годах без заглядывания.'}
  bl3,tl3,ol3=_t2(PT3['start'],reg=True);PT3.update({'bal':round(bl3,2),'open':ol3,'trades':tl3,'checked':_d[-1]});D['paper_t3']=PT3
  print('реплей T3 (взаимодействие):',round(b3),'сделок',len(t3))
  PT=D.get('paper_t2') or {'start':P['start'],'bal0':1000,'rules':dict(P['rules'],margin=0.12),'note':'Тень: тренд (пробой 20 дн. + MACD) с маржой по силе сигнала, база 12%: по большому тренду ×1,25, против ×0,5; перегретый вход ×0,6. Проверено на 12 годах Bitstamp (подбор 2015–20, проверка 2021–26).'}
  bl,tl,ol=_t2(PT['start']);PT.update({'bal':round(bl,2),'open':ol,'trades':tl,'checked':_d[-1]});D['paper_t2']=PT
  print('реплей T2 (12 лет, маржа по силе):',round(b2),'сделок',len(t2),'| живой T2:',PT['bal'],len(tl),ol)
  print('реплей T (12 лет):',round(bal),'сделок',len(tr))
# ФАВОРИТ = ПОРТФЕЛЬ C+E+T3+O (13.12.2026, решение Shinobi_Di: «10–15 сделок — это год, обновляй фаворит после успешных тестов»).
# Один счёт на весь депозит, каждая сделка 1,5% на стоп от баланса в момент входа, одновременно ≤3 сделок (общий риск ≤4,5%);
# если открыто 3 — новый сигнал пропускаем.
# 13.12 (поздний вечер, решение Kairos по поручению Shinobi_Di «решение за тобой»; аудит tools/research/pf_audit.py):
#  • в портфеле риск КАЖДОЙ сделки ≤1,5% — T3 бралась с риском до 2,2% (1,5% × сила сигнала), теперь срезается до 1,5%;
#  • стоп-кран: если счёт ниже своего пика на 11% и больше — новые сделки вполовину риска, пока пик не обновлён;
#  • расчёт — единый движок build/pf_engine.py (просадка внутри дня, комиссия, фандинг); статистика → replay.PF.stats.
PF_RISK=RISK;PF_BRAKE=0.11
# ПРОСКАЛЬЗЫВАНИЕ СТОПА (14.12, аудит GPT): было 0 — стоп исполнялся точно по цене. Теперь 0,2% от цены стопа (рыночный
# стоп BTC-perp в обычный день ~0,05–0,2%, в обвал больше). Чувствительность фаворита: 0% → $2315 (33,2%/год, просадка 6,53%);
# 0,1% → $2302; 0,2% → $2288 (32,7%, 6,57%); 0,5% → $2248 (31,9%, 6,63%) — результат устойчив.
PF_SLIP=0.002
import re
def _pf_scale(t):return min(1.0,PF_RISK/t['rk']) if t.get('rk') else 1.0
def merge_pf(srcs,FROM,maxpos=3,b0=1000,risk=None):
  # 13.12 (поздно): единый движок build/pf_engine.py — тот же расчёт для реплея, живого счёта, сайта и исследований
  import pf_engine
  OH={}
  for r in (D.get('hist') or [])+(D.get('dayx') or [])+D['day']:OH[r[0]]=(r[1],r[2],r[3])
  r=pf_engine.run([(nm,T) for nm,T,b in srcs],OH,FD,FROM,maxpos=maxpos,b0=b0,risk=risk or PF_RISK,cap=risk or PF_RISK,brake=PF_BRAKE,slip=PF_SLIP)
  # 14.12 (аудит GPT): кривая капитала движка идёт на сайт как есть (eq по закрытиям: комиссии, фандинг, добор T3) —
  # страница больше не пересчитывает её своей формулой
  r['eq']=[[d,round(v,2)] for d,v in sorted(r['eq'].items())];return r
# СРОК УДЕРЖАНИЯ ДЛЯ ОТКРЫТЫХ (15.12.2026, аудит «стопы, тейки, открытия»): у систем разный срок — лонги 14 дн.,
# шорты C — 10, E и T3 — 14, O — 7. Страница раньше считала «шорт = 10» для всех. Берём срок из самих сделок системы
# (самый частый «N дн.» по направлению) и кладём в открытую позицию: hd и xd_plan (дата выхода по сроку на закрытии).
import collections as _col,datetime as _dtm
def _hdmap():
  m={}
  for k in ('C','E','T3','O'):
    for t in (RP.get(k) or {}).get('trades',[]):
      h=t.get('how','')
      if h.endswith('дн.'):m.setdefault((k,t['dir']),_col.Counter())[int(h.split()[0])]+=1
  return {k:v.most_common(1)[0][0] for k,v in m.items()}
def _opens(lst,B):
  op=[];pend=[];HM=_hdmap()
  for nm,o,b in lst:
    if not o:continue
    k=_pf_scale(o)
    if o.get('e'):
      hd=HM.get((nm,o['dir']),14);xp=(_dtm.date.fromisoformat(o['d'])+_dtm.timedelta(days=hd)).isoformat()
      op.append(dict(o,src=nm,hd=hd,xd_plan=xp,exit_by=f'+{hd} дн.',pnl_now=round((o.get('pnl_now') or 0)/b*B*k,2),mg=round((o.get('mg') or 0)/b*B*k,2)))
    else:pend.append(dict(o,src=nm))
  op.sort(key=lambda x:x['d'])   # 15.12: при переполнении остаются 3 САМЫЕ РАННИЕ (как в движке), а не первые по списку систем
  return op[:3],pend
PFK=('C','E','T3','O')
# ВЕРСИЯ ПРАВИЛ (15.12.2026, аудит-PDF P0): любое изменение правил входа/выхода/риска/состава — НОВАЯ версия (и запись в законе).
# Каждая сделка и событие несут id (система-дата-сторона) и версию правил, по которым посчитаны.
RULES_V='PF4-2026.12.13'   # C+E+T3+O, риск 1,5%, ≤3, стоп-кран −11%, ETF D+2, проскальзывание стопа 0,2%
def _tag(T):
  for t in T:t['id']=f"{t.get('src','?')}-{t['d']}-{'L' if t['dir']>0 else 'S'}";t['rv']=RULES_V
  return T
if all(k in RP for k in PFK):
  RP['PF']=merge_pf([(k,RP[k]['trades'],1000) for k in PFK],'2024-01-11')
  RP['PF']['note']='★ фаворит: C+E+T3+O на весь депозит, ≤1,5% на сделку (T3 срезана до 1,5%), ≤3 одновременно, стоп-кран −11% → риск ×0,5'
  # СТУПЕНЬ 3% (14.12, просьба Shinobi_Di «добавь переключатель»): тот же фаворит, риск 3% на стоп — ТОЛЬКО для сравнения
  # в реплее. Не действует: ни живой счёт, ни сигналы его не используют. Переход — по закону после 10–15 живых сделок.
  RP['PF3']=merge_pf([(k,RP[k]['trades'],1000) for k in PFK],'2024-01-11',risk=0.03)
  # 16.12 (аудит-PDF P1, единые издержки): отдельная T3 ($7423) считается без фандинга и проскальзывания стопа и с «маржой по силе».
  # Для честного сравнения — та же T3 через движок фаворита: риск 1,5% на сделку, комиссия, фандинг, проскальзывание 0,2%, стоп-кран.
  RP['T3c']=merge_pf([('T3',RP['T3']['trades'],1000)],'2024-01-11')
  # 16.12 (вопрос Shinobi_Di «все стратегии в реплее соответствуют?»): тот же движок и для C, E, O и C+E — чтобы каждую систему
  # можно было сравнить с фаворитом на одинаковых издержках (риск 1,5%, комиссия, фандинг, проскальзывание стопа 0,2%, стоп-кран, ≤3)
  for _k,_ks in (('Cc',('C',)),('Ec',('E',)),('Oc',('O',)),('CEc',('C','E'))):
    RP[_k]=merge_pf([(k,RP[k]['trades'],1000) for k in _ks],'2024-01-11');RP[_k]['note']='+'.join(_ks)+' с издержками фаворита'
  print('с издержками фаворита:',{k:RP[k]['bal'] for k in ('Cc','Ec','Oc','CEc')})
  RP['T3c']['note']='T3 одна, с издержками фаворита (риск 1,5%, комиссия, фандинг, проскальзывание 0,2%), с 11.01.2024'
  print('T3 с издержками фаворита:',RP['T3c']['bal'],'сделок',len(RP['T3c']['trades']))
  RP['PF3']['note']='СТУПЕНЬ (не действует): фаворит C+E+T3+O с риском 3% на стоп — для сравнения'
  RP['PF']['open_all'],RP['PF']['pending']=_opens([(k,RP[k].get('open'),RP[k]['bal']) for k in PFK],RP['PF']['bal'])
  # живой счёт с 01.12.2026: C, E — живые счета; T3 и O досчитаны по тем же механическим правилам с 01.12
  _LV={'C':(PC['trades'],PC.get('open'),PC['bal']),'E':(PE['trades'],PE.get('open'),PE['bal'])}
  if '_t2' in dir():
    _bt,_tt,_ot=_t2('2026-12-01',reg=True);_LV['T3']=(_tt,_ot,_bt)
  setup_oi();_bo,_to,_oo=simulate({'start':'2026-12-01','bal0':1000,'rules':P['rules']},atr=True,hs=7);_LV['O']=(_to,_oo,_bo)
  # 30.12.2026 — СТАРТ АЛЬФЫ (Shinobi_Di: «обнуляй счёт, стартуем с 1000 у Кайроса, всё остальное — тесты до альфы»): счёт ★ идёт с ALPHA,
  # в него попадают только сделки со входом не раньше этого дня. Счёт 01–29.12 заморожен в D['paper_pf_pre'] и здесь не трогается.
  ALPHA='2026-12-30'
  _pf=merge_pf([(k,v[0],1000) for k,v in _LV.items()],ALPHA)
  if not _pf['eq']:_pf['eq']=[[ALPHA,1000]]   # первый день ещё не закрыт
  _pf['open_all'],_pf['pending']=_opens([(k,v[1],v[2]) for k,v in _LV.items() if v[1] and (v[1]['d']>=ALPHA if v[1].get('e') else v[1]['d']>=_dtm.date.fromordinal(_dtm.date.fromisoformat(ALPHA).toordinal()-1).isoformat())],_pf['bal'])
  _tag(_pf['trades']);_tag(_pf['open_all']);_tag(_pf['pending'])
  # 24.12 (134): журнал робота — дни, когда робот реально проверил рынок (запуск сборки). Дописывается только сегодняшний день, задним числом не заполняется;
  # сервер не работал — дня нет, журнал робота проседает так же, как у человека без отметки. Посев 01–24.12: дни с данными/сборкой в git и записи дневника Kairos (01–04.12).
  import time as _tmR;_RAN=sorted(d for d in set((D.get('paper_pf') or {}).get('ran',[]))|{_tmR.strftime('%Y-%m-%d',_tmR.gmtime())} if d>=ALPHA)
  D['paper_pf']={'start':ALPHA,'bal0':1000,'rules':dict(P['rules']),'note':'★ живой фаворит C+E+T3+O, счёт альфы с 30.12.2026',**_pf,'checked':dd[-1],'rv':RULES_V,'ran':_RAN}
  # ПРОВЕРКА НА НОВЫХ ДАННЫХ (15.12, аудит-PDF: «состав выбран на виденной истории»): с 16.12 параллельно ведём
  # фаворит C+E+T3+O и прежний вариант C+E на одних и тех же новых свечах, плюс удержание BTC. Правила не меняются — только измеряем.
  FW='2026-12-16'
  _fw=lambda ks:merge_pf([(k,_LV[k][0],1000) for k in ks],FW)
  _fpf,_fce=_fw(PFK),_fw(('C','E'))
  for _r,_ks in ((_fpf,PFK),(_fce,('C','E'))):
    _r['open_all'],_r['pending']=_opens([(k,_LV[k][1],_LV[k][2]) for k in _ks],_r['bal']);_r['open_all']=[o for o in _r['open_all'] if o['d']>=FW];_r['pending']=[o for o in _r['pending'] if o['d']>=FW];_tag(_r['trades']);_tag(_r['open_all'])
  _c0=next((r[3] for r in D['day'] if r[0]>=FW),None)
  D['fwd']={'from':FW,'rv':RULES_V,'checked':dd[-1],
    'PF':{k:_fpf[k] for k in('bal','trades','open_all','pending','stats','fund_missing')},
    'CE':{k:_fce[k] for k in('bal','trades','open_all','pending','stats','fund_missing')},
    'hold':{'c0':_c0,'c':D['day'][-1][3],'bal':round(1000*D['day'][-1][3]/_c0,2) if _c0 else None},
    'rule':'сравниваем только на свечах с 16.12.2026; вывод — не раньше 10–15 сделок у каждого; при нуле сделок вывода нет'}
  # сигналы ★ T3 и O для графика, таблички и ТГ (день сигнала = день до входа)
  import datetime as _dtt
  _pv=lambda x:(_dtt.date.fromisoformat(x)-_dtt.timedelta(days=1)).isoformat()
  SG=[]
  for k in ('T3','O'):
    for t in RP[k]['trades']:
      if t['d']>='2024-01-11':SG.append([_pv(t['d']),k+'★ '+('LONG' if t['dir']>0 else 'SHORT'),t['dir']])
    o=RP[k].get('open')
    if o:SG.append([o['d'] if not o.get('e') else _pv(o['d']),k+'★ '+('LONG' if o['dir']>0 else 'SHORT'),o['dir']])
  D['sig_pf']=sorted(SG)
  print('ПОРТФЕЛЬ: реплей',RP['PF']['bal'],'сделок',len(RP['PF']['trades']),'пропущено',len(RP['PF']['skipped']),'| живой',D['paper_pf']['bal'],'открыто',len(_pf['open_all']),'ждут входа',len(_pf['pending']))
for _k,_v in RP.items():
  if isinstance(_v,dict) and 'trades' in _v:
    _v.setdefault('from','2024-01-11');_v.setdefault('margin',0.15 if _k=='K' else P['rules']['margin'])
RULES2=_R2;RULES3=_R3
_old=D.get('replay') or {}
for _k in ('S','S2'):   # счета S и S2 строит robot_sync/stress_index — не затираем
  if _k in _old and _k not in RP:RP[_k]=_old[_k]
D['replay']=RP
print('реплей:',' '.join(f"{k} ${RP[k]['bal']:.0f}" for k in 'ABCDEFK'))
import datetime as _dU
D['updated']=_dU.datetime.now(_dU.timezone.utc).strftime('%d.%m.%Y %H:%M UTC')+' · сборка робота (данные по '+dd[-1]+')'   # 14.12: автоматически, раньше вписывалось руками и устарело
# 16.12 (аудит DeepSeek №2: «нет статистической оценки значимости»): 95% интервал итога реплея — бутстрэп по сделкам.
# Доходность сделки r = pnl / баланс до входа; 4000 раз тянем столько же сделок с возвращением и перемножаем (1+r).
# Оговорка: сделки считаются независимыми, перекрытие позиций и порядок не учтены — интервал скорее узкий, чем широкий.
import random as _rnd
def _ci(T,B=4000,b0=1000):
  r=[t['pnl']/t['be'] for t in T if t.get('be')]
  if len(r)<8:return None
  g=_rnd.Random(16);fin=[];mr=[]
  for _ in range(B):
    s=[r[g.randrange(len(r))] for _ in r];v=b0
    for x in s:v*=1+x
    fin.append(v);mr.append(sum(s)/len(s))
  fin.sort();mr.sort();q=lambda a,p:a[min(len(a)-1,int(p*len(a)))]
  return {'n':len(r),'B':B,'bal_lo':round(q(fin,.025)),'bal_med':round(q(fin,.5)),'bal_hi':round(q(fin,.975)),
          'mean_r':round(sum(r)/len(r),5),'mean_lo':round(q(mr,.025),5),'mean_hi':round(q(mr,.975),5),
          'p_loss':round(sum(1 for v in fin if v<b0)/B,4)}
for _k in ('PF','CEc','Cc','Ec','T3c','Oc'):
  if _k in RP and RP[_k].get('trades'):RP[_k]['ci']=_ci(RP[_k]['trades'])
# 16.12 (Shinobi_Di: «старое убрать, всё в соответствии»): архивные модели в data.json не выгружаем — на странице их нет,
# чтобы аудит видел только то, что реально работает. Исходные сделки C/E/T3/O остаются как вход для движка (результат — *c).
for _k in ('A','B','D','F','K','S','S2','T','T2'):RP.pop(_k,None)
for _k,_src in (('C','Cc'),('E','Ec'),('T3','T3c'),('O','Oc'),('CE','CEc')):
  if _k in RP:RP[_k]['note']=f'ИСХОДНЫЕ сделки {_k} — вход для движка; итог на движке фаворита: replay.{_src}'
json.dump(D,open('data.json','w'),ensure_ascii=False,separators=(',',':'))
print('E: баланс',PE['bal'],'| сделок',len(te),'| открыта',oe)
print('D: баланс',PD['bal'],'| сделок',len(td),'| открыта',od)
print('C: баланс',PC['bal'],'| сделок',len(tc),'| открыта',oc)
print('B: баланс',PB['bal'],'| сделок',len(tb),'| открыта',ob);print('A: баланс',round(bal,2),'| сделок',len(trades),'| открыта',openp,'| проверено по',dd[-1])
