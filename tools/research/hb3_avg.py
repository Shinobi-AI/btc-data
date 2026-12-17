# ГИПОТЕЗА 17.12.2026 (Kairos + Shinobi_Di): у «скрытого покупателя» важна его СРЕДНЯЯ ЦЕНА и ГЛУБИНА МИНУСА.
# Образец 16.12: средняя ≈ $45 760, перед пробоем цену загнали до $42 507 (−7,1% от средней), на пробое закрытие
# $44 038 (−3,8%); дальше цену вытащили к средней ($45 864 на 17.12 08:00 UTC).
#
# ПРАВИЛА ЗАПИСАНЫ ДО ЗАПУСКА, результат принимается любым:
#  • Формация и сделка — ровно как hidden_buyer2.py (v2 с ритмом, = build/prints.py): спот Binance BTC/ETH/SOL, 4Ч и 1Ч,
#    2020 … сейчас; вход — открытие следующей свечи, стоп — минимум 24 свечей −0,2%, цель 2R, срок 18 свечей, комиссия 0,11%.
#  • Средняя цена avg = (H+L+C)/3 трёх свечей-всплесков, взвешенная |дельтой| (как printsAvg / avg_price).
#  • pos = (закрытие свечи пробоя − avg) / avg, %. Условие 1: у сделок с pos < 0 (покупатель в минусе) средний R выше,
#    чем у pos ≥ 0. Засчитывается, только если в обеих группах ≥ 30 случаев и 95%-интервалы не перекрываются.
#  • Условие 2: цена касается avg в течение 18 свечей после входа чаще, чем случайный уровень на том же расстоянии и в ту же
#    сторону (база — все свечи того же рынка и ТФ, каждая 3-я, касание уровня close×(1+расстояние) за 18 свечей).
#    Засчитывается, если разница ≥ 10 п.п. и n ≥ 30.
#  • Условие 3 (глубина боли): depth = (avg − минимум цены от первого всплеска до пробоя) / avg, %. Печатаются распределение
#    (медиана, 25–75%) и R по корзинам depth < 3%, 3–6%, > 6%. Порог боли засчитывается, только если одна корзина
#    (n ≥ 30) лучше остальных с непересекающимися 95%-интервалами. Иначе — «порога не видно».
#  • Только покупатель (как в v2). Правила торговли не трогает — это исследование.
import os,sys,json,time,datetime as dt
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hidden_buyer import load,ts

W=24;FEE=0.0011

def cases(A):
  t,o,h,l,c,qv,tb=A.T;d=2*tb-qv;n=len(c)
  from numpy.lib.stride_tricks import sliding_window_view as sw
  noise=np.full(n,np.nan);noise[W:]=np.median(sw(np.abs(d),W),1)[:n-W]
  out=[];cool=-1
  for j in range(W+30,n-19):
    if j<cool or not np.isfinite(noise[j]) or d[j]<=2*noise[j]:continue
    idx=np.arange(j-W,j);sp=np.array([k for k in idx if d[k]>2*noise[j] and d[k]>0 and d[k]>=d[k-2:k].max() and all(d[k]>=d[m] for m in (k+1,k+2) if m<j)],dtype=int)
    if len(sp)<3:continue
    s3=np.sort(sp[np.argsort(d[sp])[-3:]]);v=d[s3]
    if not (v[0]>v[1]>v[2]):continue
    g1,g2=s3[1]-s3[0],s3[2]-s3[1]
    if min(g1,g2)<3 or min(g1,g2)/max(g1,g2)<0.6:continue
    if j-s3[2]>6:continue
    line=v[0]+(v[2]-v[0])*(j-s3[0])/(s3[2]-s3[0])
    if not (d[j]>line and d[j]>v[2]):continue
    e=o[j+1];stp=l[j-W+1:j+1].min()*0.998;R=e-stp
    if R<=0:continue
    tp=e+2*R;res=None
    for k in range(j+1,j+19):
      if l[k]<=stp:res=-1.0;break
      if h[k]>=tp:res=2.0;break
    if res is None:res=float((c[j+18]-e)/R)
    w=np.abs(d[s3]);avg=float((w*(h[s3]+l[s3]+c[s3])/3).sum()/w.sum())
    pos=(c[j]-avg)/avg*100
    depth=(avg-l[s3[0]:j+1].min())/avg*100
    fh,fl=h[j+1:j+19].max(),l[j+1:j+19].min()
    touch=bool(fh>=avg) if avg>=c[j] else bool(fl<=avg)
    out.append(dict(t=int(t[j]),r=round(res-FEE*e/R,3),avg=avg,pos=round(pos,2),depth=round(depth,2),touch=touch,dist=(avg-c[j])/c[j]))
    cool=j+12
  return out

