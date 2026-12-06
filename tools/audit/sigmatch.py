import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':400,'height':900})
    stub=open('/home/claude/stub/chart.js').read()
    async def h(r):
      u=r.request.url
      if 'cdnjs' in u and 'chart' in u.lower(): await r.fulfill(body=stub,content_type='application/javascript')
      elif u.startswith('file:'): await r.continue_()
      else: await r.abort()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.route('**/*',h);await pg.goto('file:///home/claude/btc/index.html');await pg.wait_for_timeout(1500)
    r=await pg.evaluate("""(()=>{const R=S.view['1d'],T=R.map(r=>r.t),N=R.length,ds=i=>new Date(R[i].t).toISOString().slice(0,10);
      const out={sel:JSON.stringify(ETFSEL['1d'])};
      const ef=etfSeries(T,N,'1d');let X=etfCross(ef,N,3);if(ef&&ef.g)X=X.filter(e=>e.dir<0||ef.g[e.i]);const EL=etfLongSet(R,X,'1d');
      const DV=divFind(R,macdOf(R.map(r=>r.c)).m,3).filter(d=>d.dir<0);
      const mC={};EL.L.filter(x=>!x.bl).forEach(x=>mC[ds(x.k)]='L');DV.forEach(d=>mC[ds(d.i)]=(mC[ds(d.i)]||'')+'S');
      const mE={};capShort(R).L.forEach(k=>mE[ds(k)]='S');capLong(R).L.forEach(k=>mE[ds(k)]=(mE[ds(k)]||'')+'L');
      const prev=d=>{const i=R.findIndex(r=>new Date(r.t).toISOString().slice(0,10)===d);return i>0?ds(i-1):null};
      for(const [acc,M] of [['C',mC],['E',mE]]){const tr=DATA.replay[acc].trades;let ok=0;const bad=[];tr.forEach(t=>{const s=prev(t.d);const want=t.dir>0?'L':'S';if(s&&(M[s]||'').includes(want))ok++;else bad.push(t.d+(t.dir>0?' L':' S'))});out[acc]=`сделок ${tr.length}, со стрелкой ${ok}; без стрелки: ${bad.join(', ')}`;}
      out.label=EL.name+' '+EL.pct+'% ('+EL.w+'/'+EL.n+')';return out;})()""")
    for k,v in r.items():print(k,'·',v)
    print(errs[:3]);await b.close()
asyncio.run(main())
