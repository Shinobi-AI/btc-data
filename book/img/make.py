"""Картинки книги «Кодекс Shinobi_Di» (SVG рисуются кодом, без чужих изображений). Запуск: python3 make.py"""
import math,os
D=os.path.dirname(os.path.abspath(__file__))
F="font-family='-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif'"
# ---------- обложка ----------
def cover():
    W,H=600,840
    blade="M184,-11 C350,-14 520,-24 646,-46 L628,-30 C500,-8 340,4 184,10 Z"
    hamon="M196,4 C230,0 250,6 280,1 C310,-3 330,3 360,-2 C390,-6 410,0 440,-6 C470,-11 490,-6 520,-12 C550,-17 575,-14 610,-26"
    wrap=''.join(f"<path d='M{x},-13 L{x+12},13 M{x+12},-13 L{x},13' stroke='#f7a600' stroke-width='1.6' opacity='.85'/>" for x in range(8,146,13))
    s=f"""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' role='img' aria-label='Обложка: Кодекс Shinobi_Di' {F}>
<defs>
<pattern id='cvCarbon' width='14' height='14' patternUnits='userSpaceOnUse'>
<rect width='14' height='14' fill='#121214'/><rect width='7' height='7' fill='#1b1b1e'/><rect x='7' y='7' width='7' height='7' fill='#1b1b1e'/>
<path d='M0,7 H7 M7,0 V7 M7,14 V7 M14,7 H7' stroke='#232327' stroke-width='.8'/></pattern>
<linearGradient id='cvBlade' x1='0' y1='-40' x2='0' y2='12' gradientUnits='userSpaceOnUse'><stop offset='0' stop-color='#f4f6f8'/><stop offset='.55' stop-color='#b9c0c9'/><stop offset='1' stop-color='#6f7782'/></linearGradient>
<radialGradient id='cvGlow' cx='.5' cy='.55' r='.6'><stop offset='0' stop-color='#f7a600' stop-opacity='.14'/><stop offset='1' stop-color='#f7a600' stop-opacity='0'/></radialGradient>
</defs>
<rect width='{W}' height='{H}' rx='18' fill='url(#cvCarbon)'/>
<rect width='{W}' height='{H}' rx='18' fill='url(#cvGlow)'/>
<rect x='14' y='14' width='{W-28}' height='{H-28}' rx='12' fill='none' stroke='#3a3a3c' stroke-width='1.2'/>
<text x='{W/2}' y='150' text-anchor='middle' fill='#f5f5f7' font-size='74' font-weight='800' letter-spacing='12'>КОДЕКС</text>
<text x='{W/2}' y='205' text-anchor='middle' fill='#f7a600' font-size='34' font-weight='700' letter-spacing='2'>Shinobi_Di</text>
<line x1='210' y1='232' x2='390' y2='232' stroke='#f7a600' stroke-width='1.5' opacity='.6'/>
<text x='{W/2}' y='265' text-anchor='middle' fill='#a1a1a6' font-size='19' letter-spacing='1'>Решения под давлением</text>
<g transform='translate(58,648) rotate(-30) scale(.86)'>
<rect x='-8' y='-15' width='10' height='30' rx='3' fill='#2b2b2e' stroke='#f7a600' stroke-width='1.2'/>
<rect x='0' y='-14' width='150' height='28' rx='8' fill='#18181a' stroke='#3a3a3c'/>{wrap}
<ellipse cx='160' cy='0' rx='10' ry='36' fill='#232326' stroke='#f7a600' stroke-width='2'/>
<rect x='170' y='-12' width='16' height='23' rx='2' fill='#c9932a'/>
<path d='{blade}' fill='url(#cvBlade)' stroke='#e9edf2' stroke-width='.8'/>
<path d='{hamon}' fill='none' stroke='#ffffff' stroke-width='1.3' opacity='.55'/>
<path d='M190,-9 C350,-12 520,-22 640,-43' fill='none' stroke='#ffffff' stroke-width='1' opacity='.35'/>
</g>
<g transform='translate(470,690)'><rect x='-34' y='-34' width='68' height='68' rx='8' fill='#b3261e' opacity='.92'/>
<rect x='-28' y='-28' width='56' height='56' rx='5' fill='none' stroke='#f5d0c5' stroke-width='1.5' opacity='.8'/>
<text x='0' y='15' text-anchor='middle' fill='#fff3ee' font-size='40' font-weight='700'>忍</text></g>
<text x='{W/2}' y='800' text-anchor='middle' fill='#6e6e73' font-size='14' letter-spacing='3'>КНИГА ПИШЕТСЯ · 2026</text>
</svg>"""
    open(os.path.join(D,'cover.svg'),'w').write(s)
