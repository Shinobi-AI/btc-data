# ГИПОТЕЗА Shinobi_Di «СЛОВА И ДЕЛА» (18.12.2026)
# «Слушайте, что говорят, но важнее смотрите, что при этом делают» (по Мф 23:3). Новости и настроение — слова,
# деньги (дельта спота, потоки ETF) — дела. Когда слова и дела расходятся — верить делам.
#
# ПРАВИЛА ЗАПИСАНЫ ДО ЗАПУСКА, результат принимается любым:
#  • СЛОВА: индекс страха и жадности (alternative.me, дневной, с 2018). Оговорка: он наполовину собран из цены
#    (волатильность 25%, импульс/объём 25%), остальное — соцсети, доминация, поисковые запросы. Другого бесплатного
#    архива «слов» за годы нет; наши проверенные новости ведутся только с 12.2026 — их проверим журналом позже.
#    Слова «бычьи» — индекс ≥ 60, «медвежьи» — ≤ 40, между — нейтральные.
#  • ДЕЛА-1: дельта спота Binance BTCUSDT, дневная (2 × покупки по рынку − объём), сумма за 7 дней,
#    нормированная на медиану |суммы| за 180 дней до неё (без заглядывания). «Покупают» > +0,5, «продают» < −0,5.
#  • ДЕЛА-2: потоки ETF (Farside) — сумма за 5 торговых дней строго до дня d; «приток» > 0, «отток» < 0 (с 2024-01).
#  • ИТОГ: доходность BTC через 7 и 30 дней (закрытие к закрытию, спот Binance).
#  • ГРУППЫ: «слова за, дела против» (бычьи слова + продают/отток), «слова против, дела за» (медвежьи + покупают/приток),
#    «согласны вверх», «согласны вниз», база — все дни.
#  • ГИПОТЕЗА ПОДТВЕРЖДЕНА, если в ОБОИХ расхождениях цена идёт за делами: у «слова за, дела против» средняя
#    доходность НИЖЕ базы, у «слова против, дела за» — ВЫШЕ, и 95%-интервал разницы с базой не задевает ноль.
#    Интервал — блочный бутстрэп (блоки 30 дней, 4000 повторов), потому что соседние дни почти одинаковы.
#    Нужно ≥ 60 дней в группе и ≥ 5 отдельных эпизодов (разрыв между эпизодами ≥ 10 дней). Иначе — «мало данных».
#  • Проверяется и обратное: вдруг цена идёт за словами.
import os,sys,json,csv,urllib.request,datetime as dt,bisect
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hidden_buyer import load

def fng():
  for k in range(3):
    try:
      js=json.load(urllib.request.urlopen('https://api.alternative.me/fng/?limit=0&format=json',timeout=30))
      return {dt.datetime.utcfromtimestamp(int(x['timestamp'])).strftime('%Y-%m-%d'):int(x['value']) for x in js['data']}
    except Exception as e:print('fng повтор',e)
  return {}

def etf():
  F={}
  for r in csv.DictReader(open('data/etf_flows_farside.csv')):
    try:
      v=float(r['Total'])
      if v!=0.0:F[r['date']]=v
    except:pass
  return F

def episodes(days):
  ds=sorted(days);n=0;prev=None
  for d in ds:
    t=dt.date.fromisoformat(d)
    if prev is None or (t-prev).days>10:n+=1
    prev=t
  return n

def block_diff(idx,r,base_mean,B=4000,L=30,seed=7):
  # блочный бутстрэп средней группы (индексы дней группы, блоками по L подряд идущих дней группы)
  g=np.random.default_rng(seed);x=np.array([r[i] for i in idx]);n=len(x)
  if n<L:return [None,None]
  nb=int(np.ceil(n/L));st=np.arange(0,n-L+1);m=[]
  for _ in range(B):
    s=g.choice(st,nb);m.append(np.concatenate([x[k:k+L] for k in s])[:n].mean()-base_mean)
  return [round(float(np.percentile(m,2.5))*100,2),round(float(np.percentile(m,97.5))*100,2)]

