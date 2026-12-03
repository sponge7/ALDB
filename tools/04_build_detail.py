"""함선 상세용 데이터 생성: data/ship/<사이트 id>.js  (window.DETAIL = {skills:[...], slots:[...]})

입력: tools/source/ships.json, gears.json, tr_tips.json, data/id_map.json, data/ships.json
      AzurLaneTools/AzurLaneData (KR/EN) 스킬·함선 JSON — tools/.cache 에 없으면 자동 다운로드
사용법: python tools/04_build_detail.py   (03 다음에 실행)
스킬 아이콘: tools/.cache/skill_icons (download_skill_icons.py로 받음), 없는 것은 Fernando2603/AzurLane에서 자동 다운로드
            → img/skills/<해시>.png
국내 가이드(kr_items, kr_map)는 장비 '이름'만 사용. 평가·용도·파밍 글은 작성자 허락 전엔 넣지 말 것.
"""
import hashlib, json, os, re, sys, unicodedata, urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(*p): return json.load(open(os.path.join(ROOT, *p), encoding='utf-8'))

# 긴 표현부터 바꿔야 "Submarine Torpedoes" 안의 "Torpedoes"가 먼저 바뀌지 않음
TYPE_KO = {
  'Submarine-mounted 203mm Gun':'잠수함용 203mm 함포', 'Submarine Torpedoes':'잠수함 어뢰', 'Auxiliary Equipment':'설비',
  'Auxiliaries':'설비', 'Auxiliary':'설비', 'Anti-Air Guns':'대공포', 'Torpedo Bombers':'뇌격기', 'Dive Bombers':'폭격기',
  'ASW Bombers':'대잠기', 'Seaplanes':'수상기', 'Fighters':'전투기', 'Fighter':'전투기', 'Torpedoes':'어뢰', 'Missiles':'미사일',
  'Augment':'특수장비', 'Cargo':'화물', '(Specific)':'(전용)', 'Main Guns':'주포', 'Guns':'함포',
  'on retrofit':'개조 시', 'Retrofit':'개조', 'MLB':'풀돌', 'on LB':'한계돌파 ', 'LB':'한계돌파 ', 'Dev.':'개발 ',
  'DD':'구축', 'CL':'경순', 'CA':'중순', 'CB':'대순', 'BB':'전함',
}
TYPE_RE = re.compile('|'.join(re.escape(k) for k in sorted(TYPE_KO, key=len, reverse=True)))
def type_ko(t): return TYPE_RE.sub(lambda m: TYPE_KO[m.group()], t)

# ---------- 스킬 ----------
AL = 'https://raw.githubusercontent.com/AzurLaneTools/AzurLaneData/main/'
URLS = {
  'kr_skills.json': AL + 'KR/ShareCfg/skill_data_template.json',
  'en_skills.json': AL + 'EN/ShareCfg/skill_data_template.json',
  'kr_equip.json': AL + 'KR/sharecfgdata/equip_data_statistics.json',
  'kr_spweapon.json': AL + 'KR/sharecfgdata/spweapon_data_statistics.json',
  'kr_name_code.json': AL + 'KR/ShareCfg/name_code.json',
  'kr_template.json': AL + 'KR/sharecfgdata/ship_data_template.json',
  'kr_stats.json': AL + 'KR/sharecfgdata/ship_data_statistics.json',
  'en_stats.json': AL + 'EN/sharecfgdata/ship_data_statistics.json',
  'fernando_skill_icon.json': 'https://raw.githubusercontent.com/Fernando2603/AzurLane/main/skill_icon.json',
}
def fetch(name):
    p = os.path.join(ROOT, 'tools', '.cache', name)
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        print('download', name); urllib.request.urlretrieve(URLS[name], p)
    return load('tools', '.cache', name)

def norm_en(s):
    s = s.replace('µ', 'mu').replace('μ', 'mu')
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]', '', s.lower())

# 게임 데이터의 함종 번호 → 사이트 함종 코드 (이름이 같은 다른 함선을 가려내는 용도)
TYPE_CODE = {1:{'DD'}, 2:{'CL'}, 3:{'CA'}, 4:{'BC'}, 5:{'BB'}, 6:{'CVL'}, 7:{'CV'}, 8:{'SS'}, 10:{'BBV'}, 12:{'AR'}, 13:{'BM'},
             17:{'SSV'}, 18:{'CB'}, 19:{'AE'}, 20:{'DD'}, 21:{'DD'}, 22:{'IXs'}, 23:{'IXv'}, 24:{'IXm'}}
# 이름으로 못 찾는 함선: 사이트 id → 게임 group_type
MANUAL_GROUP = {
  'fubuki-senran-kagura':1100005, 'kaga-battleship':30507, 'kasumi-venus-vacation':1060003, 'enterprise-royal-navy':20232,
  'neptune':29901, 'neptune-neptunia':1010001,  # 로열 / 넵튠 시리즈
}

