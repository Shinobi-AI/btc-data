# ТЕСТЫ МАТЕМАТИКИ (16.12.2026, по аудиту DeepSeek №2: «логика индикаторов не покрыта unit-тестами»).
# Каждый тест — известный вход и посчитанный вручную ответ. Запуск: python3 tools/tests/test_math.py (или pytest tools/tests).
# Блокирующий шаг в build/autobuild.sh: если формула сломается, сборка остановится.
#  • движок портфеля build/pf_engine.py: размер позиции от риска 1,5%, комиссия, проскальзывание стопа, фандинг,
#    не больше 3 позиций, стоп-кран −11%, пометка пропусков фандинга;
#  • индикаторы страницы (EMA, MACD, пересечение линий ETF) — в браузере, сверка с независимым расчётом на Python;
#  • вход робота: день входа = день сигнала + 1 (сигнал ≠ вход).
import os,sys,json,math
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0,os.path.join(ROOT,'build'))  # pf_engine, prints
import pf_engine as E

def near(a,b,eps=0.01):return abs(a-b)<=eps

def days(n,start=(2025,1,1)):
  import datetime as dt
  d0=dt.date(*start);return [(d0+dt.timedelta(days=i)).isoformat() for i in range(n)]

def flat_oh(D,p=100.0):return {d:(p,p,p) for d in D}

# ── движок ──────────────────────────────────────────────────────────────────────────────
def test_stop_loss_sizing_fee_slip():
  # LONG 100, стоп 95 (5%). Риск 1,5% от $1000 = $15 → номинал $300. Выход по стопу с проскальзыванием 0,2%: 95×0,998=94,81.
  # PnL = 300×(94,81/100−1) − 300×0,0011 = −15,57 − 0,33 = −15,90
  D=days(10);OH=flat_oh(D)
  t={'d':D[1],'xd':D[3],'dir':1,'e':100,'x':95,'stp':95,'how':'стоп','why':'тест'}
  r=E.run([('C',[t])],OH,{},D[0],slip=0.002)
  assert len(r['trades'])==1 and near(r['trades'][0]['pnl'],-15.90),r['trades']
  assert near(r['bal'],984.10)

def test_time_exit_profit():
  # выход по сроку на +10%: 300×0,10 − 0,33 = 29,67; проскальзывание на выход по сроку не действует
  D=days(20);OH=flat_oh(D)
  t={'d':D[1],'xd':D[15],'dir':1,'e':100,'x':110,'stp':95,'how':'14 дн.','why':'тест'}
  r=E.run([('C',[t])],OH,{},D[0],slip=0.002)
  assert near(r['trades'][0]['pnl'],29.67),r['trades']

def test_short_mirror():
  # SHORT 100, стоп 105, выход по стопу: 300×(−(105×1,002/100−1)) − 0,33 = −300×0,0521 − 0,33 = −15,96
  D=days(10);OH=flat_oh(D)
  t={'d':D[1],'xd':D[3],'dir':-1,'e':100,'x':105,'stp':105,'how':'стоп','why':'тест'}
  r=E.run([('E',[t])],OH,{},D[0],slip=0.002)
  assert near(r['trades'][0]['pnl'],-15.96),r['trades']

def test_funding_long_pays():
  # LONG держим 3 дня после входа, фандинг 0,01% в день → платим 300×0,0003 = 0,09
  D=days(10);OH=flat_oh(D);FD={D[2]:0.0001,D[3]:0.0001,D[4]:0.0001}
  t={'d':D[1],'xd':D[4],'dir':1,'e':100,'x':100,'stp':95,'how':'3 дн.','why':'тест'}
  r=E.run([('C',[t])],OH,FD,D[0])
  assert near(r['trades'][0]['pnl'],-0.33-0.09),r['trades']
  assert r['fund_missing']==[]

def test_funding_missing_flagged():
  D=days(10);OH=flat_oh(D)
  t={'d':D[1],'xd':D[4],'dir':1,'e':100,'x':100,'stp':95,'how':'3 дн.','why':'тест'}
  r=E.run([('C',[t])],OH,{},D[0])
  assert r['fund_missing']==[D[2],D[3],D[4]] and r['trades'][0].get('fund_missing')

