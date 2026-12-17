# СЛЕПОК ДЕЛЬТЫ ИЗ СПОРА 16.12.2026 И ПОИСК ПОХОЖИХ ФОРМАЦИЙ (17.12.2026, по просьбе Shinobi_Di:
# «я не уровень вижу, я формацию дельты — посчитай свечи дельты с нашего спора, их высоту и поочерёдность, сделай слепок
# для поиска»).
#
# ПРАВИЛА ЗАПИСАНЫ ДО ЗАПУСКА:
#  • Данные: Binance СПОТ BTCUSDT 4Ч, 2020-01 … 2026-12-16 (data.binance.vision + data-api.binance.vision) — та же дельта,
#    что на нашей странице (страница берёт спот). (Первая версия брала фьючерсы — архив за 16.12 не вышел, API из США закрыт.)
#    Дельта свечи d = 2 × покупки по рынку ($) − весь объём ($).
#  • Слепок: 24 свечи 4Ч (4 дня), последняя — 16.12.2026 16:00 UTC (та, что Shinobi_Di видел, когда сказал «тут будет рост»).
#    Нормировка: d / среднее |d| за эти 24 свечи — важны высота и порядок столбиков, а не масштаб объёма.
#  • Похожесть: корреляция Пирсона нормированных последовательностей. Берём окна с корреляцией ≥ 0,6, не пересекающиеся
#    (между концами ≥ 24 свечей), кроме самого слепка и всего, что после 2026-12-10.
#  • Что дальше (от закрытия последней свечи окна): доходность через 4ч, 12ч, 24ч, 48ч; максимум вверх и вниз за 24ч;
#    сделка LONG: вход на открытии следующей свечи, стоп — минимум окна за последние 6 свечей −0,1%, тейк 2R,
#    срок 12 свечей (48ч), комиссия 0,055%×2.
#  • База: то же самое для ВСЕХ окон истории (каждые 6 свечей) — с чем сравнивать.
#  • Вариант Б (вторым, не вместо): плюс цена в окне тоже похожа на слепок (корреляция пути цены ≥ 0,5).
import os,sys,zipfile,json,urllib.request,time,datetime as dt
import numpy as np

CACHE=os.environ.get('DS_CACHE','/tmp/bnb4h');os.makedirs(CACHE,exist_ok=True)
N=24;END='2026-12-16 16:00'

def get(url,fn):
  if os.path.exists(fn):return True
  for k in range(4):
    try:urllib.request.urlretrieve(url,fn);return True
    except Exception as e:print('повтор',url.split('/')[-1],e,file=sys.stderr);time.sleep(3)
  return False

def parse(fn,rows):
  z=zipfile.ZipFile(fn);txt=z.read(z.namelist()[0]).decode()
  for ln in txt.splitlines():
    if ln and ln[0].isdigit():
      p=ln.split(',');ts0=int(p[0]);ts0=ts0//1000 if ts0>1e14 else ts0;rows.append((ts0,float(p[1]),float(p[2]),float(p[3]),float(p[4]),float(p[7]),float(p[10])))

def load():
  rows=[];B='https://data.binance.vision/data/spot'
  for y in range(2020,2027):
    for m in range(1,13):
      if (y,m)>(2026,11):break
      fn=f'{CACHE}/s-m-{y}-{m:02d}.zip'
      if get(f'{B}/monthly/klines/BTCUSDT/4h/BTCUSDT-4h-{y}-{m:02d}.zip',fn):parse(fn,rows)
  for dd in range(1,17):
    fn=f'{CACHE}/s-d-2026-12-{dd:02d}.zip'
    if get(f'{B}/daily/klines/BTCUSDT/4h/BTCUSDT-4h-2026-12-{dd:02d}.zip',fn):parse(fn,rows)
    else:print('нет дня',dd,file=sys.stderr)
  # дневного файла за последние дни может ещё не быть — добираем из открытого API спота Binance (те же поля, taker buy)
  have=max(r[0] for r in rows) if rows else 0
  for host in ('https://data-api.binance.vision',):
    try:
      u=f'{host}/api/v3/klines?symbol=BTCUSDT&interval=4h&startTime={int(have)+1}&limit=100'
      js=json.loads(urllib.request.urlopen(u,timeout=20).read())
      now=time.time()*1000
      for k in js:
        if int(k[6])<now:rows.append((int(k[0]),float(k[1]),float(k[2]),float(k[3]),float(k[4]),float(k[7]),float(k[10])))
      print('из API',host,'закрытых свечей',sum(1 for k in js if int(k[6])<now));break
    except Exception as e:print('API',host,e,file=sys.stderr)
  a=np.array(rows);a=a[np.argsort(a[:,0])];_,u=np.unique(a[:,0],return_index=True);return a[u]

def ts(ms):return dt.datetime.utcfromtimestamp(ms/1000).strftime('%Y-%m-%d %H:%M')

def nz(x):m=np.abs(x).mean();return x/m if m>0 else x
def corr(a,b):
  a=a-a.mean();b=b-b.mean();q=np.sqrt((a*a).sum()*(b*b).sum());return float((a*b).sum()/q) if q>0 else 0.0

