import asyncio,json,math
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page()
    stub=open('/home/claude/stub/chart.js').read()
    async def h(r):
      u=r.request.url
      if 'cdnjs' in u and 'chart' in u.lower(): await r.fulfill(body=stub,content_type='application/javascript')
      elif u.startswith('file:'): await r.continue_()
      else: await r.abort()
    await pg.route('**/*',h);await pg.goto('file:///home/claude/btc-data/index.html');await pg.wait_for_timeout(2500)
    await pg.evaluate("setTab('rp')");await pg.wait_for_timeout(600)
    r=await pg.evaluate("""()=>{RP.acc='C';RP.L={};rpBuild();const a=rpEq('C',1,500),b=rpEq('E',1,500);
      return {days:RP.days.map(d=>d.d),c:a.eq,e:b.eq,pc:a.pos.map(x=>x?x.d:null),pe:b.pos.map(x=>x?x.d:null),
        TC:DATA.replay.C.trades,TE:DATA.replay.E.trades,btc:RP.days.map(d=>d.c)}}""")
  json.dump(r,open('/home/claude/research/ce_eq.json','w'))
asyncio.run(main())
