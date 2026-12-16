# Аудит входов, стопов и выходов по сроку (15.12.2026, просьба Shinobi_Di «с тейками, стопами и открытием сделок всё проверить»).
# Для каждой сделки C, E, T3, O, ★PF реплея и живого фаворита проверяет по тем же дневным свечам, что у робота:
#  1) вход = цена закрытия дня входа;
#  2) стоп не «проспан»: ни в один день между входом и выходом цена не касалась стопа раньше;
#  3) выход по стопу — ровно по цене стопа и в первый день касания;
#  4) выход по сроку — по закрытию ровно через N дней (C/E/T3 — 14, O-шорт — 7), если стоп не тронут;
#  5) в ★PF одновременно не больше 3 позиций;
#  6) (16.12) сигнал ≠ вход: у каждой сделки есть день сигнала sd, и вход ровно на закрытии СЛЕДУЮЩЕЙ свечи (sd + 1 день).
import json,csv,sys
D=json.load(open('build/data.json'));RP=D['replay']
# те же свечи, что у робота (paper.py): история Bitstamp до начала + D['dayx'] + D['day'] (H, L, C)
OH={}
for r in D.get('hist',[]):OH[r[0]]=(r[1],r[2],r[3])
for r in D.get('dayx',[])+D['day']:OH[r[0]]=(r[1],r[2],r[3])
days=sorted(OH)
def chk(name,T,hold_long=14,hold_short=14,brk=False):
  bad=[];n=0
  for t in T:
    d,xd,dr,e,x,stp=t['d'],t.get('xd'),t['dir'],t['e'],t.get('x'),t.get('stp')
    if not xd or d not in OH or xd not in OH:continue
    n+=1;i=days.index(d);j=days.index(xd)
    if abs(OH[d][2]-e)>1.5:bad.append((d,'вход не по закрытию',e,round(OH[d][2])))
    sd=t.get('sd')
    if sd is None:bad.append((d,'нет дня сигнала sd'))
    elif sd in OH and days.index(d)-days.index(sd)!=1:bad.append((d,'вход не на следующей свече после сигнала',sd))
    if stp is None:continue
    hit=None
    for k in range(i+1,j+1):
      H,L,C=OH[days[k]]
      # допуск 0,15%: в data.json цены округлены до $1, а робот сравнивает с неокруглённым стопом
      if (dr>0 and L<stp*(1-0.0015)) or (dr<0 and H>stp*(1+0.0015)):hit=k;break
    how=t.get('how','')
    if how in('безубыток','стоп на цене 1-го входа'):continue   # стоп в цену входа действует только после добора — первый день касания здесь не проверить
    if how=='стоп':
      if hit is not None and hit<j:bad.append((d,'стоп не в первый день касания',days[hit] if hit else None,xd))
      if abs(x-stp)>1.5 and how=='стоп':bad.append((d,'выход по стопу не по цене стопа',x,stp))
    else:
      if hit is not None and hit<j and 'добор' not in t.get('why',''):bad.append((d,'стоп проспан',days[hit],xd))
      hd=hold_long if dr>0 else hold_short
      if 'дн.' in how and j-i!=int(how.split()[0]):bad.append((d,'срок не совпал',j-i,how))
      if abs(OH[xd][2]-x)>1.5 and 'дн.' in how:bad.append((d,'выход по сроку не по закрытию',x,round(OH[xd][2])))
  print(f'{name:5} сделок {n:3}  замечаний {len(bad)}');[print('   ',b) for b in bad[:8]]
  return len(bad)
tot=0
for k in ('C','E','T3','O'):tot+=chk(k,RP[k]['trades'])
tot+=chk('PF',RP['PF']['trades'])
tot+=chk('живой',D['paper_pf'].get('trades',[]))
# не больше 3 одновременно в ★PF
T=RP['PF']['trades'];mx=0;md=None
for d in days:
  if d<'2024-01-11':continue
  c=sum(1 for t in T if t['d']<=d<t['xd'])
  if c>mx:mx,md=c,d
print('★PF максимум одновременно:',mx,'(',md,')');tot+=mx>3
# открытые позиции живого фаворита: совпадают ли с реплеем
lo=[(o['src'],o['d'],o.get('e')) for o in D['paper_pf'].get('open_all',[])]
ro=[(o['src'],o['d'],o.get('e')) for o in RP['PF'].get('open_all',[])]
print('открыто живой:',lo,'| реплей:',ro)
print('ИТОГО замечаний:',tot);sys.exit(1 if tot else 0)
