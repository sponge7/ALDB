import json,re,glob,sys
ships={s['id']:s for s in json.load(open('ships.json'))}
def boiler(t): t=t.strip(); return t=='This ship does not yet have a detailed description.' or t.startswith('This description does not account for')
ROLES={'포격 딜러','탄막 딜러','하이브리드 딜러','어뢰 딜러','항공 딜러','제공·대공','탱커','서포터','힐러'}
out={};cache={};errs=[]
for f in sorted(glob.glob('tr/r*.txt')):
    cur=None
    for line in open(f,encoding='utf-8').read().split('\n'):
        if not line.strip(): continue
        if line.startswith('@'):
            sid,role=line[1:].rsplit('|',1); sid=sid.strip(); role=role.strip()
            if sid not in ships: errs.append(('unknown',f,sid)); cur=None; continue
            if role not in ROLES: errs.append(('role',sid,role))
            cur=out[sid]={'role':role,'lines':[]}
        else: cur['lines'].append(line.strip())
for sid,o in out.items():
    rv=[r for r in ships[sid]['reviews'] if not boiler(r['review'])]
    if len(rv)!=len(o['lines']): errs.append(('count',sid,len(rv),len(o['lines']))); continue
    for r,l in zip(rv,o['lines']):
        if l!='=': cache[r['review'].strip()]=l
res={}
for sid,o in out.items():
    rv=[r for r in ships[sid]['reviews'] if not boiler(r['review'])]
    if len(rv)!=len(o['lines']): continue
    tl=[]
    for r,l in zip(rv,o['lines']):
        if l=='=':
            l=cache.get(r['review'].strip())
            if l is None: errs.append(('nocache',sid))
        tl.append(l)
    res[sid]={'role':o['role'],'tr':tl}
json.dump(res,open('tr_ships.json','w'),ensure_ascii=False)
print('done',len(res),'/',len(ships)); print(errs)