def test_max_three_positions():
  D=days(30);OH=flat_oh(D)
  T=[{'d':D[1],'xd':D[20],'dir':1,'e':100,'x':100,'stp':95,'how':'14 дн.','why':str(k)} for k in range(4)]
  r=E.run([('C',T[:2]),('E',T[2:])],OH,{},D[0])
  assert len(r['trades'])==3 and len(r['skipped'])==1,(len(r['trades']),r['skipped'])

def test_brake_halves_risk():
  # 8 стопов подряд по −1,59% → счёт ниже пика больше чем на 11% → следующая сделка с риском 0,75%
  D=days(60);OH=flat_oh(D);T=[]
  for k in range(9):
    T.append({'d':D[1+k*5],'xd':D[3+k*5],'dir':1,'e':100,'x':95,'stp':95,'how':'стоп','why':str(k)})
  r=E.run([('C',T)],OH,{},D[0],slip=0.002)
  lost=1-r['trades'][7]['bal']/1000
  assert lost>0.11,lost
  assert r['trades'][8].get('brake') and near(r['trades'][8]['risk'],0.0075,1e-6),r['trades'][8]

def test_drawdown_uses_intraday_low():
  # LONG 100 со стопом 90 (10%), номинал $150; на следующий день минимум 92 → худшая точка счёта −150×0,08 −0,165 = −12,17 → ≈1,22%
  D=days(10);OH=flat_oh(D);OH[D[2]]=(100,92,100)
  t={'d':D[1],'xd':D[5],'dir':1,'e':100,'x':100,'stp':90,'how':'4 дн.','why':'тест'}
  r=E.run([('C',[t])],OH,{},D[0])
  assert near(r['stats']['dd_day'],0.0122,0.0002),r['stats']

# ── индикаторы страницы (браузер) против независимого Python ───────────────────────────────
def ema_py(a,n):
  k=2/(n+1);e=None;o=[]
  for v in a:
    if v is None:o.append(e);continue
    e=v if e is None else v*k+e*(1-k);o.append(e)
  return o

def page_eval(js):
  from playwright.sync_api import sync_playwright
  stub=open(os.path.join(ROOT,'tools','tests','chart_stub.js')).read()
  with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page()
    def h(r):
      u=r.request.url
      if 'cdnjs' in u and 'chart' in u.lower():r.fulfill(body=stub,content_type='application/javascript')
      elif u.startswith('file:'):r.continue_()
      else:r.abort()
    pg.route('**/*',h);pg.goto('file://'+os.path.join(ROOT,'index.html'));pg.wait_for_timeout(1500)
    out=pg.evaluate(js);b.close();return out

def test_page_ema_macd_cross():
  # в сборке (autobuild.yml) браузера нет — там тест пропускается; полностью он идёт в tg.yml перед отправкой в Telegram
  try:import playwright  # noqa
  except ImportError:print('  (пропущен: нет браузера в этой среде)');return
  import random
  random.seed(7);c=[100.0]
  for i in range(299):c.append(c[-1]*(1+random.gauss(0,0.02)))
  # две линии, которые пересекаются ровно на индексе 50 вверх и на 120 вниз
  f=[(-1 if i<50 else 1)*(1 if i<120 else -1)*1.0 for i in range(200)];s=[0.0]*200
  R=page_eval("(()=>{const c=%s;const M=macdOf(c);const X=etfCross({f:%s,s:%s},200,1);return {e12:emaArr(c,12),m:M.m,s:M.s,x:X.map(o=>[o.i,o.dir])}})()"%(json.dumps(c),json.dumps(f),json.dumps(s)))
  e12=ema_py(c,12);e26=ema_py(c,26);m=[(a-b) for a,b in zip(e12,e26)]
  sg=ema_py([v if i>=25 else None for i,v in enumerate(m)],9)
  assert all(near(a,b,1e-9) for a,b in zip(R['e12'],e12))
  assert all(R['m'][i] is None for i in range(33)) and all(near(R['m'][i],m[i],1e-9) for i in range(33,300))
  assert all(near(R['s'][i],sg[i],1e-9) for i in range(33,300))
  assert R['x']==[[50,1],[120,-1]],R['x']

