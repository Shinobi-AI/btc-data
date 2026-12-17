# Проверка: ловит ли правило «скрытый покупатель» v2 (с ритмом) сигнал спора 16–17.12.2026 на BTC 4Ч.
# В основном тесте последние 19 свечей пропускаются (нужно 18 свечей вперёд для итога сделки) — здесь только поиск сигнала.
import os,sys,json,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hidden_buyer import load,ts
A=load('BTCUSDT','4h');t,o,h,l,c,qv,tb=A.T;d=2*tb-qv;n=len(c);W=24
from numpy.lib.stride_tricks import sliding_window_view as sw
noise=np.full(n,np.nan);noise[W:]=np.median(sw(np.abs(d),W),1)[:n-W]
print('последняя свеча',ts(t[-1]))
for j in range(n-12,n):
  why=[];idx=np.arange(j-W,j)
  sp=np.array([k for k in idx if d[k]>2*noise[j] and d[k]>0 and d[k]>=d[k-2:k].max() and all(d[k]>=d[m] for m in (k+1,k+2) if m<j)],dtype=int)
  info={'свеча':ts(t[j]),'дельта':round(float(d[j]/1e6),1),'шум':round(float(noise[j]/1e6),1),'всплески':[(ts(t[k]),round(float(d[k]/1e6),1)) for k in sp]}
  ok=d[j]>2*noise[j]
  if not ok:why.append('дельта ≤ 2×шум')
  if len(sp)>=3:
    s3=np.sort(sp[np.argsort(d[sp])[-3:]]);v=d[s3];g1,g2=s3[1]-s3[0],s3[2]-s3[1]
    line=v[0]+(v[2]-v[0])*(j-s3[0])/(s3[2]-s3[0])
    info.update(три=[ts(t[k]) for k in s3],промежутки=[int(g1),int(g2)],наклонная=round(float(line/1e6),1))
    if not v[0]>v[1]>v[2]:why.append('высоты не снижаются')
    if min(g1,g2)<3 or min(g1,g2)/max(g1,g2)<0.6:why.append('нет ритма')
    if j-s3[2]>6:why.append('давно после 3-го всплеска')
    if not (d[j]>line and d[j]>v[2]):why.append('нет пробоя наклонной/последнего всплеска')
  else:why.append('всплесков < 3')
  info['СИГНАЛ']='ДА' if not why else 'нет: '+', '.join(why);print(json.dumps(info,ensure_ascii=False))
