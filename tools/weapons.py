"""무장 데이터 도우미 (06, 07에서 사용). 게임 데이터의 weapon_property / weapon_name / equip_data_statistics.

표기 DPS = 한 번 쏠 때의 총 대미지 × 대미지 보정 ÷ (발사 간격 + 연사 시간)
함선 스탯·스킬·명중률·적 장갑은 넣지 않은 비교용 숫자.
"""
import importlib.util, math, os, re, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
s = importlib.util.spec_from_file_location('lua', os.path.join(HERE, '00_update_game_data.py'))
lua = importlib.util.module_from_spec(s); s.loader.exec_module(lua)

def read(name):
    p = os.path.join(lua.CACHE, 'lua', name + '.lua')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        print('download', name); urllib.request.urlretrieve(lua.BASE + 'sharecfgdata/' + name + '.lua', p)
    return lua.read_lua(p)
E, N = read('equip_data_statistics'), read('weapon_name')
W = {**read('weapon_property'), **read('weapon_property_2'), **read('weapon_property_3')}   # 신규 장비는 _2, _3에 있음
B = {**read('bullet_template'), **read('bullet_template_2'), **read('bullet_template_3')}   # 탄: 장갑별 효율·탄속·폭발 범위

def bullet(weapon):
    q = B[str(weapon['bullet_ID'][0])]
    hit = q['hit_type'] if isinstance(q['hit_type'], dict) else {}
    return {'mods': [round(x * 100) for x in q['damage_type']], 'speed': q['velocity'], 'area': hit.get('range'), 'type': q['type']}
def mods_text(m): return f'경장갑 {m[0]}% · 중형장갑 {m[1]}% · 중장갑 {m[2]}%'

def find(base_id, image, names=()):
    """ECTL 장비 → 게임 장비 id. BaseID가 어긋난 것은 아이콘 번호나 이름으로 찾음"""
    if str(base_id) in E: return str(base_id)
    for k, v in E.items():
        if not v.get('base') and v.get('name') and (str(v.get('icon')) == str(image) or ' '.join(v['name'].split()) in names): return k

def full(t, i):
    """강화 단계 항목에는 바뀐 값만 있어서 base를 채워 넣음"""
    v = t.get(str(i))
    return v and ({**full(t, v['base']), **v} if v.get('base') and str(v['base']) in t and str(v['base']) != str(i) else v)   # base가 자기 자신인 항목도 있음

def seconds(reload_max):
    """장전 스탯 0일 때의 간격(초)"""
    return reload_max / 6 / math.sqrt(200 * math.pi)

def num(x): return f'{round(x, 2):g}'

def levels(equip_id):
    """(중간 강화, 최고 강화). 5·6성 (10, 13), 4성 (10, 11), 3성 (6, 7)"""
    b = int(equip_id)
    top = max((k for k in range(1, 14) if E.get(str(b + k), {}).get('base') == b), default=0)
    return (10 if top >= 10 else max(top - 1, 0)), top

def at(equip_id, lv): return full(E, int(equip_id) + lv)

def shots(equip_id):
    """'71 x 3' → 3 (한 번 쏠 때의 발수). 대공포처럼 곱셈 표기가 없으면 1"""
    n = 1
    for x in re.findall(r'[x×*]\s*(\d+)', str(at(equip_id, 0).get('damage') or '')): n *= int(x)
    return n

def loadout(equip_id):
    """함재기 무장. dmg = (강화 전, 중간 강화, 최고 강화)의 한 발당 대미지, n = 개수(모르면 None)"""
    out, lv = [], (0,) + levels(equip_id)
    for k, (kind, w) in enumerate(at(equip_id, 0).get('ammo_info') or []):
        ws = [full(W, at(equip_id, l)['ammo_info'][k][1]) for l in lv]
        nm = (full(N, w) or {}).get('name') or ''
        m = re.match(r'\s*(\d+)\s*[xX×]\s*(.+)', nm)
        out.append({'name': m.group(2).strip() if m else nm or f'무장 {w}', 'n': int(m.group(1)) if m else None, 'gun': kind == 6,
                    'dmg': [x['damage'] for x in ws], 'coef': [x.get('corrected', 100) for x in ws], 'id': w})
    return out

def intercepts(equip_id):
    """요격 비행대(무장 종류 11)가 있으면 아군 함대 위에서 적기를 막음. 없으면 적 함선 공격만 감"""
    return any((full(W, i) or {}).get('type') == 11 for i in at(equip_id, 0)['weapon_id'])

SHELL_AMMO = {1: '통상탄', 2: '철갑탄', 3: '고폭탄', 7: '반철갑탄'}   # 탄의 ammo_type (전투 대미지 계산에 쓰는 값)
def ammo_rows(equip_id):
    """스펙 표의 탄종·탄도 (게임 데이터만 사용)
    함포: 탄종 = 탄의 ammo_type (장비의 ammo가 6이면 삼식탄), 탄도 = 탄 종류 2는 곡사, 무기의 aim_type 1은 조준·0은 정면
    어뢰: 탄종 = 탄이 적을 따라가면(tracker) 유도 어뢰, 아니면 일반 어뢰. 미사일: 유도
    대공포·폭뢰 등은 탄종이 의미 없어서 넣지 않음"""
    e = at(equip_id, 0); w = full(W, e['weapon_id'][0]) or {}
    if not w.get('bullet_ID'): return []
    q = full(B, w['bullet_ID'][0]); acc = q.get('acceleration'); homing = isinstance(acc, dict) and 'tracker' in acc
    if e['type'] in (5, 13): return [['탄종', '유도 어뢰' if homing else '일반 어뢰']]
    if e['type'] == 20: return [['탄종', '미사일'], ['탄도', '유도' if homing else '직진']]
    if e['type'] not in (1, 2, 3, 4, 11) and not (e['type'] == 3 and q['type'] in (1, 2)): return []
    ammo = '삼식탄' if e.get('ammo') == 6 else SHELL_AMMO.get(q['ammo_type'])
    path = '곡사 (조준한 지점에 떨어짐)' if q['type'] == 2 else '직사 (적을 조준)' if w.get('aim_type') == 1 else '직사 (정면으로 발사)'
    return [r for r in (['탄종', ammo], ['탄도', path]) if r[1]]

