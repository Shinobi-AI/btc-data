# ПРОВЕРКА НА ЧУЖОМ ПОЛЕ: ETH (19.12.2026, просьба Shinobi_Di: «прогони на эфириуме у себя, в приложение не добавляй»).
# Сайт и робот BTC не трогаются: всё считается в отдельной песочнице /tmp/ethsb и пишется только в data/research/eth_port.json.
#
# ПРАВИЛА ЗАПИСАНЫ ДО ЗАПУСКА, результат принимается любым:
#  • Тот же код без единой правки: build/paper.py (сигналы C, E, T3, O и фаворит) и build/pf_engine.py (риск 1,5%, ≤3, стоп-кран,
#    комиссия, фандинг, проскальзывание 0,2%). Подменяются только ДАННЫЕ: цена, потоки ETF, фандинг, открытый интерес — эфириума.
#  • Данные: дневные свечи ETHUSDT спот Binance (data.binance.vision, с 08.2017); потоки ETH-ETF США — Farside (с 23.07.2024);
#    фандинг ETHUSDT Binance (сумма за день, с 2019); открытый интерес ETHUSDT Binance (метрики, с 12.2021).
#  • Окно — как у BTC: с 11.01.2024 по последний день. Сигналы на потоках ETF (C★ LONG, E★ SHORT) у ETH появляются
#    только после 23.07.2024 — у них меньше истории, это честно отмечается.
#  • Ответ: заработал ли фаворит C+E+T3+O на ETH; итог каждой системы; средний R сделки и 95% бутстрэп-интервал;
#    тот же тест случайных входов, что в random_bench (4000 повторов). «Работает на ETH» = средний R > 0 и интервал выше нуля.
#  • Оговорки: системы придуманы на BTC — это и есть смысл проверки. Фандинг у BTC берётся с OKX/Binance, у ETH — Binance.
import os,sys,json,csv,io,re,zipfile,shutil,subprocess,urllib.request,datetime as dt
import numpy as np
UA={'User-Agent':'Mozilla/5.0 (btc-data research; personal)'}
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))
SB='/tmp/ethsb'

def get(url,timeout=40,binary=False):
  for k in range(3):
    try:
      with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=timeout) as r:
        b=r.read();return b if binary else b.decode('utf-8','replace')
    except Exception as e:err=e
  raise err

def zcsv(url):
  z=zipfile.ZipFile(io.BytesIO(get(url,binary=True)));return [l.split(',') for l in z.read(z.namelist()[0]).decode().splitlines() if l]

def months(y,m):
  t=dt.date.today()
  while (y,m)<=(t.year,t.month):
    yield y,m;m+=1
    if m>12:y,m=y+1,1

def eth_daily():
  out={}
  for y,m in months(2017,8):
    try:
      for c in zcsv(f'https://data.binance.vision/data/spot/monthly/klines/ETHUSDT/1d/ETHUSDT-1d-{y}-{m:02d}.zip'):
        if not c[0].isdigit():continue
        t=int(c[0]);t=t//1000 if t>1e14 else t   # с 2025 архив спота в микросекундах
        d=dt.datetime.utcfromtimestamp(t/1000).strftime('%Y-%m-%d');out[d]=(float(c[2]),float(c[3]),float(c[4]))
    except Exception:pass
  # текущий месяц — дневные архивы
  d=dt.date.today().replace(day=1)
  while d<dt.date.today():
    try:
      for c in zcsv(f'https://data.binance.vision/data/spot/daily/klines/ETHUSDT/1d/ETHUSDT-1d-{d.isoformat()}.zip'):
        if c[0].isdigit():
          t=int(c[0]);t=t//1000 if t>1e14 else t
          out[dt.datetime.utcfromtimestamp(t/1000).strftime('%Y-%m-%d')]=(float(c[2]),float(c[3]),float(c[4]))
    except Exception:pass
    d+=dt.timedelta(days=1)
  return out

def eth_funding():
  fr={}
  for y,m in months(2019,11):
    try:
      for c in zcsv(f'https://data.binance.vision/data/futures/um/monthly/fundingRate/ETHUSDT/ETHUSDT-fundingRate-{y}-{m:02d}.zip'):
        if not c[0].isdigit():continue
        d=dt.datetime.utcfromtimestamp(int(c[0])/1000).strftime('%Y-%m-%d');fr[d]=fr.get(d,0)+float(c[2])
    except Exception:pass
  return fr

def eth_oi():
  oi={};d=dt.date(2021,12,1);t=dt.date.today()
  while d<t:
    try:
      L=zcsv(f'https://data.binance.vision/data/futures/um/daily/metrics/ETHUSDT/ETHUSDT-metrics-{d.isoformat()}.zip')[1:]
      if L:oi[d.isoformat()]=float(L[-1][2])
    except Exception:pass
    d+=dt.timedelta(days=1)
  return oi