# Палитра пергамента (книга на свитках, 20.12): чернила, приглушённые цвета, без тёмного фона
# 21.12: единый стиль картинок книги — «пергаментная карточка», как график сделки в главе 12 (Shinobi_Di: «очень красиво, нужно придерживаться»)
CARD=lambda W,H:f"<rect width='{W}' height='{H}' rx='10' fill='#f3e6cc' fill-opacity='.55' stroke='#a8835a' stroke-opacity='.6'/>"
INK,MUT,GRID='#3b2414','#7a6248','#cdb894';GR,RD,BL,GD='#2f6b3a','#8b1a12','#2c4f7c','#9a5f0e'
def cycle():
    N=[('Кунг-фу','читает структуру MACD',BL,20,20),('Кюдо','вход по дельта-объёмам',GR,210,20),
       ('Катана','ведёт открытую позицию',RD,210,160),('Zanshin','наблюдение без действия',MUT,20,160)]
    W,H,bw,bh=400,292,170,92
    s=[f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' role='img' aria-label='Цикл системы' font-family='Georgia,Times New Roman,serif'>"+CARD(W,H),
       f"<defs><marker id='cyA' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='6' markerHeight='6' orient='auto'><path d='M0,0 L10,5 L0,10 z' fill='{MUT}'/></marker></defs>"]
    for t,a,c,x,y in N:
        s.append(f"<rect x='{x}' y='{y}' width='{bw}' height='{bh}' rx='12' fill='#fff6e0' fill-opacity='.45' stroke='{c}' stroke-width='2'/>")
        s.append(f"<text x='{x+bw/2}' y='{y+38}' text-anchor='middle' fill='{c}' font-size='22' font-weight='700'>{t}</text>")
        w=a.split(' ');s.append(f"<text x='{x+bw/2}' y='{y+62}' text-anchor='middle' fill='{INK}' font-size='14'>{' '.join(w[:2])}</text>")
        s.append(f"<text x='{x+bw/2}' y='{y+80}' text-anchor='middle' fill='{INK}' font-size='14'>{' '.join(w[2:])}</text>")
    A=f"stroke='{MUT}' stroke-width='2' marker-end='url(#cyA)'"
    s+= [f"<line x1='192' y1='66' x2='207' y2='66' {A}/>",f"<line x1='295' y1='114' x2='295' y2='157' {A}/>",
         f"<line x1='208' y1='206' x2='193' y2='206' {A}/>",f"<line x1='105' y1='158' x2='105' y2='115' {A} stroke-dasharray='5 4'/>",
         f"<text x='{W/2}' y='{H-6}' text-anchor='middle' fill='{MUT}' font-size='13' font-style='italic'>структура снова видна — цикл повторяется</text></svg>"]
    open(os.path.join(D,'cycle.svg'),'w').write(''.join(s))
