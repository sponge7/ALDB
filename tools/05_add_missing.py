"""ECTL 티어표에 없는 함선을 게임 데이터로 추가. 03 다음, 04 전에 실행 (여러 번 실행해도 됨).

사용법: python tools/05_add_missing.py <modules.json (01_extract_bundle.py 결과)>
출력: tools/source/extra_ships.json, data/ships.json·ships.js·id_map.json 에 추가, img/ships/<id>.png

- 티어: ECTL에 없으므로 '미정' (지어내지 않음)
- 추천 장비: ECTL에 개별 추천이 없음 → 같은 함종·같은 슬롯 구성에서 가장 흔한 ECTL 추천을 사용 (generic 표시)
- 아이콘: ECTL에 있으면 받고, 없으면 함종 글자만 있는 임시 그림
"""
import importlib.util, json, os, re, sys, unicodedata, urllib.parse, urllib.request
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('detail', os.path.join(HERE, '04_build_detail.py'))
d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
ROOT, load = d.ROOT, d.load

# 사이트에 아직 없던 진영
NATION_NEW = {12:'진영 미확인', 103:'칭송받는 자', 114:'던만추', 115:'데이트 어 라이브', 117:'니어 오토마타', 118:'2.5차원의 유혹'}
RARITY = {6:'Ultra Rare', 5:'Super Rare', 4:'Elite', 3:'Rare', 2:'Normal'}
SLOT_KIND = {7:'Fighters', 8:'Torpedo Bombers', 9:'Dive Bombers', 13:'Submarine Torpedoes'}   # 게임의 장비 종류 번호 → ECTL 슬롯 이름
RESEARCH = {6:'Decisive', 5:'Priority'}   # 연구함: 번호가 x99xx
# 영문명 직접 지정: 콜라보(ECTL 표기), 게임 데이터의 english_name이 실제 표기와 다른 함선
EN_NAME = {1030001:'Kuon', 1030002:'Nekone', 1030003:'Rurutie', 1030004:'Uruuru', 1030005:'Saraana', 1030006:'Fumiruiru',
           30321:'Little Unzen', 30517:'Little Musashi', 31703:'I-14', 40114:'Z14', 40115:'Z15', 1180001:'Ririsa', 1180002:'Mikari'}
def english(q):
    """'HMS Tiger' → 'Tiger', 'Elbe.META' → 'Elbe META'"""
    return re.sub(r'^(USS|HMS|IJN|KMS|FFNF|MNF|MOT|RN|SN) ', '', q['english_name'].strip()).replace('.META', ' META')

def skin_icon(skin, path):
    """ECTL에 없는 함선 아이콘: Fernando2603/AzurLane (스킨 번호 기준)"""
    import io
    from PIL import Image
    try: data = urllib.request.urlopen(f'{d.FERNANDO}images/skin/{int(skin)}/icon.png', timeout=60).read()
    except OSError: return False
    if data[1:4] != b'PNG': return False
    Image.open(io.BytesIO(data)).convert('RGBA').resize((116, 116), Image.LANCZOS).save(path, optimize=True)
    return True

