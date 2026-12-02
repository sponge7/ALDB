"""AzurAPI 스킬 아이콘(약 58MB)을 받아 둠. 04_build_detail.py 전에 한 번 실행.
사용법: python tools/download_skill_icons.py tools/.cache/skill_icons
"""
import json,re,os,sys,urllib.request,urllib.parse
from concurrent.futures import ThreadPoolExecutor
out=sys.argv[1]
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'curl'}),timeout=60).read()
A='https://api.github.com/repos/AzurAPI/azurapi-js-setup/'
sha=[x['sha'] for x in json.loads(get(A+'contents/images')) if x['name']=='skills'][0]
tree=[x for x in json.loads(get(A+f'git/trees/{sha}?recursive=1'))['tree'] if x['type']=='blob']
ok=[x for x in tree if re.fullmatch(r"[A-Za-z0-9_-]+/[^/]+[.]png",x["path"]) and ".." not in x["path"] and chr(92) not in x["path"]]
print('listed',len(tree),'safe paths',len(ok),[x['path'] for x in tree if x not in ok][:10])
def dl(x):
    p=os.path.join(out,*[re.sub(r'[:*?"<>|]','_',c) for c in x['path'].split('/')])
    if os.path.exists(p) and os.path.getsize(p)==x['size']: return
    for n in range(3):
        try:
            b=get('https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/images/skills/'+urllib.parse.quote(x['path']))
            if len(b)!=x['size'] or b[:8]!=b'\x89PNG\r\n\x1a\n': return (x['path'],'bad',len(b),b[:12])
            os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(b); return
        except Exception as e: err=(x['path'],str(e))
    return err
with ThreadPoolExecutor(12) as ex: bad=[r for r in ex.map(dl,ok) if r]
print('failed',len(bad),bad[:10])
