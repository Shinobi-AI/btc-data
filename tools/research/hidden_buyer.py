# ГИПОТЕЗА Shinobi_Di «СКРЫТЫЙ ПОКУПАТЕЛЬ ДРОБИТ ОБЪЁМ» (17.12.2026)
# «Три свечи выделяются, а между ними шум — эти свечи выдают скрытого покупателя, который разбил свой объём,
#  и потом происходит рост и пробитие». Образец — спор 16.12: всплески дельты +56,6 / +37,3 / +22,9 $M на 4Ч,
#  каждый следующий ниже по цене (47 001 → 45 474 → 43 789), потом рост.
#
# ПРАВИЛА ЗАПИСАНЫ ДО ЗАПУСКА (сетка — только показать устойчивость, лучший вариант не выбирается):
#  • Данные: спот Binance (как на странице), BTC/ETH/SOL-USDT, 4Ч и 1Ч, 2020-01 … сейчас. d = 2 × покупки по рынку − объём ($).
#  • Всплеск: зелёная дельта d > K × медиана |d| за 120 предыдущих свечей (K = 2,5). Всплески — не ближе 3 свечей друг к другу.
#  • Формация на свече i (она сама — всплеск): за последние 24 свечи есть ≥ 3 всплеска; три самых больших из них
#    («выделяются»), последний из которых — i, по закрытиям СНИЖАЮТСЯ (покупатель берёт всё ниже), и закрытие i ниже закрытия 24 свечи назад (цена падает).
#  • Сделка LONG: вход — открытие следующей свечи; стоп — минимум последних 6 свечей −0,1%; тейк 2R; срок 12 свечей
#    (4Ч: 2 суток, 1Ч: 12 часов), затем выход по закрытию. Стоп и тейк в одной свече — считаем стоп. Комиссия 0,055%×2.
#    После сигнала пауза 12 свечей.
#  • База 1: те же выходы, вход на каждой свече, где цена упала за 24 свечи (закрытие ниже, чем 24 свечи назад) — без всплесков.
#  • База 2: вход на одиночном всплеске при падающей цене (1 всплеск вместо 3) — что даёт именно «три подряд».
#  • Проверка образца: печатается, ловит ли правило сам случай 16.12 (если нет — правило описывает не то).
import os,sys,zipfile,json,urllib.request,time,datetime as dt
import numpy as np
CACHE='/tmp/bnbspot';os.makedirs(CACHE,exist_ok=True)
B='https://data.binance.vision/data/spot'

def get(url,fn):
  if os.path.exists(fn):return True
  for k in range(3):
    try:urllib.request.urlretrieve(url,fn);return True
    except Exception as e:
      if '404' in str(e):return False
      time.sleep(2)
  return False

def load(sym,iv):
  rows=[]
  def parse(fn):
    z=zipfile.ZipFile(fn);txt=z.read(z.namelist()[0]).decode()
    for ln in txt.splitlines():
      if ln and ln[0].isdigit():
        p=ln.split(',');t0=int(p[0]);t0=t0//1000 if t0>1e14 else t0
        rows.append((t0,float(p[1]),float(p[2]),float(p[3]),float(p[4]),float(p[7]),float(p[10])))
  today=dt.date.today()
  for y in range(2020,today.year+1):
    for m in range(1,13):
      if (y,m)>=(today.year,today.month):break
      fn=f'{CACHE}/{sym}-{iv}-{y}-{m:02d}.zip'
      if get(f'{B}/monthly/klines/{sym}/{iv}/{sym}-{iv}-{y}-{m:02d}.zip',fn):parse(fn)
  d=dt.date(today.year,today.month,1)
  while d<today:
    fn=f'{CACHE}/{sym}-{iv}-{d}.zip'
    if get(f'{B}/daily/klines/{sym}/{iv}/{sym}-{iv}-{d}.zip',fn):parse(fn)
    d+=dt.timedelta(days=1)
  try:  # хвост — открытый API спота
    have=max(r[0] for r in rows)
    js=json.loads(urllib.request.urlopen(f'https://data-api.binance.vision/api/v3/klines?symbol={sym}&interval={iv}&startTime={have+1}&limit=1000',timeout=20).read())
    now=time.time()*1000
    for k in js:
      if int(k[6])<now:rows.append((int(k[0]),float(k[1]),float(k[2]),float(k[3]),float(k[4]),float(k[7]),float(k[10])))
  except Exception as e:print('api',sym,iv,e,file=sys.stderr)
  a=np.array(rows);a=a[np.argsort(a[:,0])];_,u=np.unique(a[:,0],return_index=True);return a[u]

def ts(ms):return dt.datetime.fromtimestamp(ms/1000,dt.timezone.utc).strftime('%Y-%m-%d %H:%M')

def trade(i,o,h,l,c,fee=0.0011):
  n=len(c)
  if i+13>=n:return None
  e=o[i+1];stp=l[i-5:i+1].min()*0.999;R=e-stp
  if R<=0:return None
  tp=e+2*R;res=None
  for j in range(i+1,i+13):
    if l[j]<=stp:res=-1.0;break
    if h[j]>=tp:res=2.0;break
  if res is None:res=float((c[i+12]-e)/R)
  return round(res-fee*e/R,3)

