"""추천 목록에는 없지만 도감에 넣을 4성 이상 장비: tools/source/extra_gears.json, img/gears/dex_<게임 id>.png

사용법: python tools/08_extra_gears.py <modules.json (01_extract_bundle.py 결과)>   (06 전에 실행)
제외: 특수장비, 3성 이하, 시험용(중국어 이름), 이미 있는 장비와 이름이 같은 낮은 등급
"""
import json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import weapons as wp
FERNANDO = 'https://raw.githubusercontent.com/Fernando2603/AzurLane/main/images/equipment/'

def stars(v): return int(re.search(r'\d', str(v['Stars'])).group())
def name(i): return ' '.join(wp.E[i]['name'].split())

def main():
    mods = json.load(open(sys.argv[1], encoding='utf-8'))
    gears = json.load(open(os.path.join(HERE, 'source', 'gears.json'), encoding='utf-8'))
    new = json.load(open(os.path.join(HERE, 'source', 'new_gears.json'), encoding='utf-8'))
    have = {wp.find(v['BaseID'], v['Image']) for v in gears.values() if v['Type'] != 'Augment Module'} - {None}
    names = {name(i) for i in have} | {x['ko'] for x in new}
    pick = {}
    for v in mods.values():
        if not (isinstance(v, dict) and 'Stars' in v and 'Eq1Type' not in v and v.get('Name')): continue
        if v['Type'] == 'Augment Module' or stars(v) < 4: continue
        i = wp.find(v['BaseID'], v['Image'])
        if not i or i in have: continue
        n = name(i)
        if re.search(r'[一-鿿]', re.sub('[改二三四]', '', n)) or n in names: continue
        if n not in pick or stars(v) > stars(pick[n][0]): pick[n] = (v, i)
    out = {f'dex_{i}': {**v, 'Stars': stars(v), 'ko': n} for n, (v, i) in pick.items()}
    json.dump(out, open(os.path.join(HERE, 'source', 'extra_gears.json'), 'w', encoding='utf-8'), ensure_ascii=False)

    def get(x):
        n, (v, i) = x
        p = os.path.join(ROOT, 'img', 'gears', f'dex_{i}.png')
        if os.path.exists(p): return
        try: data = urllib.request.urlopen(FERNANDO + f"{int(wp.E[i]['icon'])}.png", timeout=60).read()
        except OSError as e: return n, str(e)
        if data[1:4] != b'PNG': return n, 'PNG 아님'
        open(p, 'wb').write(data)
    with ThreadPoolExecutor(8) as ex: bad = [r for r in ex.map(get, pick.items()) if r]
    print(f'추가 {len(out)}종 · 그림 실패 {bad}')

if __name__ == '__main__': main()
