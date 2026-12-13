import asyncio,json
from playwright.async_api import async_playwright
JS=r"""
()=>{const orig=forecastV2;let A=null;
forecastV2=function(...a){A=a;return orig.apply(this,a);};offlineViews();forecastV2=orig;
const [mm,posTC,topsT,last,top,topsP,LW]=A;const n=mm.length;
const dRef=(DAY.length&&DAY[DAY.length-1].t>=last.t)?DAY[DAY.length-1].t:last.t;
const {R}=featMatrix(mm,posTC,TOPS_OLD.concat(topsT),dRef);const Rh=honestRows(mm,R,dRef,topsP,LW);
const s19=mm.findIndex(m=>m.t>=Date.UTC(2019,0,1)),s24=mm.findIndex(m=>m.t>=Date.UTC(2024,0,1));
const f=st=>Object.fromEntries(HZ.map(h=>[h,[st[h].n,+st[h].loss.toFixed(3),Math.round(st[h].dir*100)]]));
const out={naive19:f(naiveBT(mm,s19)),naive24:f(naiveBT(mm,s24)),single:{},ens:{}};
FEAT.forEach((nm,k)=>{const w=FEAT.map((_,j)=>j===k?1:0);out.single[nm]={a:f(backtest(mm,Rh,[{w}],s19,n,1)),o:f(backtest(mm,Rh,[{w}],s24,n,1))};});
out.single['время цикла (вершина+халвинг)']={a:f(backtest(mm,Rh,[{w:[0,0,0,1,0,0,1,0]}],s19,n,1)),o:f(backtest(mm,Rh,[{w:[0,0,0,1,0,0,1,0]}],s24,n,1))};
out.single['время цикла + дельта 1м']={a:f(backtest(mm,Rh,[{w:[0,0,0,1,0,0,1,1]}],s19,n,1)),o:f(backtest(mm,Rh,[{w:[0,0,0,1,0,0,1,1]}],s24,n,1))};
out.ens.v5={a:f(backtest(mm,Rh,MODELS,s19,n,1)),o:f(backtest(mm,Rh,MODELS,s24,n,1))};
// честная калибровка: подбор 2019–2023, проверка 2024+
const cTrain=calib(mm,Rh,MODELS,s19,s24),cAll=calib(mm,Rh,MODELS,s19,n);
const cov=kc=>{const st=backtest(mm,Rh,MODELS,s24,n,kc);return HZ.map(h=>Math.round(st[h].cov*100));};
out.calib={kcTrain:cTrain.kc,kcAll:cAll.kc,cov24_kcTrain:cov(cTrain.kc),cov24_kc1:cov(1),cov24_kcAll:cov(cAll.kc)};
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
    r=await pg.evaluate(JS)
    print('naive 2019+',r['naive19'],'| 2024+',r['naive24'])
    for k,v in list(r['single'].items())+[('ENS v5',r['ens']['v5'])]: print(f"{k:32}",'2019+',v['a'],'| 2024+',v['o'])
    print(r['calib']);print('ERR',errs)
asyncio.run(main())
