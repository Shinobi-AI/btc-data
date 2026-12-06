src=open('stress_bt.py').read().split("V={}")[0]
src='\n'.join(l for l in src.split('\n') if not l.strip().startswith('print('))
exec(src)
def run2(a0,a1,delay):
  bal=1000.;peak=1000.;mdd=0;i=0;nt=0
  while i<n-2:
    if d[i]<a0 or d[i]>a1:i+=1;continue
    dr=tr(i)
    if dr==0 or (dr>0 and kn(i)) or nfp(i):i+=1;continue
    k=i+delay;e=c[k];mg=0.12*w(i,dr);nom=bal*mg*5;stp=e*(1-dr*0.05);ex=None;add=None
    for j in range(k+1,min(n,k+15)):
      if (dr>0 and L[j]<=stp) or (dr<0 and H[j]>=stp):ex=(j,stp);break
      if add is None and dr*(c[j]/e-1)>0.10:add=c[j];stp=e
    if ex is None:
      if k+14<n:ex=(k+14,c[k+14])
      else:break
    j,px=ex;pnl=nom*dr*(px/e-1)-nom*0.0011
    if add:pnl+=0.5*(nom*dr*(px/add-1)-nom*0.0011)
    bal+=pnl;nt+=1;peak=max(peak,bal);mdd=max(mdd,1-bal/peak);i=j+1
  return round(bal),nt,round(100*mdd)
for a0,a1 in (('2016-01-01','2019-12-31'),('2020-01-01','2026-12-31'),('2015-01-01','2026-12-31')):
  print(a0[:4],a1[:4],'вход на закрытии сигнала:',run2(a0,a1,0),' вход на следующем закрытии:',run2(a0,a1,1))