def skill_text(k):
    """$1 같은 자리에 'Lv.1 값 ~ Lv.10 값'을 채움"""
    def val(m):
        i = int(m.group(1)) - 1
        if i >= len(k['desc_get_add']) and i >= len(k['desc_add']) and len(k['desc_add']) == 1: i = 0  # 한국판 오타 (준요·META: 영문판은 $1)
        if i < len(k['desc_get_add']): v = [str(x) for x in k['desc_get_add'][i]]
        elif i < len(k['desc_add']): v = [str(k['desc_add'][i][0][0]), str(k['desc_add'][i][-1][0])]
        else: return m.group()
        return v[0] if v[0] == v[-1] else f'{v[0]}~{v[-1]}'
    d = re.sub(r"(\$\d+)\{'[^}]*'\}", r'\1', k['desc'])   # 원본에 수치가 한 번 더 남은 경우 (폼페오 마뇨)
    return re.sub(r'\$(\d+)', val, d)

def clean(x, names):
    # {namecode:27} 은 다른 함선 이름 자리
    x = re.sub(r'\{namecode:(\d+)[^}]*\}', lambda m: names[m.group(1)]['name'].strip() if m.group(1) in names else '○○', x)
    x = x.replace('전탄발사', '전탄 발사').replace('특수탄막', '특수 탄막').replace('철혈 진영', '메탈 블러드 진영')   # 원본 띄어쓰기가 섞여 있음
    return re.sub(r'[ \t]*\n[ \t]*', '\n', x).strip()

# ---------- 스킬 아이콘 ----------
ICONS = os.path.join(ROOT, 'tools', '.cache', 'skill_icons')
def icon_key(s):
    s = re.sub(r'\.?kai$', '', unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode())
    return re.sub(r'[^a-z0-9]', '', s)

class Icons:
    """파일명이 영어 스킬명이라 이름으로 찾음. 같은 이름인데 그림이 다른 스킬(전탄 발사 등)이 있어서
    고유 스킬로 함선 폴더를 먼저 찾고, 그 폴더 안의 그림을 우선 사용. 애매하면 None."""
    def __init__(self):
        self.folder, self.where, self.img, self.path = defaultdict(dict), defaultdict(set), defaultdict(set), {}
        for d, _, fs in os.walk(ICONS):
            for f in sorted(fs):
                if not f.endswith('.png'): continue
                p, k, dn = os.path.join(d, f), icon_key(f[:-4]), os.path.basename(d)
                h = hashlib.md5(open(p, 'rb').read()).hexdigest()[:10]
                if not k: continue
                self.folder[dn].setdefault(k, h); self.where[k].add(dn); self.img[k].add(h); self.path[h] = p
    def find(self, names, own_only=False):   # own_only: META용. META 폴더(30000번대) 안의 그림만 사용
        keys = [icon_key(n) if n else '' for n in names]
        score = defaultdict(int)
        for k in keys:
            # 3000번대는 기본 함선의 개조판 폴더라 같은 함선으로 봄
            ds = self.where.get(k, ())
            if len({d[1:] if len(d) == 4 and d[0] == '3' else d for d in ds}) == 1:
                for d in ds: score[d] += 1
        top = [d for d in score if score[d] == max(score.values()) and (not own_only or len(d) == 5)]
        out = []
        for k in keys:
            own = {self.folder[d][q] for d in top for q in (k, re.sub(r'i+$', '', k)) if q and q in self.folder[d]}
            c = own or (self.img.get(k, set()) if k and not own_only else set())
            out.append(next(iter(c)) if len(c) == 1 else None)
        return out

FERNANDO = 'https://raw.githubusercontent.com/Fernando2603/AzurLane/main/'
def icons_by_id(ids):
    """이름으로 못 찾은 스킬만, 스킬 번호로 된 두 번째 출처에서 찾음. 반환: {스킬 id: 파일 경로}
    연결표에서는 파일 번호만 쓰고 주소는 위 저장소로 고정."""
    table, files = fetch('fernando_skill_icon.json'), {}
    for b in ids:
        m = re.search(r'/images/skill/([0-9]+)[.]png$', table.get(b, ''))
        if m: files[b] = m.group(1)
    D = os.path.join(ROOT, 'tools', '.cache', 'skill_icons_id'); os.makedirs(D, exist_ok=True)
    def get(n):
        p = os.path.join(D, n + '.png')
        if os.path.exists(p): return
        try: data = urllib.request.urlopen(FERNANDO + 'images/skill/' + n + '.png', timeout=60).read()
        except OSError as e: print('!! 아이콘 받기 실패', n, e); return
        if data[1:4] == b'PNG': open(p, 'wb').write(data)
        else: print('!! PNG가 아님', n)
    with ThreadPoolExecutor(8) as ex: list(ex.map(get, sorted(set(files.values()))))
    paths = {b: os.path.join(D, n + '.png') for b, n in files.items()}
    return {b: p for b, p in paths.items() if os.path.exists(p)}