def signals(A,K=2.5,W=24,need=3,gap=3,mode='form'):
  t,o,h,l,c,qv,tb=A.T;d=2*tb-qv;n=len(c)
  from numpy.lib.stride_tricks import sliding_window_view as sw
  med=np.full(n,np.nan);med[120:]=np.median(sw(np.abs(d),120),1)[:n-120]   # медиана |d| за 120 свечей ДО i
  spk=(d>K*med)
  # всплески не ближе gap свечей: оставляем первый в группе
  idx=[];last=-99
  for i in np.where(spk)[0]:
    if i-last>=gap:idx.append(i);last=i
  idx=np.array(idx);S=set(idx.tolist())
  out=[];cool=-1
  for i in range(140,n-13):
    if i<cool:continue
    if mode=='base1':
      if c[i]<c[i-W]:
        r=trade(i,o,h,l,c)
        if r is not None:out.append((int(t[i]),r));cool=i+12
      continue
    if i not in S or not c[i]<c[i-W]:continue
    if mode=='base2':
      r=trade(i,o,h,l,c)
      if r is not None:out.append((int(t[i]),r));cool=i+12
      continue
    w=idx[(idx>i-W)&(idx<=i)]
    if len(w)<need:continue
    last3=np.sort(w[np.argsort(d[w])[-3:]])          # три самых заметных всплеска окна, по времени
    if last3[-1]!=i:continue                          # сигнал — на последнем из них
    if not (c[last3[0]]>c[last3[1]]>c[last3[2]]):continue
    r=trade(i,o,h,l,c)
    if r is not None:out.append((int(t[i]),r,[ts(t[k]) for k in last3],[round(float(d[k]/1e6),1) for k in last3]));cool=i+12
  return out,d,med,idx

def summ(res,lab):
  if not res:return {'lab':lab,'n':0}
  r=np.array([x[1] for x in res]);yr=np.array([time.gmtime(x[0]/1000).tm_year for x in res])
  g=np.random.default_rng(17);bs=[g.choice(r,len(r)).mean() for _ in range(2000)]
  return {'lab':lab,'n':len(r),'avgR':round(float(r.mean()),3),'ci95':[round(float(np.percentile(bs,2.5)),3),round(float(np.percentile(bs,97.5)),3)],
          'в_плюс':round(float((r>0).mean()),2),'2020_23':[int((yr<=2023).sum()),round(float(r[yr<=2023].mean()),3) if (yr<=2023).any() else None],
          '2024_26':[int((yr>=2024).sum()),round(float(r[yr>=2024].mean()),3) if (yr>=2024).any() else None]}

if __name__=='__main__':
  OUT={'main':[],'grid':[],'пул':{}};POOL={'form':[],'base1':[],'base2':[]}
  for sym in ('BTCUSDT','ETHUSDT','SOLUSDT'):
    for iv in ('4h','1h'):
      A=load(sym,iv);print('==',sym,iv,'свечей',len(A),ts(A[0,0]),'…',ts(A[-1,0]))
      if sym=='BTCUSDT' and iv=='4h':
        f,d,med,idx=signals(A);t=A[:,0];c=A[:,4]
        e=int(dt.datetime(2026,12,16,16,tzinfo=dt.timezone.utc).timestamp()*1000);k=np.where(t==e)[0]
        if len(k):
          k=int(k[0]);sp=[ (ts(t[j]),round(float(d[j]/1e6),1),round(float(d[j]/med[j]),1),round(float(c[j]))) for j in idx[(idx>k-24)&(idx<=k)]]
          print('ОБРАЗЕЦ 16.12 16:00: всплески в окне (время, дельта $M, во сколько раз выше медианы, закрытие):',sp)
          print('  правило ловит образец:',any(x[0]==e for x in f))
          OUT['образец']={'всплески':sp,'ловит':any(x[0]==e for x in f)}
      for mode,lab in (('form','ФОРМАЦИЯ: 3 всплеска, каждый ниже по цене'),('base2','база 2: один всплеск при падении'),('base1','база 1: просто падение, без всплесков')):
        res=signals(A,mode=mode)[0];POOL[mode]+=res;S=summ(res,f'{sym} {iv} {lab}');OUT['main'].append(S);print(json.dumps(S,ensure_ascii=False))
        if mode=='form':OUT.setdefault('случаи',{})[f'{sym} {iv}']=[[ts(x[0]),x[1],x[2],x[3]] for x in res]
      for K in (2.0,3.0):
        S=summ(signals(A,K=K)[0],f'{sym} {iv} формация K={K}');OUT['grid'].append(S);print('сетка',json.dumps(S,ensure_ascii=False))
  for m,lab in (('form','ВСЕ: ФОРМАЦИЯ'),('base2','ВСЕ: база 2 (один всплеск)'),('base1','ВСЕ: база 1 (падение)')):
    OUT['пул'][m]=summ(POOL[m],lab);print('ПУЛ',json.dumps(OUT['пул'][m],ensure_ascii=False))
  os.makedirs('data/research',exist_ok=True);json.dump(OUT,open('data/research/hidden_buyer.json','w'),ensure_ascii=False,indent=1)