def torpedo_notes(equip_id):
    """어뢰 장비의 상세 설명 자동 문구: homing = 가까운 적을 따라가는 유도 어뢰 (탄의 acceleration에 tracker가 있음)"""
    w = full(W, at(equip_id, 0)['weapon_id'][0])
    acc = full(B, w['bullet_ID'][0]).get('acceleration')
    return ['homing'] if isinstance(acc, dict) and 'tracker' in acc else []

def plane_notes(equip_id, kind):
    """장비 창 맨 아래 '상세 설명'의 자동 문구 번호. 문구는 gear-modal.js의 NOTE_TEXT
    intercept = 요격 비행대 있음, nointercept = 전투기인데 요격 비행대 없음
    torp_focus = 어뢰를 적에게 조준해 모아 떨굼(집속형), torp_parallel = 앞으로 나란히 떨굼(평행형). 게임의 aim_type 1/0"""
    out = ['intercept'] if intercepts(equip_id) else ['nointercept'] if kind == 'fighter' else []
    torps = [full(W, x['id']) for x in loadout(equip_id) if not x['gun']]
    torps = [w for w in torps if bullet(w)['type'] == 3]   # 탄 종류 3 = 어뢰
    if torps and kind == 'torpedo':   # 폭격기의 스킵 폭탄도 어뢰처럼 나아가지만 뇌격기만 적음
        out.append('torp_focus' if any(w.get('aim_type') == 1 for w in torps) else 'torp_parallel')
    return out

def plane_armor_dps(equip_id):
    """함재기 1기의 장갑별 표기 DPS (최고 강화). 무장마다 장갑 효율이 달라서 따로 곱해 더함"""
    lo, (_, top) = loadout(equip_id), levels(equip_id)
    drop = [x for x in lo if not x['gun']]
    if not drop or not all(x['n'] for x in drop): return None
    sec = seconds(full(W, at(equip_id, top)['weapon_id'][0])['reload_max'])
    return [round(sum(x['dmg'][2] * x['n'] * x['coef'][2] / 100 * bullet(full(W, x['id']))['mods'][k] / 100 for x in drop) / sec, 1) for k in range(3)]

def plane_ratio(equip_id):
    """투하 무장이 항공 스탯을 받는 비율(%). 폭격기는 보통 80"""
    r = [full(W, x['id'])['attack_attribute_ratio'] for x in loadout(equip_id) if not x['gun']]
    return sum(r) / len(r) if r else 100

def plane_rows(equip_id):
    """장비 창에 넣을 줄들"""
    lo, (mid, top) = loadout(equip_id), levels(equip_id)
    rows = []
    for x in sorted(lo, key=lambda x: x['gun']):
        a, b, c = x['dmg']
        rows.append(['기총' if x['gun'] else '무장', f"{x['name']}" + (f" ×{x['n']}" if x['n'] else '') + f": {a} → {b}" + (f' (+{top}강 {c})' if c != b else '')])
    drop = [x for x in lo if not x['gun']]
    for x in drop:   # 무장이 여러 개면 무장 이름을 붙여 구분
        q = bullet(full(W, x['id'])); pre = x['name'] + ': ' if len(drop) > 1 else ''
        rows.append(['장갑별 효율', pre + mods_text(q['mods'])])
        rows.append(['탄속·폭발', pre + f"탄속 {q['speed']}" + (f" · 폭발 범위 {q['area']}" if q['area'] else '')])
    if drop and all(x['n'] for x in drop):
        tot = [sum(x['dmg'][k] * x['n'] * x['coef'][k] / 100 for x in drop) for k in (1, 2)]
        sec = [seconds(full(W, at(equip_id, l)['weapon_id'][0])['reload_max']) for l in (mid, top)]
        rows.append(['1기 총 대미지', f'+{mid}강 {num(tot[0])} · +{top}강 {num(tot[1])}'])
        rows.append(['표기 DPS', f'+{mid}강 {tot[0] / sec[0]:.1f} · +{top}강 {tot[1] / sec[1]:.1f} (1기당)'])
    return rows

def gun_rows(equip_id, volley=0, mods=None):
    """함포·어뢰·대공포: 보정, 표기 DPS, 장갑별 DPS"""
    mid, top = levels(equip_id)
    w = [full(W, at(equip_id, l)['weapon_id'][0]) for l in (mid, top)]
    if not w[0] or not w[0].get('damage'): return []
    v = [x['damage'] * shots(equip_id) * x['corrected'] / 100 / (seconds(x['reload_max']) + volley) for x in w]
    rows = [['표기 DPS', f'+{mid}강 {v[0]:.1f} · +{top}강 {v[1]:.1f}']]
    if mods: rows.append([f'장갑별 DPS (+{top}강)', ' · '.join(f'{n} {v[1] * float(m) / 100:.1f}' for n, m in zip(('경장갑', '중형장갑', '중장갑'), mods))])
    return rows

def coef_row(equip_id):
    mid, top = levels(equip_id)
    a, b = (full(W, at(equip_id, l)['weapon_id'][0])['corrected'] for l in (mid, top))
    return ['대미지 보정', f'{a}%' if a == b else f'{a}% (+{top}강 {b}%)']