def run():
  A=load('BTCUSDT','1d');t,o,h,l,c,qv,tb=A.T
  dates=[dt.datetime.utcfromtimestamp(x/1000).strftime('%Y-%m-%d') for x in t]
  d=2*tb-qv;n=len(c)
  s7=np.array([d[max(0,i-6):i+1].sum() for i in range(n)])
  z=np.full(n,np.nan)
  for i in range(186,n):
    med=np.median(np.abs(s7[i-180:i]))
    if med>0:z[i]=s7[i]/med
  FG=fng();F=etf();fd=sorted(F)
  def etf5(day):
    i=bisect.bisect_left(fd,day);xs=[F[x] for x in fd[max(0,i-5):i]]
    return sum(xs) if len(xs)==5 and fd[i-1]>=( dt.date.fromisoformat(day)-dt.timedelta(days=10)).isoformat() else None
  OUT={'fng_days':len(FG),'binance_days':n,'from':dates[0],'to':dates[-1]}
  for H in (7,30):
    fwd={i:c[i+H]/c[i]-1 for i in range(n-H)}
    for deeds in ('delta','etf'):
      rows=[]
      for i in range(n-H):
        w=FG.get(dates[i])
        if w is None or not np.isfinite(z[i]):continue
        W=1 if w>=60 else (-1 if w<=40 else 0)
        if deeds=='delta':X=1 if z[i]>0.5 else (-1 if z[i]<-0.5 else 0)
        else:
          e=etf5(dates[i])
          if e is None:continue
          X=1 if e>0 else -1
        rows.append((i,W,X))
      if not rows:OUT[f'{deeds}_{H}d']='нет данных';continue
      base=float(np.mean([fwd[i] for i,_,_ in rows]))
      def G(lab,f):
        idx=[i for i,W,X in rows if f(W,X)];
        if not idx:return {'lab':lab,'n':0}
        m=float(np.mean([fwd[i] for i in idx]))
        return {'lab':lab,'n':len(idx),'эпизодов':episodes([dates[i] for i in idx]),'ср_%':round(m*100,2),
                'разница_с_базой_%':round((m-base)*100,2),'ci95_разницы_%':block_diff(idx,fwd,base),'доля_роста':round(float(np.mean([fwd[i]>0 for i in idx])),2)}
      R={'база':{'n':len(rows),'ср_%':round(base*100,2),'доля_роста':round(float(np.mean([fwd[i]>0 for i,_,_ in rows])),2)},
         'слова_за_дела_против':G('слова за, дела против',lambda W,X:W==1 and X==-1),
         'слова_против_дела_за':G('слова против, дела за',lambda W,X:W==-1 and X==1),
         'согласны_вверх':G('согласны вверх',lambda W,X:W==1 and X==1),
         'согласны_вниз':G('согласны вниз',lambda W,X:W==-1 and X==-1)}
      def ok(g,sign):
        ci=g.get('ci95_разницы_%') or [None,None]
        return g.get('n',0)>=60 and g.get('эпизодов',0)>=5 and ci[0] is not None and ((ci[0]>0) if sign>0 else (ci[1]<0))
      a,b=R['слова_за_дела_против'],R['слова_против_дела_за']
      R['вердикт']=('ДЕЛА ВАЖНЕЕ СЛОВ — подтверждено' if ok(a,-1) and ok(b,1) else
                    'СЛОВА ВАЖНЕЕ ДЕЛ — обратное подтверждено' if ok(a,1) and ok(b,-1) else
                    'не подтверждено (интервалы задевают ноль или мало данных)')
      OUT[f'{deeds}_{H}d']=R
      print('==',deeds,H,'дней ==');print(json.dumps(R,ensure_ascii=False,indent=1))
  os.makedirs('data/research',exist_ok=True);json.dump(OUT,open('data/research/words_deeds.json','w'),ensure_ascii=False,indent=1)

if __name__=='__main__':run()