def game_groups(tp, kr, en):
    best, by_en, by_ko = {}, defaultdict(set), defaultdict(set)
    for i, t in tp.items():
        g = t['group_type']
        if int(i) // 10 != g: continue   # 플레이어용 함선은 id = group_type + 돌파 단계 한 자리, 나머지는 NPC
        if g not in best or int(i) > int(best[g]): best[g] = i
        if i in en: by_en[norm_en(en[i]['name'])].add(g)
        if i in kr: by_ko[' '.join(kr[i]['name'].split())].add(g)
    return best, by_en, by_ko

def match_group(s, tp, best, by_en, by_ko):
    if s['id'] in MANUAL_GROUP: return {MANUAL_GROUP[s['id']]}
    a, b = by_en[norm_en(s['en'])], by_ko[s['ko']]
    c = (a & b) or a or b
    if len(c) > 1: c = {g for g in c if s['code'] in TYPE_CODE.get(tp[best[g]]['type'], ())} or c
    return c

EQUIP = {}   # 사이트 id → (게임 함종 번호, 1~3번 슬롯에 장착 가능한 장비 종류). build_skills가 채움
MOUNT = {}   # 사이트 id → {'mount': 1~3번 칸의 [무장·기체 수, 장비 효율%], 'mk': 개조 kai · 개발 dev · META meta}. 한계돌파·개조·개발 완료 기준
def build_skills(site):
    sys.path.insert(0, os.path.join(ROOT, 'tools')); import shipstat   # 여기서 불러야 다른 스크립트가 04를 가져다 쓸 때 느려지지 않음
    sk, ske, names, tp, kr, en = (fetch(n) for n in ['kr_skills.json', 'en_skills.json', 'kr_name_code.json', 'kr_template.json', 'kr_stats.json', 'en_stats.json'])
    icons, used, lack, total = Icons(), set(), [], 0
    if not icons.path: print('!! 스킬 아이콘 없음 → download_skill_icons.py 먼저 실행')
    best, by_en, by_ko = game_groups(tp, kr, en)
    res, none, multi, odd = {}, [], [], []
    for s in site:
        c = match_group(s, tp, best, by_en, by_ko)
        if not c: none.append((s['id'], s['ko'])); continue
        if len(c) > 1: multi.append((s['id'], sorted(c))); continue
        t = tp[best[next(iter(c))]]
        if s['code'] not in TYPE_CODE.get(t['type'], ()): odd.append((s['id'], s['code'], t['type'], t['group_type']))
        bs = [str(b) for b in t['buff_list_display'] if str(b) in sk]
        res[s['id']] = []
        EQUIP[s['id']] = (t['type'], [t[f'equip_{k}'] for k in (1, 2, 3)])
        x = shipstat.build(best[next(iter(c))], tp, kr)
        MOUNT[s['id']] = {'mount': [m[1:] for m in shipstat.final_mount(x)], **({'mk': x['kind']} if 'kind' in x else {})}
        meta = s['en'].endswith('META')
        for b, ic in zip(bs, icons.find([ske.get(b, {}).get('name') for b in bs], meta)):
            k = {'name': clean(sk[b]['name'], names), 'type': sk[b]['type'], 'desc': clean(skill_text(sk[b]), names)}
            total += 1
            # 표시 목록에만 있고 기본 목록엔 없는 스킬 = 개조로 얻는 스킬 (META는 다른 방식으로 해금되므로 제외)
            if int(b) not in t['buff_list'] and not meta: k['kai'] = 1
            if ic: k['icon'] = ic; used.add(ic)
            else: lack.append((b, k))
            res[s['id']].append(k)
    extra = icons_by_id({b for b, _ in lack})
    for b, k in lack:
        if b in extra:
            h = hashlib.md5(open(extra[b], 'rb').read()).hexdigest()[:10]
            k['icon'] = h; used.add(h); icons.path[h] = extra[b]
    if used:
        from PIL import Image
        D = os.path.join(ROOT, 'img', 'skills'); os.makedirs(D, exist_ok=True)
        for h in used: Image.open(icons.path[h]).convert('RGBA').resize((96, 96), Image.LANCZOS).quantize(256).save(os.path.join(D, h + '.png'), optimize=True)
    print(f'아이콘 있는 스킬 {sum("icon" in k for v in res.values() for k in v)}/{total} · 그림 {len(used)}개')
    print(f'스킬 연결 {len(res)}/{len(site)}')
    if none: print('!! 스킬 못 찾음 → MANUAL_GROUP에 추가:', none)
    if multi: print('!! 후보 여러 개 → MANUAL_GROUP에 추가:', multi)
    if odd: print('!! 함종이 다름 (개조면 정상, 아니면 확인):', odd)
    return res

