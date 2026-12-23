# 23.12.2026 (117): проверка японских рамок — уголки, ромбы и внутренняя линия не должны ложиться на содержимое окна,
# и рамка не должна стоять поверх собственной цветной рамки окна. Запуск: python3 tools/research/jp_overlap.py [url|file]
import asyncio, sys, json
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else 'file:///home/claude/btc-data/index.html'
JS = r"""()=>{const H=[...document.querySelectorAll('.card,.sig')].filter(e=>e.offsetParent&&!e.parentElement.closest('.card,.sig')).concat([...document.querySelectorAll('#heroWrap,#lvlMap')].filter(e=>e.offsetParent));
 const bad=[],own=[];
 for(const h of H){const r=h.getBoundingClientRect();if(r.width<40||r.height<30)continue;
  const Z=[[r.left-4,r.top-4,r.right+4,r.top-2],[r.left-4,r.bottom+2,r.right+4,r.bottom+4],[r.left-4,r.top-4,r.left-2,r.bottom+4],[r.right+2,r.top-4,r.right+4,r.bottom+4],
           [r.left+r.width/2-15,r.top-6,r.left+r.width/2+15,r.top]];
  const s=getComputedStyle(h);if(parseFloat(s.borderTopWidth)>0||parseFloat(s.borderLeftWidth)>1)own.push((h.id||h.className).toString().slice(0,40)+' рамка '+s.borderTopWidth+'/'+s.borderLeftWidth);
  for(const c of document.querySelectorAll('.pane *')){if(h.contains(c)||c.contains(h))continue;if(!c.offsetParent)continue;{const dz=c.closest('details:not([open])');if(dz&&!c.closest('summary'))continue;}   /* закрытый details не рисуется */
   let k=c.getBoundingClientRect();k={left:k.left,right:k.right,top:k.top,bottom:k.bottom};
   for(let a=c.parentElement;a&&a!==document.body;a=a.parentElement){const o=getComputedStyle(a);if(o.overflowX!=='visible'||o.overflowY!=='visible'){const q=a.getBoundingClientRect();k={left:Math.max(k.left,q.left),right:Math.min(k.right,q.right),top:Math.max(k.top,q.top),bottom:Math.min(k.bottom,q.bottom)}}}
   if(k.right-k.left<2||k.bottom-k.top<2)continue;   /* видимая часть: обрезаем по предкам со скрытым переполнением */
   const vis=c.matches('canvas,svg,img,button,input,select,textarea')||[...c.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());
   if(!vis)continue;
   for(const z of Z){if(k.left<z[2]&&k.right>z[0]&&k.top<z[3]&&k.bottom>z[1]){bad.push([(h.id||h.className).toString().slice(0,30),c.tagName,(c.textContent||'').trim().slice(0,30),Math.round(k.left-r.left),Math.round(k.top-r.top)]);break}}}}
 return {n:H.length,bad:bad.slice(0,40),nb:bad.length,own:[...new Set(own)]}}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 400, 'height': 900})
        await pg.goto(URL); await pg.wait_for_timeout(3000)
        tot = 0
        for t in ['map', 'mac', 'kai', 'sim', 'sig', 'news', 'rp', 'fc', 'how', 'w4']:
            await pg.evaluate(f"()=>{{try{{setTab('{t}')}}catch(e){{}}}}"); await pg.wait_for_timeout(700)
            r = await pg.evaluate(JS); tot += r['nb']
            print(t, 'окон', r['n'], 'наложений', r['nb'], '| свои рамки:', r['own'][:4])
            for x in r['bad'][:6]: print('   ', x)
        print('ИТОГО наложений:', tot); await b.close()
asyncio.run(main())