def outcome(i,o,h,l,c,fee=0.0011):
  # i — последняя свеча окна
  n=len(c);r={}
  for k,lab in ((1,'4ч'),(3,'12ч'),(6,'24ч'),(12,'48ч')):
    r[lab]=round(float(c[i+k]/c[i]-1)*100,2) if i+k<n else None
  if i+6<n:r['макс_вверх_24ч']=round(float(h[i+1:i+7].max()/c[i]-1)*100,2);r['макс_вниз_24ч']=round(float(l[i+1:i+7].min()/c[i]-1)*100,2)
  if i+13<n:
    e=o[i+1];stp=l[i-5:i+1].min()*0.999;R=e-stp
    if R>0:
      tp=e+2*R;res=None
      for j in range(i+1,i+13):
        if l[j]<=stp:res=-1.0;break
        if h[j]>=tp:res=2.0;break
      if res is None:res=float((c[i+12]-e)/R)
      r['R']=round(res-fee*e/R,3);r['стоп_%']=round(float(R/e*100),2)
  return r

def agg(L,lab):
  if not L:return {'lab':lab,'n':0}
  S={'lab':lab,'n':len(L)}
  for k in ('4ч','12ч','24ч','48ч','макс_вверх_24ч','макс_вниз_24ч'):
    v=np.array([x[k] for x in L if x.get(k) is not None])
    if len(v):S[k]={'сред':round(float(v.mean()),2),'медиана':round(float(np.median(v)),2),'доля_вверх':round(float((v>0).mean()),2)}
  R=np.array([x['R'] for x in L if 'R' in x])
  if len(R):
    g=np.random.default_rng(17);bs=[g.choice(R,len(R)).mean() for _ in range(3000)]
    S['сделка_R']={'n':len(R),'сред':round(float(R.mean()),3),'ci95':[round(float(np.percentile(bs,2.5)),3),round(float(np.percentile(bs,97.5)),3)],'в_плюс':round(float((R>0).mean()),2)}
  return S

if __name__=='__main__':
  A=load();t,o,h,l,c,qv,tb=A.T;d=2*tb-qv
  print('свечей 4Ч',len(A),ts(t[0]),'…',ts(t[-1]))
  e_ms=int(dt.datetime.strptime(END,'%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc).timestamp()*1000)
  w=np.where(t==e_ms)[0]
  if not len(w):print('ЖДЁМ ДАННЫЕ: свечи',END,'UTC ещё нет в архиве Binance — запуск закончен без результата');sys.exit(0)   # без «Run failed» на почту
  E=int(w[0]);T0=E-N+1
  tpl=nz(d[T0:E+1]);tpp=c[T0:E+1]/c[T0]
  print('СЛЕПОК (последние 24 свечи 4Ч до',ts(t[E]),'UTC):')
  for k in range(T0,E+1):print(' ',ts(t[k]),'цена',round(c[k]),'дельта $M',round(d[k]/1e6,1),'норм',round(float(d[k]/np.abs(d[T0:E+1]).mean()),2))
  print('что было после слепка:',json.dumps(outcome(E,o,h,l,c),ensure_ascii=False))
  cut=int(dt.datetime(2026,12,10,tzinfo=dt.timezone.utc).timestamp()*1000)
  cand=[]
  for i in range(N,len(c)-13):
    if t[i]>=cut:break
    w=nz(d[i-N+1:i+1]);cr=corr(w,tpl)
    if cr>=0.6:cand.append((cr,i,corr(c[i-N+1:i+1]/c[i-N+1],tpp)))
  cand.sort(reverse=True);pick=[]
  for cr,i,pc in cand:
    if all(abs(i-j)>=N for _,j,_ in pick):pick.append((cr,i,pc))
  M=[dict(outcome(i,o,h,l,c),когда=ts(t[i]),корр=round(cr,2),корр_цены=round(pc,2)) for cr,i,pc in pick]
  MB=[x for x in M if x['корр_цены']>=0.5]
  BASE=[outcome(i,o,h,l,c) for i in range(N,len(c)-13,6) if t[i]<cut]
  OUT={'слепок_конец':ts(t[E]),'слепок_дельта_норм':[round(float(x),2) for x in tpl],'после_слепка':outcome(E,o,h,l,c),
       'A_похожая_дельта':agg(M,'A: похожая дельта (корр ≥ 0,6)'),'B_дельта_и_цена':agg(MB,'Б: + похожий путь цены (≥ 0,5)'),
       'база_все_окна':agg(BASE,'база: все окна истории'),'топ_совпадения':M[:15]}
  for k in ('A_похожая_дельта','B_дельта_и_цена','база_все_окна'):print(json.dumps(OUT[k],ensure_ascii=False))
  print('ТОП-15 похожих:');[print(' ',json.dumps(x,ensure_ascii=False)) for x in M[:15]]
  # свечи окон для картинок: 24 свечи формации + 12 свечей после (что было дальше)
  def win(i):return [[ts(t[k]),round(float(o[k])),round(float(h[k])),round(float(l[k])),round(float(c[k])),round(float(d[k]/1e6),1)] for k in range(i-N-23,min(len(c),i+13))]   # 24 свечи до формации для контекста + 24 формации + 12 после
  OUT['окна']={'слепок':win(E)}
  for cr,i,pc in pick[:10]:OUT['окна'][ts(t[i])]=win(i)
  os.makedirs('data/research',exist_ok=True);json.dump(OUT,open('data/research/delta_template.json','w'),ensure_ascii=False,indent=1)