NAME_FIX = {'533nn':'533mm', '134mnm':'134mm', '핼켓':'헬캣'}  # 엑셀 오타
def official_names(gears):
    """게임 데이터의 장비명. 특수장비은 번호 체계가 달라 BaseID가 엉뚱한 장비와 겹치므로
    아이콘 번호까지 같을 때만 사용 (BaseID가 없으면 아이콘 번호로 이름이 하나뿐일 때만)."""
    eq, sp = fetch('kr_equip.json'), fetch('kr_spweapon.json')
    sp_icon = {str(v['icon']): v['name'] for v in sp.values() if v.get('icon') and v.get('name')}
    by_icon = defaultdict(set)
    for v in eq.values():
        n = ' '.join((v.get('name') or '').split())
        if v.get('icon') and n and not n.startswith('【'): by_icon[str(v['icon'])].add(n)
    res = {}
    for g, v in gears.items():
        if v['Type'] == 'Augment Module':   # 특수장비은 별도 파일. 아이콘 번호는 Image 안의 숫자 ('Augment_14360', '10120.png')
            n = sp_icon.get(re.search(r'\d+', str(v['Image'])).group())
            if n: res[g] = ' '.join(n.split())
            continue
        img, e = str(v['Image']), eq.get(str(v['BaseID']), {})
        if e.get('name') and str(e.get('icon')) == img: res[g] = ' '.join(e['name'].split())
        elif not e and len(by_icon.get(img, ())) == 1: res[g] = next(iter(by_icon[img]))
    return res

def gear_names_ko():
    try: items, kmap = load('tools', 'source', 'kr_items.json'), load('tools', 'source', 'kr_map.json')
    except FileNotFoundError:
        print('!! kr_items/kr_map 없음 → 장비 한글명 없이 생성'); return {}
    res = {}
    for i, g in kmap.items():
        n = ' '.join(items[int(i)]['name'].split())
        for a, b in NAME_FIX.items(): n = n.replace(a, b)
        res[g] = n
    return res

def main():
    ships, gears = load('tools', 'source', 'ships.json'), load('tools', 'source', 'gears.json')
    ko = {**gear_names_ko(), **official_names(gears)}   # 게임 공식명 우선, 없으면 엑셀 이름
    tips = {k.strip(): v for k, v in load('tools', 'source', 'tr_tips.json').items()}
    idmap = load('data', 'id_map.json')
    if os.path.exists(os.path.join(ROOT, 'tools', 'source', 'extra_ships.json')):   # 05_add_missing.py 결과
        ships += [{**x, 'generic': 1} for x in load('tools', 'source', 'extra_ships.json')]
    skills = build_skills(load('data', 'ships.json'))
    p = os.path.join(ROOT, 'tools', 'source', 'new_gears.json')   # 07_new_gears.py 결과
    new = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else []
    out = os.path.join(ROOT, 'data', 'ship'); os.makedirs(out, exist_ok=True)
    miss, types = set(), set()
    for s in ships:
        slots = []
        hull, kinds = EQUIP.get(idmap[s['id']], (0, []))
        for n, sl in enumerate(s['slots']):
            items = []
            for i in sl['items']:
                tip = (i.get('tip') or '').strip()
                if tip and tip not in tips: miss.add(tip)
                items.append({'rank': i['rank'], 'gear': i['gear'], 'name': gears[i['gear']]['Name'],
                              **({'ko': ko[i['gear']]} if i['gear'] in ko else {}), 'tip': tips.get(tip, tip)})
            # ECTL 순위가 없는 신규 장비: 장착 가능한 슬롯에만 '신규'로
            if n < len(kinds):
                items += [{'rank': '신규', 'gear': x['id'], 'name': x['ko'], 'tip': x['get'] + ' 신규 장비. 추천 순위는 아직 없습니다.'}
                          for x in new if not x.get('dex') and x['kind'] in kinds[n] and hull in x['ships']]
            types.add(type_ko(sl['type']))
            slots.append({'type': type_ko(sl['type']), 'items': items})
        txt = json.dumps({**({'generic': 1} if s.get('generic') else {}), 'skills': skills.get(idmap[s['id']], []), **MOUNT.get(idmap[s['id']], {}), 'slots': slots}, ensure_ascii=False, separators=(',', ':'))
        with open(os.path.join(out, idmap[s['id']] + '.js'), 'w', encoding='utf-8') as f: f.write('window.DETAIL=' + txt + ';')
    print(f'함선 {len(ships)}')
    if miss: print('!! 번역 없는 팁 → 영문으로 둠:', sorted(miss))
    return types

if __name__ == '__main__':
    print('슬롯 이름:', sorted(main()))
