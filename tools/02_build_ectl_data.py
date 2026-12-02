# modules.json/names.json → ships.json, gears.json (ECTL 데이터 정리)
# ⚠ 아래 m["429259"] 같은 모듈 번호는 ECTL 재빌드 시 바뀜
import json
m=json.load(open('modules.json'));n=json.load(open('names.json'))
def byname(pred):
    d={}
    for k,v in m.items():
        if pred(v):
            for nm in n.get(k,[]): d[nm[:-5]]=v
    return d
info=byname(lambda v:isinstance(v,dict) and 'reviews' in v)
ship=byname(lambda v:isinstance(v,dict) and 'Eq1Type' in v)
eq=byname(lambda v:isinstance(v,dict) and 'Stars' in v and 'Eq1Type' not in v)
tiers=m['429259']; tiernames=m['807836']
gm=m['277211']; hulls={}
for k in ['750819','471599','767469','256524','618751','412125','208953']: hulls.update(m[k])
slots=m['501859']; aug=m['551196']
typemap={"DD":"Destroyer","DDG":"Guided-missile Destroyer","CL":"Light Cruiser","CA":"Heavy Cruiser","CB":"Large Cruiser","IXv":"Sailing Frigate (Vanguard)","AE":"Munition Ship","BB":"Battleship","BC":"Battlecruiser","BBV":"Aviation Battleship","BM":"Monitor","IXm":"Sailing Frigate (Main)","CV":"Aircraft Carrier","CVL":"Light Aircraft Carrier","AR":"Repair Ship","SS":"Submarine","SSV":"Submarine Carrier","IXs":"Sailing Frigate (Submarine)"}
inv={v.lower():k for k,v in typemap.items()}
simp={"DD":"dd","DDG":"dd","CL":"cl","CA":"ca","CB":"ca","IXV":"ixv","AE":"ae","BB":"bb","BC":"bb","BBV":"bb","BM":"bm","IXM":"ixm","CV":"cv","CVL":"cv","AR":"ar","SS":"ss","SSV":"ss","IXS":"ixs"}
def flat(lst):
    out=[]
    for rank,e in enumerate(lst,1):
        for it in (e if isinstance(e,list) else [e]): out.append({'rank':rank,'gear':it['gear'],'tip':it.get('tooltip','')})
    return out
ships=[]
for hull,tl in tiers.items():
    for ti,t in enumerate(tl):
        for order,s in enumerate(t):
            sj=ship[s]; si=info.get(s,{'roles':[[]],'reviews':[]})
            tp=hulls[gm[s]]
            code=inv[sj['Type'].lower()]
            kai= (sj.get('HealthKai') or 0)>0 and not si.get('hideKai')
            sl=[]
            for i in range(1,6):
                sl.append({'type':sj.get('Eq%dType'%i) or 'Auxiliary %d'%(i-3),'items':flat(slots[tp['slot_%d'%i]])})
            a=aug['templates'][simp[code.upper()]]
            for o,lst in aug['overrides'].items():
                if s in lst: a=aug['templates'][o]
            if s in aug['unique']: a=[aug['unique'][s]]+a
            sl.append({'type':'Augment','items':flat(a)})
            ships.append({'id':s,'name':sj['Name'],'hull':hull,'tier':ti,'tiername':tiernames[ti],'order':order,'type':sj['Type'],'code':code,
              'tags':[r for g in si['roles'] for r in g],'template':gm[s],'kai':kai,'rarity':sj.get('Rarity'),'nation':sj.get('Nationality'),
              'slots':sl,'reviews':si['reviews']})
json.dump(ships,open('ships.json','w'),ensure_ascii=False,indent=1)
used={it['gear'] for s in ships for sl in s['slots'] for it in sl['items']}
gears={g:eq[g] for g in used}
json.dump(gears,open('gears.json','w'),ensure_ascii=False)
print(len(ships),len(gears),max(len(sl['items']) for s in ships for sl in s['slots']))
import collections
print(collections.Counter(max(len(sl['items']) for sl in s['slots']) for s in ships))