def base_touch(A,dist):
  # доля свечей (каждая 3-я), где за 18 следующих свечей цена касается close×(1+dist)
  h,l,c=A[:,2],A[:,3],A[:,4];n=len(c);hit=0;m=0
  for j in range(60,n-19,3):
    lv=c[j]*(1+dist);m+=1
    if dist>=0: hit+=h[j+1:j+19].max()>=lv
    else: hit+=l[j+1:j+19].min()<=lv
  return hit/m if m else np.nan

def ci(r):
  r=np.array(r)
  if len(r)<2:return [None,None]
  g=np.random.default_rng(17);bs=[g.choice(r,len(r)).mean() for _ in range(2000)]
  return [round(float(np.percentile(bs,2.5)),3),round(float(np.percentile(bs,97.5)),3)]

def grp(C,lab):
  r=[x['r'] for x in C]
  return {'lab':lab,'n':len(r),'avgR':round(float(np.mean(r)),3) if r else None,'ci95':ci(r),'в_плюс':round(float(np.mean([x>0 for x in r])),2) if r else None,
          'касание_средней':round(float(np.mean([x['touch'] for x in C])),2) if C else None}

if __name__=='__main__':
  ALL=[];OUT={'по_рынкам':{},'образец':None}
  for sym in ('BTCUSDT','ETHUSDT','SOLUSDT'):
    for iv in ('4h','1h'):
      A=load(sym,iv);C=cases(A);print('==',sym,iv,len(A),'случаев',len(C))
      for x in C:x['base']=base_touch(A,x['dist'])   # база касания на том же рынке и расстоянии
      if sym=='BTCUSDT' and iv=='4h':
        s=[x for x in C if x['t']>=int(dt.datetime(2026,12,16,tzinfo=dt.timezone.utc).timestamp()*1000)]
        OUT['образец']=[{**{k:x[k] for k in ('r','pos','depth','touch')},'t':ts(x['t']),'avg':round(x['avg'])} for x in s];print('ОБРАЗЕЦ',OUT['образец'])
      OUT['по_рынкам'][f'{sym} {iv}']=grp(C,f'{sym} {iv}');ALL+=C
  below=[x for x in ALL if x['pos']<0];above=[x for x in ALL if x['pos']>=0]
  D=np.array([x['depth'] for x in ALL])
  B1=[x for x in ALL if x['depth']<3];B2=[x for x in ALL if 3<=x['depth']<=6];B3=[x for x in ALL if x['depth']>6]
  tr=float(np.mean([x['touch'] for x in ALL]));bt=float(np.nanmean([x['base'] for x in ALL]))
  OUT['всего']=grp(ALL,'все случаи')
  OUT['условие1']={'ниже_средней':grp(below,'pos<0'),'выше_средней':grp(above,'pos≥0')}
  OUT['условие2']={'касание_средней_за_18':round(tr,3),'база_тот_же_уровень':round(bt,3),'разница_пп':round((tr-bt)*100,1),'n':len(ALL)}
  OUT['условие3']={'глубина_медиана_%':round(float(np.median(D)),2),'глубина_25_75_%':[round(float(np.percentile(D,25)),2),round(float(np.percentile(D,75)),2)],
                   'корзины':[grp(B1,'<3%'),grp(B2,'3–6%'),grp(B3,'>6%')]}
  print(json.dumps({k:v for k,v in OUT.items() if k!='по_рынкам'},ensure_ascii=False,indent=1))
  os.makedirs('data/research',exist_ok=True);json.dump(OUT,open('data/research/hb3_avg.json','w'),ensure_ascii=False,indent=1)
