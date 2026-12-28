"""28.12.2026 · Параллели макро ↔ BTC (просьба Shinobi_Di). Расчёт — tools/research/macpar.py, баланс ФРС — tools/research/fedx.py.
С 28.12 (271) на сайте этого нет (откат «Макро» до 266), здесь — исследование. Запуск из корня репозитория: python3 tools/research/macro_parallels.py"""
import json,os,sys
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(os.path.dirname(H));sys.path.insert(0,H)
import fedx,macpar
D=json.load(open(R+'/build/data.json'));D['macro2']['fedx']=fedx.build(R)
P=macpar.build(D,R)
os.makedirs(R+'/data/research',exist_ok=True)
json.dump({'from':P['from'],'upd':P['upd'],'st':P['st'],'now':P['w'][-1]},open(R+'/data/research/macro_parallels.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(P['st']['ind']['E']['3м'],ensure_ascii=False))
