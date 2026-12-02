# ECTL 빌드 JS에서 JSON 모듈 추출
# 사용법: python 01_extract_bundle.py <ECTL>/src/static/js   → 현재 폴더에 modules.json, names.json 생성
import re,glob,json,sys
def unesc(s):
    out=[];i=0;n=len(s)
    while i<n:
        c=s[i]
        if c=='\\':
            d=s[i+1]
            if d=='x': out.append(chr(int(s[i+2:i+4],16)));i+=4;continue
            if d=='u': out.append(chr(int(s[i+2:i+6],16)));i+=6;continue
            out.append({'n':'\n','t':'\t','r':'\r','b':'\b','f':'\f','0':'\0'}.get(d,d));i+=2;continue
        out.append(c);i+=1
    return ''.join(out)
mods={};maps={}
for f in glob.glob(sys.argv[1]+'/*.js'):
    t=open(f,encoding='utf-8').read()
    for m in re.finditer(r'(\d+):(?:\w+|\(\w+\))=>\{"use strict";\w+\.exports=JSON\.parse\(\'((?:[^\'\\]|\\.)*)\'\)\}',t,re.S):
        s=unesc(m.group(2)).encode('utf-16','surrogatepass').decode('utf-16')
        try: mods[m.group(1)]=json.loads(s)
        except Exception as e: print('err',m.group(1),e)
    for m in re.finditer(r'\{((?:"\./[^"]+":\d+,?)+)\}',t):
        for k,v in re.findall(r'"\./([^"]+)":(\d+)',m.group(1)):
            maps.setdefault(v,set()).add(k)
json.dump(mods,open('modules.json','w'),ensure_ascii=False)
json.dump({k:sorted(v) for k,v in maps.items()},open('names.json','w'),ensure_ascii=False)
print(len(mods),len(maps))
