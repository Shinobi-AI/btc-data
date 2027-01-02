"""02.01.2027: пороги рангов навыка Kairos — как часто их берёт чистое везение (история BTC с 2014, 3 прогноза в сутки, 2 500 прогонов).
Результат везения: 30/0 — 38%, 60/0,01 — 28%, 100/0,02 — 17%, 200/0,025 — 9%, 300/0,03 — 4%, 450/0,035 — 2%, 650/0,04 — 0,4%, 900/0,05 — 0%.
Запуск из корня репозитория."""
import csv,numpy as np
R=[r for r in csv.reader(open('data/btc_daily.csv')) if r and r[0][:2]=='20'];C=np.array([float(r[4]) for r in R]);lr=np.diff(np.log(C));print(R[0][0],R[-1][0],len(C))
L=[]
for i in range(len(lr)-1):
    for w in(0,1/3,2/3):
        q=np.sqrt((1-w)**2+w**2);L.append(((1-w)*lr[i]+w*lr[i+1])/q)      # выравниваем размах
L=np.array(L);o=np.where(L>=np.log(1.01),0,np.where(L<=np.log(.99),2,1));rng=np.random.default_rng(1);ns=[30,60,100,200,300,450,650,900];th=[0.0005,.01,.02,.025,.03,.035,.04,.05]
def sim(edge,N):
    M=900;out={n:np.zeros(N) for n in ns};pre=365*2*3
    for k in range(N):
        i0=rng.integers(pre,len(o)-M);oc=o[i0:i0+M];h=o[i0-pre:i0];b=np.array([(h==j).mean() for j in range(3)])
        x=np.zeros((M,7));z=rng.standard_normal((M,7));r=.93;x[0]=z[0]
        for t in range(1,M):x[t]=r*x[t-1]+np.sqrt(1-r*r)*z[t]
        v=np.where(x>.43,1,np.where(x<-.43,-1,0))
        if edge:v=np.where(rng.random((M,7))<edge,np.where(oc==0,1,np.where(oc==2,-1,0))[:,None],v)
        d=np.round(25*v.mean(1))/100;s=np.sign(d);a=np.abs(d);p=np.tile(b,(M,1));p[:,0]+=np.where(s>0,a,-a/2);p[:,2]+=np.where(s<0,a,-a/2);p[:,1]-=a/2;p[d==0]=b
        y=np.eye(3)[oc];bs=((p-y)**2).sum(1).cumsum();bb=((b-y)**2).sum(1).cumsum()
        for n in ns:out[n][k]=1-bs[n-1]/bb[n-1]
    return out
for e,N in((0,2500),(.2,400)):
    O=sim(e,N);print('умение',e,{n:(round(O[n].mean(),3),round(O[n].std(),3)) for n in ns});print('   взято %',{f'{n}/{t}':round(100*(O[n]>=t).mean(),1) for n,t in zip(ns,th)})
