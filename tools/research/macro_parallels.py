"""28.12.2026 · Параллели макро ↔ BTC (просьба Shinobi_Di). Расчёт — build/macpar.py (тот же, что у сайта); здесь только печать в data/research.
Запуск из корня репозитория: python3 tools/research/macro_parallels.py"""
import json,os,sys
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));sys.path.insert(0,R+'/build')
import macpar
P=macpar.build(json.load(open(R+'/build/data.json')),R)
os.makedirs(R+'/data/research',exist_ok=True)
json.dump({'from':P['from'],'upd':P['upd'],'st':P['st'],'now':P['w'][-1]},open(R+'/data/research/macro_parallels.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(P['st'],ensure_ascii=False))
