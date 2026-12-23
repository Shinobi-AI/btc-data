# 23.12: шапка-тории с веткой сакуры для каждой вкладки (генератор SVG; результат — строка для btc_cycle_map.html)
import math
def petal(cx,cy,ang,s):
    # лепесток сакуры с выемкой на конце, острием к центру цветка
    P=[(0,0),(-4.2,-3.2),(-5,-8.6),(-2.3,-11.4),(0,-9.9),(2.3,-11.4),(5,-8.6),(4.2,-3.2)]
    a=math.radians(ang);ca,sa=math.cos(a),math.sin(a)
    q=[(cx+s*(x*ca-y*sa),cy+s*(x*sa+y*ca)) for x,y in P]
    f=lambda p:f"{p[0]:.1f} {p[1]:.1f}"
    return (f"M{f(q[0])}C{f(q[1])} {f(q[2])} {f(q[3])}L{f(q[4])}L{f(q[5])}C{f(q[6])} {f(q[7])} {f(q[0])}Z")
def flower(cx,cy,s,rot=0,op=1):
    d=''.join(petal(cx,cy,rot+k*72,s) for k in range(5))
    st=''.join(f"<circle cx='{cx+2.2*s*math.cos(math.radians(rot+k*72+36)):.1f}' cy='{cy+2.2*s*math.sin(math.radians(rot+k*72+36)):.1f}' r='{0.55*s:.2f}' fill='#e7b04a'/>" for k in range(5))
    return f"<g opacity='{op}'><path d='{d}' fill='#f3c1cf' stroke='#d98aa0' stroke-width='.5'/><circle cx='{cx}' cy='{cy}' r='{1.3*s:.2f}' fill='#c4566f'/>{st}</g>"
def bud(cx,cy,s,ang):
    return f"<ellipse cx='{cx}' cy='{cy}' rx='{2.2*s:.1f}' ry='{3.4*s:.1f}' transform='rotate({ang} {cx} {cy})' fill='#e999ae'/>"
B=[]
# тории (мёдзин): чёрный верх касаги, красная касаги с поднятыми концами, симаки, табличка гаку, нуки, столбы
B.append("<path d='M2 7 Q200 19 398 7 L396 11.5 Q200 23 4 11.5Z' class='k0'/>")
B.append("<path d='M6 11 Q200 23 394 11 L389 19 Q200 30 11 19Z' class='k1'/>")
B.append("<path d='M34 22 Q200 30 366 22 L366 27 Q200 34 34 27Z' class='k2'/>")
B.append("<rect x='76' y='26' width='10' height='40' class='k3'/><rect x='314' y='26' width='10' height='40' class='k3'/>")
B.append("<rect x='76' y='26' width='2.5' height='40' class='k4'/><rect x='314' y='26' width='2.5' height='40' class='k4'/>")
B.append("<rect x='50' y='51' width='300' height='5.5' class='k2'/>")
B.append("<rect x='104' y='28' width='192' height='21' rx='1.5' fill='#15110d' stroke='#c9a45c' stroke-width='.9'/><rect x='106.5' y='30.5' width='187' height='16' fill='none' stroke='#c9a45c' stroke-opacity='.35' stroke-width='.6'/>")
# ветка сакуры в правом верхнем углу: заходит с края, ложится на конец касаги
br="M402 -2 C388 4 374 6 360 9 C350 11 342 15 334 22"
B.append(f"<path d='{br}' fill='none' stroke='#3a2620' stroke-width='2.4' stroke-linecap='round'/>")
B.append("<path d='M372 6 C368 13 366 18 362 23' fill='none' stroke='#3a2620' stroke-width='1.5' stroke-linecap='round'/>")
B.append("<path d='M352 12 C350 7 346 4 341 3' fill='none' stroke='#3a2620' stroke-width='1.3' stroke-linecap='round'/>")
B.append(flower(361,23.5,.62,10)); B.append(flower(341,3.5,.55,-20)); B.append(flower(380,4,.5,30,.95)); B.append(flower(333,23,.45,0,.9))
B.append(bud(368,13,.55,25)); B.append(bud(348,8,.5,-40)); B.append(bud(392,1,.45,60))
# маленькая веточка в левом углу — отклик, сдержанно
B.append("<path d='M-2 2 C8 4 16 3 24 0' fill='none' stroke='#3a2620' stroke-width='1.6' stroke-linecap='round'/>")
B.append(flower(18,4,.42,15,.9)); B.append(bud(8,3.5,.42,70))
svg=("<svg viewBox='0 -7 400 73' xmlns='http://www.w3.org/2000/svg' role='img' aria-hidden='true'>"+''.join(B)+
     "<text x='200' y='43' text-anchor='middle' font-family=\"Georgia,'Noto Serif','Times New Roman',serif\" font-size='12.5' letter-spacing='2.4' fill='#eadcc2' font-weight='700'>@T@</text></svg>")
open('/tmp/torii.svg','w').write(svg.replace('@T@','КАРТА ЦИКЛА <tspan fill=\'#c9a45c\' font-size=\'11\' letter-spacing=\'1\'>地図</tspan>'))
open('/tmp/torii_tpl.txt','w').write(svg)
print(len(svg))
