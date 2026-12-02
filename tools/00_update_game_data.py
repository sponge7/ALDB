"""최신 한국 서버 게임 데이터를 tools/.cache/kr_*.json 에 더함. 05 전에 실행.

지금 쓰는 AzurLaneData(JSON)는 2026년 5월에 멈춰서, 계속 갱신되는 AzurLaneTools/AzurLaneLuaScripts(Lua)에서 가져옴.
스킬 설명은 최신 것으로 바꾸고, 나머지는 없는 id만 추가 → 기존 함선의 능력치·장착 조건은 바뀌지 않음.
사용법: python tools/00_update_game_data.py   (다시 받으려면 tools/.cache/lua 를 지우고 실행)
"""
import json, os, re, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, 'tools', '.cache')
BASE = 'https://raw.githubusercontent.com/AzurLaneTools/AzurLaneLuaScripts/main/KR/'
FILES = {'sharecfgdata/ship_data_statistics':'kr_stats.json', 'sharecfgdata/ship_data_template':'kr_template.json',
         'sharecfg/skill_data_template':'kr_skills.json', 'sharecfg/name_code':'kr_name_code.json'}

TOKEN = re.compile(r'\s*(?:"((?:[^"\\]|\\.)*)"|(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)|([A-Za-z_]\w*)|(.))', re.S)
ESC = {'n':'\n', 't':'\t', 'r':'\r'}

def parse(t, pos):
    """Lua 표 하나를 읽음. 이름 있는 칸이 있으면 dict, 없으면 list"""
    def tok(p):
        m = TOKEN.match(t, p)
        if m.group(1) is not None: return 'v', re.sub(r'\\(.)', lambda x: ESC.get(x.group(1), x.group(1)), m.group(1), flags=re.S), m.end()
        if m.group(2) is not None: return 'v', (float if re.search(r'[.eE]', m.group(2)) else int)(m.group(2)), m.end()
        if m.group(3) is not None: return 'id', m.group(3), m.end()
        return 'p', m.group(4), m.end()
    def value(p):
        m = re.compile(r'\s*\[\[\n?(.*?)\]\]', re.S).match(t, p)   # 긴 문자열 [[ ... ]]
        if m: return m.group(1), m.end()
        k, v, e = tok(p)
        if (k, v) == ('p', '{'): return table(e)
        if k == 'id': return {'true': True, 'false': False, 'nil': None}[v], e
        assert k == 'v', (k, v, t[p:p + 60])
        return v, e
    def table(p):
        d, a = {}, []
        while True:
            k, v, e = tok(p)
            if (k, v) == ('p', '}'): return (d if d else a), e
            if (k, v) in (('p', ','), ('p', ';')): p = e; continue
            if (k, v) == ('p', '['):
                key, e = value(e); _, _, e = tok(e); _, _, e = tok(e)   # ] =
                d[str(key)], p = value(e); continue
            if k == 'id' and v not in ('true', 'false', 'nil'):
                _, _, e = tok(e)   # =
                d[v], p = value(e); continue
            x, p = value(p); a.append(x)
    return value(pos)

def read_lua(path):
    t = open(path, encoding='utf-8').read()
    return {m.group(1): parse(t, m.end())[0] for m in re.finditer(r'^\t?(?:_G\.)?pg\.base\.\w+\[(\d+)\] = ', t, re.M)}

def main():
    os.makedirs(os.path.join(CACHE, 'lua'), exist_ok=True)
    for src, dst in FILES.items():
        p = os.path.join(CACHE, 'lua', src.split('/')[1] + '.lua')
        if not os.path.exists(p): print('download', src); urllib.request.urlretrieve(BASE + src + '.lua', p)
        new, q = read_lua(p), os.path.join(CACHE, dst)
        old = json.load(open(q, encoding='utf-8'))
        add = {k: v for k, v in new.items() if k not in old}
        # 스킬 설명은 게임에서 고쳐지기도 하므로 최신 것을 우선, 나머지는 없는 것만 추가
        merged = {**old, **new} if dst == 'kr_skills.json' else {**old, **add}
        json.dump(merged, open(q, 'w', encoding='utf-8'), ensure_ascii=False)
        same = sum(new.get(k) == v for k, v in old.items())
        print(f'{dst}: 기존 {len(old)} (그대로인 것 {same}) + 추가 {len(add)}')

if __name__ == '__main__': main()
