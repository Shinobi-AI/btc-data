"""Гипотеза №18, дополнение (записано до прогона 20.12 19:34, коммит 3198fa3): на 1Д фигура редкая (n=1 за 12 лет),
поэтому главный замер — BTC 4Ч с 08.2017 (полная история Binance спот), правило macd_wedge.py без изменений,
горизонт главный — 42 свечи (7 дней). Справочно — 1Ч.
Нужен интернет (data-api.binance.vision) → запуск через research.yml. История сохраняется в data/research/."""
import os,sys,json,csv,time,urllib.request
sys.path.insert(0,os.path.dirname(__file__))
from macd_wedge import run,ROOT

def fetch(interval,path):
    if os.path.exists(path):
        R=list(csv.reader(open(path)))[1:];return [r[0] for r in R],[float(r[1]) for r in R]
    out=[];start=1502928000000   # 17.08.2017 — начало BTCUSDT на Binance
    while True:
        url=f'https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit=1000&startTime={start}'
        for k in range(5):
            try:js=json.load(urllib.request.urlopen(url,timeout=30));break
            except Exception as e:print('повтор',e);time.sleep(3)
        else:raise SystemExit('Binance не ответил')
        if not js:break
        out+=js;start=js[-1][0]+1
        if len(js)<1000:break
    now=time.time()*1000
    out=[k for k in out if k[6]<now]          # только закрытые свечи
    T=[time.strftime('%Y-%m-%dT%H',time.gmtime(k[0]/1000)) for k in out];C=[float(k[4]) for k in out]
    with open(path,'w',newline='') as f:
        w=csv.writer(f);w.writerow(['time_utc','close']);w.writerows(zip(T,C))
    return T,C

R={}
T,C=fetch('4h',ROOT+'/data/research/btc_4h_full.csv')
R['btc_4h_full']=run('BTC 4Ч Binance, вся история',T,C,(6,18,42))
T,C=fetch('1h',ROOT+'/data/research/btc_1h_full.csv')
R['btc_1h_full']=run('BTC 1Ч Binance, вся история — справочно',T,C,(24,72,168))
json.dump(R,open(ROOT+'/data/research/macd_wedge_4h.json','w'),ensure_ascii=False,indent=1)
