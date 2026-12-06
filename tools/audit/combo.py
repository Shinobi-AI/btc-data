exec(open('/home/claude/aud/cmp.py').read().split("mid=days.index")[0])
mid=days.index('2025-07-01')
E={k:eq(k) for k in ['C','D','E','F']}
def st_(e):
  pk=e[0];m=0
  for v in e:pk=max(pk,v);m=max(m,1-v/pk)
  return e[-1]/e[0]-1,m
for k in E:
  r,m=st_(E[k]);r1,m1=st_(E[k][:mid+1]);r2,m2=st_(E[k][mid:])
  print(k,f"{100*r:+.0f}% просадка {100*m:.0f}% · отношение {r/m:.1f} | половины {100*r1:+.0f}%/{100*m1:.0f}% · {100*r2:+.0f}%/{100*m2:.0f}%")
import itertools
for a,b in (('C','E'),('D','E'),('C','D')):
  e=[(x+y)/2 for x,y in zip(E[a],E[b])];r,m=st_(e);r1,m1=st_(e[:mid+1]);r2,m2=st_(e[mid:])
  print(f"{a}+{b} пополам: {100*r:+.0f}% просадка {100*m:.0f}% · отношение {r/m:.1f} | половины {100*r1:+.0f}%/{100*m1:.0f}% · {100*r2:+.0f}%/{100*m2:.0f}%")
import statistics
def corr(a,b):
  ra=[a[i]/a[i-1]-1 for i in range(1,len(a))];rb=[b[i]/b[i-1]-1 for i in range(1,len(b))]
  return statistics.correlation(ra,rb)
print('корреляция дневных изменений C~E',round(corr(E['C'],E['E']),2),'C~D',round(corr(E['C'],E['D']),2),'C~F',round(corr(E['C'],E['F']),2))