def katana():
    W,H=480,410;X0,X1=46,466
    Y=lambda p:110+(100-p)*34
    sx=lambda x:X0+(x-70)*(X1-X0)/620
    path=[(70,100),(140,99.2),(190,99.6),(250,97.4),(300,96.2),(335,95.0),(370,95.6),(410,94.0),(450,95.1),(500,96.4),(545,96.0),(600,97.9),(650,99.4),(690,100.3)]
    pts=' '.join(f'{sx(x):.1f},{Y(p):.1f}' for x,p in path)
    s=[f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' role='img' aria-label='Манёвр Катаны на примере' font-family='Georgia,Times New Roman,serif'>"+CARD(W,H)]
    for p in (100,98,96,94,92):
        s.append(f"<text x='{X0-8}' y='{Y(p)+5:.1f}' text-anchor='end' fill='{MUT}' font-size='13'>{p}</text><line x1='{X0}' y1='{Y(p):.1f}' x2='{X1}' y2='{Y(p):.1f}' stroke='{GRID}' stroke-width='.8'/>")
    s.append(f"<line x1='{X0}' y1='{Y(100)}' x2='{X1}' y2='{Y(100)}' stroke='{MUT}' stroke-width='1.5' stroke-dasharray='7 5'/>")
    s.append(f"<text x='300' y='{Y(100)-9}' text-anchor='middle' fill='{MUT}' font-size='15'>средняя до — 100</text>")
    m=sx(335)
    s.append(f"<line x1='{m:.1f}' y1='{Y(96.67):.1f}' x2='{X1}' y2='{Y(96.67):.1f}' stroke='{GD}' stroke-width='2.2' stroke-dasharray='7 5'/>")
    s.append(f"<text x='{X1}' y='{Y(96.67)-9:.1f}' text-anchor='end' fill='{GD}' font-size='15' font-weight='700'>средняя после — 96,67</text>")
    s.append(f"<line x1='{X0}' y1='{Y(92)}' x2='{X1}' y2='{Y(92)}' stroke='{RD}' stroke-width='2.2'/>")
    s.append(f"<text x='{X1}' y='{Y(92)-9}' text-anchor='end' fill='{RD}' font-size='15' font-weight='700'>стоп 92 — не двигается</text>")
    s.append(f"<polyline points='{pts}' fill='none' stroke='{INK}' stroke-width='2.6' stroke-linejoin='round'/>")
    s.append(f"<circle cx='{X0}' cy='{Y(100)}' r='7' fill='{GR}'/><text x='{X0-4}' y='{Y(100)-18}' fill='{GR}' font-size='15' font-weight='700'>вход: 1 объём по 100</text>")
    s.append(f"<circle cx='{m:.1f}' cy='{Y(95)}' r='9' fill='{GD}'/><text x='{m-14:.1f}' y='{Y(95)+6}' text-anchor='end' fill='{GD}' font-size='15' font-weight='700'>⚔ манёвр по 95</text>")
    s.append(f"<text x='{m-14:.1f}' y='{Y(95)+26}' text-anchor='end' fill='{INK}' font-size='14'>+2 объёма, сразу закрыть</text>")
    d=sx(410)
    s.append(f"<circle cx='{d:.1f}' cy='{Y(94)}' r='7' fill='{BL}'/><text x='{d+12:.1f}' y='{Y(94)+30}' fill='{BL}' font-size='14'>2-я часть по 94</text>")
    s.append(f"<circle cx='{X1}' cy='{Y(100.3):.1f}' r='7' fill='{GR}'/><text x='{X1-4}' y='{Y(100.3)+30:.1f}' text-anchor='end' fill='{GR}' font-size='14' font-weight='700'>к 100: +3 вместо 0</text>")
    s.append("</svg>");open(os.path.join(D,'katana.svg'),'w').write(''.join(s))
def averaging():
    """Шпаргалка средней цены (по картинке Shinobi_Di): 100 — первый вход, 0 — цена второй части; лонг: средняя = 100/(1+v), шорт — зеркально"""
    W,H=480,400;X0,X1,Y0,Y1=58,462,30,330
    px=lambda v:X0+v/10*(X1-X0);py=lambda p:Y1-p/100*(Y1-Y0)
    s=[f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' role='img' aria-label='Шпаргалка средней цены входа' font-family='Georgia,Times New Roman,serif'>"+CARD(W,H)]
    for v in range(0,11):s.append(f"<line x1='{px(v):.1f}' y1='{Y0}' x2='{px(v):.1f}' y2='{Y1}' stroke='{GRID}' stroke-width='.7'/><text x='{px(v):.1f}' y='{Y1+18}' text-anchor='middle' fill='{MUT}' font-size='12'>×{v}</text>")
    for p in range(0,101,25):s.append(f"<line x1='{X0}' y1='{py(p):.1f}' x2='{X1}' y2='{py(p):.1f}' stroke='{GRID}' stroke-width='.7'/><text x='{X0-8}' y='{py(p)+4:.1f}' text-anchor='end' fill='{MUT}' font-size='12'>{p}</text>")
    L=' '.join(f'{px(v):.1f},{py(100/(1+v)):.1f}' for v in [i/20 for i in range(201)])
    S=' '.join(f'{px(v):.1f},{py(100*v/(1+v)):.1f}' for v in [i/20 for i in range(201)])
    s.append(f"<polyline points='{L}' fill='none' stroke='{GR}' stroke-width='3'/><polyline points='{S}' fill='none' stroke='{RD}' stroke-width='3'/>")
    for v,lab in ((1,'½ пути'),(2,'⅔'),(3,'¾'),(9,'90%')):
        s.append(f"<circle cx='{px(v):.1f}' cy='{py(100/(1+v)):.1f}' r='4.5' fill='{GR}'/><text x='{px(v)+7:.1f}' y='{py(100/(1+v))+17:.1f}' fill='{GR}' font-size='13' font-weight='700'>{lab}</text>")
    s.append(f"<text x='{px(5.3):.1f}' y='{py(25):.1f}' fill='{GR}' font-size='14' font-weight='700'>лонг: средняя идёт вниз</text>")
    s.append(f"<text x='{px(5.3):.1f}' y='{py(94):.1f}' fill='{RD}' font-size='14' font-weight='700'>шорт: средняя идёт вверх</text>")
    s.append(f"<text x='{(X0+X1)/2}' y='{H-12}' text-anchor='middle' fill='{INK}' font-size='13'>объём второй части (во сколько раз больше первой)</text>")
    s.append(f"<text x='14' y='{(Y0+Y1)/2}' text-anchor='middle' fill='{INK}' font-size='13' transform='rotate(-90 14 {(Y0+Y1)/2})'>средняя: 100 — вход, 0 — цена второй части</text>")
    s.append("</svg>");open(os.path.join(D,'averaging.svg'),'w').write(''.join(s))
cover();cycle();katana();averaging();print('ok',os.listdir(D))