def eth_etf():
  html=get('https://farside.co.uk/ethereum-etf-flow-all-data/');rows=[]
  for tr in re.findall(r'<tr[^>]*>(.*?)</tr>',html,re.S):
    cells=[re.sub(r'<[^>]+>','',c).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>',tr,re.S)]
    if len(cells)<4:continue
    try:d=dt.datetime.strptime(cells[0],'%d %b %Y').strftime('%Y-%m-%d')
    except ValueError:continue
    x=cells[-1].replace(',','').replace('(','-').replace(')','').strip()
    if re.fullmatch(r'-?\d+(\.\d+)?',x):rows.append([d,float(x)])
  if not rows:raise RuntimeError('таблица ETH-ETF не найдена')
  return sorted(rows)

def R_of(T):return [t['pnl']/(t['be']*t['risk']) for t in T if t.get('be') and t.get('risk')]
def ci(r,seed=5):
  if len(r)<3:return [None,None]
  g=np.random.default_rng(seed);b=[g.choice(r,len(r)).mean() for _ in range(4000)]
  return [round(float(np.percentile(b,2.5)),3),round(float(np.percentile(b,97.5)),3)]

def main():
  print('качаю ETH…')
  day=eth_daily();fr=eth_funding();oi=eth_oi();etf=eth_etf()
  print('свечей',len(day),'фандинг',len(fr),'ОИ',len(oi),'ETF',len(etf),etf[0][0] if etf else None,etf[-1][0] if etf else None)
  # песочница: копия build/ и шаблон data.json BTC, где подменены ТОЛЬКО ряды данных
  shutil.rmtree(SB,ignore_errors=True);shutil.copytree(os.path.join(ROOT,'build'),os.path.join(SB,'build'));os.makedirs(os.path.join(SB,'data'))
  D=json.load(open(os.path.join(ROOT,'build','data.json')))
  ds=sorted(d for d in day if d<dt.date.today().isoformat())
  cut=max(ds[-400],'2024-01-01')
  D['hist']=[[d,round(day[d][0],2),round(day[d][1],2),round(day[d][2],2)] for d in ds if d<'2024-01-01']
  D['dayx']=[[d,round(day[d][0],2),round(day[d][1],2),round(day[d][2],2)] for d in ds if '2024-01-01'<=d<cut]
  D['day']=[[d,round(day[d][0],2),round(day[d][1],2),round(day[d][2],2),0] for d in ds if d>=cut]
  D['etf']=etf;D['funding']=[[d,round(v,7)] for d,v in sorted(fr.items())]
  D['replay']={};D.pop('paper_pf',None)
  json.dump(D,open(os.path.join(SB,'build','data.json'),'w'),ensure_ascii=False)
  with open(os.path.join(SB,'data','binance_metrics_daily.csv'),'w',newline='') as f:
    w=csv.writer(f);w.writerow(['date','oi_btc','oi_usd','top_ls_accounts','top_ls_positions','all_ls_accounts','taker_buy_sell_ratio_avg'])
    for d in sorted(oi):w.writerow([d,oi[d],'','','','',''])
  # история для T3 — в формате файла, который paper.py читает для BTC (2 строки заголовка; дата во 2-й колонке; H, L, C — 5–7-я)
  with open(os.path.join(SB,'build','btc_bitstamp_daily_2014_2026.csv'),'w',newline='') as f:
    w=csv.writer(f);w.writerow(['ETH spot Binance']);w.writerow(['unix','date','symbol','open','high','low','close'])
    for d in ds:w.writerow(['',d+' 00:00:00','ETH/USDT','',day[d][0],day[d][1],day[d][2]])
  p=subprocess.run([sys.executable,'paper.py'],cwd=os.path.join(SB,'build'),capture_output=True,text=True)
  print(p.stdout[-3000:]);print(p.stderr[-3000:])
  E=json.load(open(os.path.join(SB,'build','data.json')))['replay']
  B=json.load(open(os.path.join(ROOT,'build','data.json')))['replay']
  out={'данные':{'свечей':len(day),'с':ds[0],'по':ds[-1],'ETF_с':etf[0][0],'ETF_по':etf[-1][0],'фандинг_дней':len(fr),'ОИ_дней':len(oi)},'системы':{}}
  for k,lab in (('PF','фаворит C+E+T3+O'),('CEc','C+E'),('Cc','C'),('Ec','E'),('T3c','T3'),('Oc','O')):
    if k not in E:out['системы'][lab]='не посчитано';continue
    r=R_of(E[k]['trades']);s=E[k].get('stats') or {}
    rb=R_of(B[k]['trades']) if k in B else []
    out['системы'][lab]={'ETH':{'сделок':len(r),'итог_$1000':E[k].get('bal'),'доходность':s.get('ret'),'годовых':s.get('cagr'),'просадка_день':s.get('dd_day'),
                                'R_ср':round(float(np.mean(r)),3) if r else None,'ci95':ci(r)},
                         'BTC_для_сравнения':{'сделок':len(rb),'итог_$1000':B[k].get('bal') if k in B else None,'R_ср':round(float(np.mean(rb)),3) if rb else None}}
    print(lab,out['системы'][lab])
  os.makedirs(os.path.join(ROOT,'data','research'),exist_ok=True)
  json.dump(out,open(os.path.join(ROOT,'data','research','eth_port.json'),'w'),ensure_ascii=False,indent=1)
  # сырые сделки ETH — отдельно, чтобы можно было разобрать и прогнать тест случайных входов здесь
  json.dump({k:E[k]['trades'] for k in ('PF','Cc','Ec','T3c','Oc') if k in E}|{'day':D['hist']+D['dayx']+[r[:4] for r in D['day']]},
            open(os.path.join(ROOT,'data','research','eth_port_trades.json'),'w'),ensure_ascii=False)

if __name__=='__main__':main()