def slug(x):
    x = unicodedata.normalize('NFKD', x.replace('・', ' ')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', x.replace("'", '')).strip('-')

def ectl_icons():
    api = 'https://api.github.com/repos/slaimuda/ectl/git/trees/HEAD?recursive=1'
    req = urllib.request.Request(api, headers={'User-Agent':'curl'})
    res = {}
    for x in json.load(urllib.request.urlopen(req, timeout=120))['tree']:
        m = re.fullmatch(r'(.+)icon[.][0-9a-f]{20}[.]png', x['path'].rsplit('/', 1)[-1])
        if m: res[d.norm_en(m.group(1))] = x['path']
    return res

def placeholder(path, code):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', (116, 116), (18, 27, 46)); dr = ImageDraw.Draw(im)
    dr.text((58, 58), code, fill=(139, 154, 184), anchor='mm', font=ImageFont.load_default(34))
    im.save(path)

def main():
    mods = json.load(open(sys.argv[1], encoding='utf-8'))
    ectl = {d.norm_en(v['Name']): v for v in mods.values() if isinstance(v, dict) and 'Eq1Type' in v}
    templates = next(v for v in mods.values() if isinstance(v, dict) and v.get('kuon') == 'ca_torp')  # 함선 → 슬롯 틀

    old_extra = {s['id'] for s in (load('tools', 'source', 'extra_ships.json') if os.path.exists(os.path.join(HERE, 'source', 'extra_ships.json')) else [])}
    site = [s for s in load('data', 'ships.json') if s['id'] not in old_extra]
    idmap = {k: v for k, v in load('data', 'id_map.json').items() if k not in old_extra}
    src = {idmap[s['id']]: s for s in load('tools', 'source', 'ships.json')}

    tp, kr, en = (d.fetch(n) for n in ['kr_template.json', 'kr_stats.json', 'en_stats.json'])
    best, by_en, by_ko = d.game_groups(tp, kr, en)
    group = {}
    for s in site:
        c = d.match_group(s, tp, best, by_en, by_ko)
        assert len(c) == 1, (s['id'], c)
        group[s['id']] = next(iter(c))
    nation = defaultdict(Counter)
    for s in site: nation[kr[best[group[s['id']]]]['nationality']][s['nation']] += 1

    def equip(t, n): return tuple(tuple(sorted(t[f'equip_{k}'])) for k in range(1, n + 1))
    used = Counter(i['gear'] for s in src.values() for i in s['slots'][5]['items'])
    icons, out, no_icon = ectl_icons(), [], []
    for g in sorted(set(best) - set(group.values())):
        i, t = best[g], tp[best[g]]
        name = (en[i]['name'].strip() if i in en else '') or EN_NAME.get(g) or english(kr[i])
        code = next(iter(d.TYPE_CODE[t['type']]))
        e = ectl.get(d.norm_en(name))
        # 같은 함종 중 장착 조건이 같은 함선 (없으면 앞 3칸만 비교)
        for n in (5, 3, 2, 1):
            same = [src[s['id']] for s in site if s['code'] == code and equip(tp[best[group[s['id']]]], n) == equip(t, n)]
            if same: break
        assert same, (g, name)
        if n < 3: print('!! 슬롯이 비슷한 함선만 있음, 확인 필요:', kr[i]['name'], [t[f'equip_{k}'] for k in range(1, 4)])
        tmpl = templates.get(name.lower()) if e else None
        cand = [s for s in same if s['template'] == tmpl]
        if not cand:
            top = Counter(s['template'] for s in same).most_common(1)[0][0]
            cand = [s for s in same if s['template'] == top]
        ref = cand[0]
        slots = []
        for k, sl in enumerate(ref['slots'][:5]):
            # 특정 함선 전용 장비는 뺌
            items = [x for x in sl['items'] if not re.match(r'(Special|Unique|Exclusive)\b.* for ', x['tip'] or '')]
            slots.append({'type': (e or {}).get(f'Eq{k+1}Type') or sl['type'], 'items': items})
        if n < 3:   # 앞 3칸 구성이 같은 함선이 없음 → 칸마다 실제 장착 가능한 종류의 목록으로 바꿈
            for k in range(3):
                kinds = t[f'equip_{k+1}']
                if set(kinds) == {10}: slots[k] = {'type':'Auxiliary Equipment', 'items': slots[3]['items']}; continue
                names = [SLOT_KIND[x] for x in kinds]
                lists = [next(sl['items'] for s in src.values() if s['code'] == code for sl in s['slots'][:3] if sl['type'] == x) for x in names]
                slots[k] = {'type': '/'.join(names), 'items': sorted((x for l in lists for x in l), key=lambda x: x['rank'])}
            print('   →', [(s['type'], len(s['items'])) for s in slots[:3]])
        # 특수장비: 여러 함선이 같이 쓰는 것만 (전용 특수장비 제외), 같은 함종에서 가장 흔한 목록
        augs = Counter(json.dumps([x for x in s['slots'][5]['items'] if used[x['gear']] > 1]) for s in src.values() if s['code'] == code)
        aug = json.loads(augs.most_common(1)[0][0])
        ranks = {r: n for n, r in enumerate(sorted({x['rank'] for x in aug}), 1)}
        slots.append({'type':'Augment', 'items':[{**x, 'rank': ranks[x['rank']]} for x in aug]})

        sid = slug(name)
        assert sid not in idmap.values() and sid not in {x['id'] for x in out}, sid
        q = kr[i]
        out.append({'id': sid, 'ko': ' '.join(q['name'].split()), 'en': name, 'code': code,
                    'nation': NATION_NEW.get(q['nationality']) or nation[q['nationality']].most_common(1)[0][0],
                    'rarity': (RESEARCH if str(g)[-4:-2] == '99' else RARITY)[q['rarity']], 'ref': ref['id'], 'slots': slots})
        # 04에서 스킬을 찾을 때 다른 함선으로 잘못 이어지지 않는지 확인
        assert d.match_group(out[-1], tp, best, by_en, by_ko) == {g}, (g, name, d.match_group(out[-1], tp, best, by_en, by_ko))
        p = os.path.join(ROOT, 'img', 'ships', sid + '.png')
        path = icons.get(d.norm_en(name))
        if path and not os.path.exists(p):
            data = urllib.request.urlopen('https://raw.githubusercontent.com/slaimuda/ectl/master/' + urllib.parse.quote(path), timeout=60).read()
            assert data[1:4] == b'PNG', path
            open(p, 'wb').write(data)
        if not path and not skin_icon(q['skin_id'], p): no_icon.append(out[-1]['ko']); placeholder(p, code)

    json.dump(out, open(os.path.join(HERE, 'source', 'extra_ships.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for n, x in enumerate(out):
        idmap[x['id']] = x['id']
        site.append({**{k: x[k] for k in ('id', 'ko', 'en', 'code', 'nation', 'rarity')}, 'tier':'미정', 't':99, 'o':n, 'kai':False, 'role':''})
    txt = json.dumps(site, ensure_ascii=False, separators=(',', ':'))
    D = os.path.join(ROOT, 'data')
    open(os.path.join(D, 'ships.json'), 'w', encoding='utf-8').write(txt)
    open(os.path.join(D, 'ships.js'), 'w', encoding='utf-8').write('window.SHIPS=' + txt + ';')
    json.dump(idmap, open(os.path.join(D, 'id_map.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'추가 {len(out)}척 · 전체 {len(site)}척')
    print('임시 아이콘:', no_icon)
    for x in out: print(x['id'], x['ko'], x['code'], x['nation'], x['rarity'], '| 기준:', x['ref'], '|', [len(s['items']) for s in x['slots']])

if __name__ == '__main__': main()
