"""Разведка источников истории DXY/валют для гипотезы №18 (песочница): какие адреса отвечают с GitHub."""
import urllib.request,time
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36','Accept':'*/*'}
U=['https://datafeed.dukascopy.com/datafeed/EURUSD/2020/00/BID_candles_hour_1.bi5',
   'https://datafeed.dukascopy.com/datafeed/EURUSD/2020/00/01/BID_candles_min_1.bi5',
   'https://datafeed.dukascopy.com/datafeed/EURUSD/2020/BID_candles_day_1.bi5',
   'https://query2.finance.yahoo.com/v8/finance/chart/DX-Y.NYB?range=2y&interval=1h',
   'https://query1.finance.yahoo.com/v8/finance/chart/DX-Y.NYB?range=1mo&interval=1d',
   'https://stooq.com/q/d/l/?s=dx.f&i=d',
   'https://stooq.pl/q/d/l/?s=eurusd&i=60',
   'https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/eurusd/2020',
   'https://api.frankfurter.app/2020-01-01..2020-01-10?from=USD',
   'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXUSEU']
for u in U:
    time.sleep(3)
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30);b=r.read()
        print('OK',r.status,len(b),u,'|',b[:80])
    except Exception as e:print('НЕТ',u,'|',e)
