import asyncio,json
from playwright.async_api import async_playwright
JS=r"""
()=>{
const orig=forecastV2;let A=null;
forecastV2=function(mm,posTC,topsT,last,top){A={mm,posTC,topsT,last,top};return orig.apply(this,arguments);};
offlineViews();forecastV2=orig;
const {mm,posTC,topsT,last}=A;const n=mm.length;const EX=S.M.EX;
const dRef=(DAY.length&&DAY[DAY.length-1].t>=last.t)?DAY[DAY.length-1].t:last.t;
// оригинал
const F0=featMatrix(mm,posTC,TOPS_OLD.concat(topsT),dRef);const X0=F0.X,R0=F0.R,V0=F0.V;
// когда вершина стала ИЗВЕСТНА: первый месяц после неё с минимумом <= половины пика
const conf=EX.tops.map(tp=>{let k=mm.findIndex(m=>m.t>tp.t&&(m.l||m.c)<=tp.p*0.5);return {t:tp.t,p:tp.p,known:k>=0?addMonth(mm[k].t,1)-864e5:Infinity};});
const LWall=[];(DATA.pre||[]).forEach(([k,c])=>LWall.push({t:mkM(k),l:c}));mm.forEach(r=>{if(!LWall.some(q=>q.t===r.t))LWall.push({t:r.t,l:r.l||r.c});});LWall.sort((a,b)=>a.t-b.t);
const s19=mm.findIndex(m=>m.t>=Date.UTC(2019,0,1)),s24=mm.findIndex(m=>m.t>=Date.UTC(2024,0,1));
// честные сырые признаки: строка i считается тем, что известно в конце месяца i
const Rh=[];const fitCache={};
for(let i=0;i<n;i++){const te=i===n-1?dRef:addMonth(mm[i].t,1)-864e5;
  const known=conf.filter(c=>c.known<=te);
  let corr=null;
  if(i>=s19-24){const LW=LWall.filter(r=>r.t<addMonth(mm[i].t,1)); // закрытые месяцы до конца i
    const fl=qreg(LW.map(r=>L10(dOf(r.t+15*864e5))),LW.map(r=>L10(r.l)),0.02);
    if(known.length>=2){const tp=fitPts(known.map(c=>({t:c.t,p:c.p})));const d=dOf(te);corr=L10(mm[i].c/fl(d))/L10(tp(d)/fl(d));}}
  const row=R0[i].slice();row[0]=corr;
  // время от вершины: только вершины, которые уже подтверждены
  let lt=null;TOPS_OLD.concat(known.map(c=>c.t)).forEach(t=>{if(t<=te)lt=t;});row[3]=lt!=null?(te-lt)/864e5/30.44:null;
  Rh.push(row);}
function zAt(R,i){const X=[];for(let j=0;j<=i;j++)X.push(R[j].slice());
  for(let f=0;f<NF;f++){const a=[];for(let j=0;j<=i;j++)if(R[j][f]!=null)a.push(R[j][f]);if(!a.length)continue;const m=a.reduce((s,v)=>s+v,0)/a.length,sd=Math.sqrt(a.reduce((s,v)=>s+(v-m)**2,0)/a.length)||1;X.forEach(x=>{if(x[f]!=null)x[f]=(x[f]-m)/sd;});}return X;}
function bt(mode,from,kc,models){models=models||MODELS;const st={};HZ.forEach(h=>st[h]={n:0,loss:0,cov:0,dir:0});
  VOLS=V0;
  for(let i=Math.max(from,6);i<n-1;i++){
    const X=mode==='orig'?X0:mode==='z'?zAt(R0,i):zAt(Rh,i);
    const nears=models.map(m=>nearest(X,i,m.w));
    for(const h of HZ){if(i+h>n-2)continue;const p=predictAt(mm,nears,i,h);if(!p)continue;
      const lo=p.mid+kc*(p.lo-p.mid),hi=p.mid+kc*(p.hi-p.mid),y=Math.log(mm[i+h].c/mm[i].c),S_=st[h];
      const pin=(q,tau)=>{const e=y-q;return e>=0?tau*e:(tau-1)*e;};
      S_.n++;S_.loss+=pin(lo,.25)+pin(p.mid,.5)+pin(hi,.75);S_.cov+=(y>=lo&&y<=hi)?1:0;S_.dir+=(Math.sign(p.mid)===Math.sign(y))?1:0;}}
  HZ.forEach(h=>{const S_=st[h];if(S_.n){S_.loss=+(S_.loss/S_.n).toFixed(4);S_.cov=Math.round(S_.cov/S_.n*100);S_.dir=Math.round(S_.dir/S_.n*100);}});return st;}
// базовая линия: «наивный» прогноз — распределение всех прошлых h-месячных доходностей (без аналогов)
function naive(from){const st={};HZ.forEach(h=>st[h]={n:0,loss:0,cov:0,dir:0});
  for(let i=Math.max(from,6);i<n-1;i++)for(const h of HZ){if(i+h>n-2)continue;const r=[];for(let j=0;j+h<=i;j++)r.push(Math.log(mm[j+h].c/mm[j].c));if(r.length<10)continue;r.sort((a,b)=>a-b);const q=p=>r[Math.floor(p*(r.length-1))];
    const lo=q(.25),mid=q(.5),hi=q(.75),y=Math.log(mm[i+h].c/mm[i].c),S_=st[h];const pin=(qq,tau)=>{const e=y-qq;return e>=0?tau*e:(tau-1)*e;};
    S_.n++;S_.loss+=pin(lo,.25)+pin(mid,.5)+pin(hi,.75);S_.cov+=(y>=lo&&y<=hi)?1:0;S_.dir+=(Math.sign(mid)===Math.sign(y))?1:0;}
  HZ.forEach(h=>{const S_=st[h];if(S_.n){S_.loss=+(S_.loss/S_.n).toFixed(4);S_.cov=Math.round(S_.cov/S_.n*100);S_.dir=Math.round(S_.dir/S_.n*100);}});return st;}
const kcPage=S.M.FC.T.kc;
const eqw=[{n:'eq',w:[1,1,1,1,1,1,1,1]}];
const out={n,months:[monthKey(mm[0].t),monthKey(mm[n-1].t)],kcPage,conf:conf.map(c=>[monthKey(c.t),c.known===Infinity?'нет':new Date(c.known).toISOString().slice(0,7)])};
for(const [nm,from] of [['2019+',s19],['2024+',s24]]){
  out[nm]={orig_kcPage:bt('orig',from,kcPage),orig_kc1:bt('orig',from,1),z_kc1:bt('z',from,1),honest_kc1:bt('honest',from,1),honest_eqw:bt('honest',from,1,eqw),naive:naive(from)};}
// честная калибровка: kc подбираем на 2019–2023, проверяем на 2024+
let best=null;for(let kc=0.6;kc<=2.01;kc+=0.1){let e=0;const s=bt('honest',s19,kc);// только до s24: используем разницу
  }
// корреляция исправленных и исходных признаков (насколько сильно подглядывание меняло фичи)
out.diffCorr=[];for(let i=s19;i<n;i++){if(R0[i][0]!=null&&Rh[i][0]!=null)out.diffCorr.push([monthKey(mm[i].t),+R0[i][0].toFixed(2),+Rh[i][0].toFixed(2),R0[i][3]==null?null:+R0[i][3].toFixed(0),Rh[i][3]==null?null:+Rh[i][3].toFixed(0)]);}
out.diffCorr=out.diffCorr.filter((x,k)=>k%6==0);
return out;}
"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:300]))
    stub=open('/home/claude/stub/chart.js').read()
    async def h(r):
      u=r.request.url
      if 'cdnjs' in u and 'chart' in u.lower(): await r.fulfill(body=stub,content_type='application/javascript')
      elif u.startswith('file:'): await r.continue_()
      else: await r.abort()
    await pg.route('**/*',h);await pg.goto('file:///home/claude/btc-data/index.html');await pg.wait_for_timeout(2500)
    r=await pg.evaluate(JS);print(json.dumps(r,ensure_ascii=False,indent=0));print('ERR',errs)
asyncio.run(main())
