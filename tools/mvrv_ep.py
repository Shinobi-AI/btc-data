exec(open('burry.py').read().split('# индикаторы')[0])
rp=[px[i]/mvrv[i] for i in range(n)]
eps=[];i=idx['2012-06-01']
while i<n:
  if mvrv[i]<1 and mvrv[i-1]>=1:
    j=i
    while j<n and not (mvrv[j]>=1 and all(mvrv[k]>=1 for k in range(j,min(n,j+14)))):j+=1
    seg=range(i,min(j,n));lo=min(seg,key=lambda k:px[k]);mm=min(mvrv[k] for k in seg)
    f=lambda k:(round((px[i+k]/px[i]-1)*100) if i+k<n else None)
    eps.append((days[i],round(px[i]),round(rp[i]),days[lo],round(px[lo]),round((px[lo]/px[i]-1)*100),round(mm,2),(j-i),f(90),f(180),f(365)));i=j
  i+=1
print('вход ниже реализ.цены | цена | реализ. | дно дата | дно | ещё вниз % | мин MVRV | дней ниже | 90д | 180д | 365д')
for e in eps:print(e)
