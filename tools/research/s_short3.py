exec(open('/home/claude/hist/s_short.py').read().split("R={")[0])
s200p=[None if i<20 or s200[i] is None or s200[i-20] is None else s200[i]<s200[i-20] for i in range(n)]  # 200-дн. средняя падает
hi=lambda i,k:max(H[i-k:i]);lo=lambda i,k:min(L[i-k:i])
# «выдох» (как в карте): цена выше 20 дн. назад... берём простую форму: новый 20-дн. максимум закрытия, а MACD ниже, чем на прошлом максимуме — медвежья дивергенция
def vydoh(i):
  if i<60:return False
  if c[i]<max(c[i-20:i]):return False
  j=max(range(i-60,i-10),key=lambda k:c[k])
  return c[i]>c[j] and m[i]<m[j]
def bear(i):return s200[i] is not None and s50[i] is not None and c[i]<s200[i] and s50[i]<s200[i] and s200p[i]
V={}
# заранее заданные 6 вариантов (не подбираем дальше)
V['1 шорт в медвежьем тренде (цена и 50д ниже падающей 200д), выход >20д макс, стоп 10%']=lambda i,s,e:(1 if above(i,s) else (0 if (s==-1 and (c[i]>e*1.10 or c[i]>hi(i,20))) else (-1 if (s==-1 or bear(i)) else 0)))
V['2 то же, вход только на пробое 20д минимума']=lambda i,s,e:(1 if above(i,s) else (0 if (s==-1 and (c[i]>e*1.10 or c[i]>hi(i,20))) else (-1 if (s==-1 or (bear(i) and c[i]<lo(i,20))) else 0)))
V['3 то же, выход >10д макс']=lambda i,s,e:(1 if above(i,s) else (0 if (s==-1 and (c[i]>e*1.10 or c[i]>hi(i,10))) else (-1 if (s==-1 or (bear(i) and c[i]<lo(i,20))) else 0)))
V['4 медв. тренд + выход > 50д средней']=lambda i,s,e:(1 if above(i,s) else (0 if (s==-1 and (c[i]>e*1.10 or c[i]>s50[i])) else (-1 if (s==-1 or bear(i)) else 0)))
V['5 медв. тренд + MACD<0 и падает, выход MACD растёт 3 дня']=lambda i,s,e:(1 if above(i,s) else (0 if (s==-1 and (c[i]>e*1.10 or (m[i]>m[i-1]>m[i-2]>m[i-3]))) else (-1 if (s==-1 or (bear(i) and m[i]<0 and m[i]<m[i-3])) else 0)))
cnt={}
def V6(i,s,e):
  if above(i,s):return 1
  if s==-1:
    cnt['k']=cnt.get('k',0)+1
    return 0 if (cnt['k']>=7 or c[i]>e*1.10) else -1
  if vydoh(i) and c[i]<s200[i]*1.0 if s200[i] else False:cnt['k']=0;return -1
  return 0
V['6 «выдох» ниже 200д: шорт на 7 дней, стоп 10%']=V6
P=(('2015-06-01','2019-12-31'),('2020-01-01','2026-12-05'),('2015-06-01','2018-12-31'),('2019-01-01','2022-12-31'),('2023-01-01','2026-12-05'),('2015-06-01','2026-12-05'))
hold=lambda a,b:round(1000*c[max(i for i in range(n) if d[i]<=b)]/c[next(i for i in range(n) if d[i]>=a)])
print('(баланс, просадка%, сделок) · 2015–19 | 2020–26 | трети 15–18, 19–22, 23–26 | весь')
print('  держать:',[hold(a,b) for a,b in P])
base=[run(a,b,R0) for a,b in P] if False else None
R0=lambda i,s,e:1 if above(i,s) else 0
b=[run(a,b_,R0) for a,b_ in P];print(f'  {"0 лонг/кэш (сейчас)":62}',b)
for k,f in V.items():
  r=[run(a,b_,f) for a,b_ in P];win=sum(r[j][0]>b[j][0] for j in range(2,5))
  print(f'  {k:62}',r,f'лучше в третях {win}/3')