# ── отпечатки дельты: код страницы (printsFind) и робота (build/prints.py) дают одно и то же ─────────────────────────
def test_prints_page_equals_robot():
  try:import playwright  # noqa
  except ImportError:print('  (пропущен: нет браузера в этой среде)');return
  import random,prints as PR
  cases=[]
  for seed in range(6):
    random.seed(seed);d=[random.gauss(0,1e6) for _ in range(400)]
    for st in range(40,380,60):   # подсаживаем формацию: три снижающихся всплеска через 6 свечей и пробой
      sg=1 if (st//60)%2==0 else -1
      for k,v in ((st,9e6),(st+6,7e6),(st+12,5e6),(st+14,8e6)):d[k]=v*sg
    cases.append(d)
  js=page_eval("(()=>{const C=%s;return C.map(d=>[...printsFind(d,1),...printsFind(d,-1)].map(z=>[z.j,z.side,z.s3]))})()"%json.dumps(cases))
  py=[[[j,side,s3] for side in (1,-1) for j,s3,_ in PR.detect(d,side)] for d in cases]
  assert sum(len(x) for x in py)>=6,py
  assert js==py,(js[:2],py[:2])

def test_prints_avg_page_equals_robot():
  # средняя цена отпечатка: printsAvg (страница) = avg_price (робот)
  try:import playwright  # noqa
  except ImportError:print('  (пропущен: нет браузера в этой среде)');return
  import random,prints as PR
  random.seed(7);cs=[]
  for _ in range(20):
    n=12;c=[40000+random.uniform(-3000,3000) for _ in range(n)];h=[x+random.uniform(0,500) for x in c];l=[x-random.uniform(0,500) for x in c]
    d=[random.uniform(-5e7,5e7) for _ in range(n)];s3=sorted(random.sample(range(n),3));cs.append([s3,d,h,l,c])
  js=page_eval("(()=>{const C=%s;return C.map(a=>Math.round(printsAvg(...a)))})()"%json.dumps(cs))
  py=[PR.avg_price(*a) for a in cs]
  assert js==py,(js[:3],py[:3])

def test_prints_catches_bet_case():
  # образец спора 16.12 (спот Binance 4Ч, $M): 24 свечи до 16.12 16:00 и пробой 16.12 20:00 (+33,4) — отпечаток покупателя
  import prints as PR
  d=[-21.6,6,-3.5,-24,-20,-0.3,-3.6,-17.3,-0.5,5.4,56.6,7.5,20.2,-3.6,-21.2,16.6,-9.2,37.3,-7.8,10.7,3.0,9.6,-15.7,22.9,33.4]
  d=[0.0]*10+[v*1e6 for v in d]
  f=PR.detect(d,1)
  assert f and f[-1][0]==len(d)-1,f

# ── сигнал ≠ вход у живого счёта ───────────────────────────────────────────────────────────
def test_live_entry_is_next_candle():
  D=json.load(open(os.path.join(ROOT,'build','data.json')))
  import datetime as dt
  for t in (D.get('paper_pf') or {}).get('trades',[])+(D.get('paper_pf') or {}).get('open_all',[]):
    assert t.get('sd'),t
    assert (dt.date.fromisoformat(t['d'])-dt.date.fromisoformat(t['sd'])).days==1,t

def test_liq_bybit_isolated():
  # 20.12 (57): ликвидация изолированной позиции — формула Bybit (UTA, с 02.09.2025); пример из справки Bybit:
  # лонг 1 BTC по 40 000, ×50, MMR 0,5% → (40 000 − 800) ÷ (1 − 0,005) = 39 396,98
  H=open(os.path.join(ROOT,'build','btc_cycle_map.html'),encoding='utf-8').read()
  assert 'function liqPrice(side,E,L){return side>0?E*(1-1/L)/(1-MMR):E*(1+1/L)/(1+MMR);}' in H
  liq=lambda d,E,L,m=0.005:E*(1-1/L)/(1-m) if d>0 else E*(1+1/L)/(1+m)
  assert abs(liq(1,40000,50)-39396.98)<0.01
  assert abs(liq(1,46500,5)/46500-1+0.196)<0.001 and abs(liq(-1,46500,5)/46500-1-0.194)<0.001

# ── 22.12 (93): Зеркало — код страницы (двойник, капитал по дням, индекс 2.0) совпадает с эталоном tools/research/mirror2.py ──
def test_mirror_page_equals_reference():
  try:import playwright  # noqa
  except ImportError:print('  (пропущен: нет браузера в этой среде)');return
  import random
  sys.path.insert(0,os.path.join(ROOT,'tools','research'));import mirror2 as M2
  D=json.load(open(os.path.join(ROOT,'build','data.json')))
  OH={r[0]:(r[1],r[2],r[3]) for r in D['day']};days=sorted(OH);FD={d:v for d,v in D['funding']}
  T=days[-1];W=[d for d in days if d>=M2.add(T,-364)];b0=1000.0;rf=M2.r_eff(0,D['replay']['PF']['stats']['cagr'])
  # 27.12: окно теста скользит по датам; 27.12 случайный набор сделок за год ушёл в −21%, «цели» индекса стали 0 и
  # проверка этой ветки потеряла смысл (тест упал на последней строке, страница и эталон при этом совпадали).
  # Берём первый засев, где живы все ветки индекса; сама сверка страницы с эталоном — прежняя.
  for seed in range(2,200):
    rnd=random.Random(seed);ent=[(d,rnd.choice((1,-1)),0.04,0.08) for d in W[:-1:9]]+[(W[-5],1,0.03,None)]
    E,tr=M2.run_trades(W,OH,FD,ent,b0)
    fl=[(W[40],'red','без стопа'),(W[120],'yellow','нет тезиса')];J=sorted(set(W[::3])|{t['d'] for t in tr});td=[t['d'] for t in tr]
    py=M2.di2(E,b0,W[0],T,fl,set(J),td,rf)
    if len(tr)>=30 and py['rm']>0 and py['goals']>0:break
  R=page_eval("""(()=>{H4.length=0;S.live=false;const R=%s;
    const ent=R.ent.map(([d,s,sp,tp],i)=>{const e=DAY.find(r=>isoD(r.t)===d).c,t=Date.parse(d+'T00:00:00Z')+864e5;return {id:i+1,te:t,t0:t,date:d,side:s,e,st0:e*(1-s*sp),tk0:tp?e*(1+s*tp):null,th:'тезис для сверки с эталоном',ev:false};});
    const TW=mirTwin(ent,R.b0),C={};for(const r of DAY)C[isoD(r.t)]=r.c;
    const E=mirEq(R.b0,R.d0,TW.tw.hist,TW.tw.open,R.T,C),di=mirDI(R.E,R.b0,R.d0,R.T,R.fl,R.J,R.td,R.rf);
    return {E,di:{total:di.total,rm:di.rm,reg:di.reg,goals:di.goals,curve:di.curve,red:di.red,yellow:di.yellow,n:di.n,months:di.months},
      tr:TW.tw.hist.concat(TW.tw.open).sort((a,b)=>a.te-b.te).map(p=>[p.date,p.how||null,p.xd||null,p.pnl==null?null:Math.round(p.pnl*1e4)/1e4,Math.round(p.q*1e3)])};})()"""%json.dumps(dict(ent=ent,b0=b0,d0=W[0],T=T,E=E,fl=fl,J=J,td=td,rf=rf)))
  pt=sorted([[t['d'],t['how'],t['xd'],round(t['pnl'],4),round(t['q']*1e3)] for t in tr])   # у эталона — порядок выходов, у страницы — входов
  op=[t for t in R['tr'] if t[1] is None]
  # 24.12: сравниваем как наборы — две сделки с одной датой входа страница держит в порядке входа, эталон — по дате выхода
  # (с 24.12 окно теста дало такую пару: 19.12 стоп 21.12 и 19.12 стоп 22.12 — сделки те же, порядок разный)
  A=sorted(t for t in R['tr'] if t[1] is not None)
  assert A==pt,[(a,b) for a,b in zip(A,pt) if a!=b][:3]
  assert all(t[0]>=M2.add(T,-14) for t in op),op   # открытые — только моложе 14 дней (их учёт в капитале сверяет проверка E ниже)
  assert all(near(R['E'][d],E[d],0.011) for d in E),[(d,R['E'][d],E[d]) for d in E if not near(R['E'][d],E[d],0.011)][:3]
  assert R['di']=={k:py[k] for k in R['di']},(R['di'],py)
  assert len(tr)>=30 and py['rm']>0 and py['goals']>0,py

if __name__=='__main__':
  bad=0;T=[(k,v) for k,v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
  for k,f in T:
    try:f();print('✔',k)
    except Exception as e:bad+=1;print('✘',k,'→',repr(e)[:300])
  print(f'ИТОГО: {len(T)-bad}/{len(T)} прошло');sys.exit(1 if bad else 0)
