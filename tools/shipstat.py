"""함선 스탯·칸 정보 계산 (04, 09에서 사용). 게임의 ship.lua / shipblueprint.lua 와 같은 순서.

일반 함선:  (레벨 기본값 + 스탯 강화 최대) × 호감도 + 개조
연구함:     (레벨 기본값 + 개발 최고 단계, 천운 포함) × 호감도
META:       (레벨 기본값) × 호감도   ← 수리 보너스 자료(ship_meta_repair)는 받지 않아 빠짐
함대 기술과 행운 강화는 계정마다 달라서 넣지 않음.
자료: AzurLaneLuaScripts KR/sharecfg (없으면 tools/.cache/lua 에 자동 다운로드)
"""
import os, urllib.request

import weapons as wp

KEYS = ['cannon', 'torpedo', 'air', 'reload', 'hit', 'luck']      # 시뮬레이터에서 쓰는 순서
COLS = (1, 2, 4, 5, 7, 10)                                        # ship_data_statistics의 attrs 자리
MOD = {'cannon': 0, 'torpedo': 1, 'antiaircraft': 2, 'air': 3, 'reload': 4}   # 강화 배열의 자리

def cfg(name):
    p = os.path.join(wp.lua.CACHE, 'lua', name + '.lua')
    if not os.path.exists(p): print('download', name); urllib.request.urlretrieve(wp.lua.BASE + 'sharecfg/' + name + '.lua', p)
    return wp.lua.read_lua(p)
STR, TRANS, NODE, BP, BPS = (cfg(n) for n in ('ship_data_strengthen', 'ship_data_trans', 'transform_data_template', 'ship_data_blueprint', 'ship_strengthen_blueprint'))

def _mount(tp, q, count=None, add=(0, 0, 0)):
    base = count or q['base_list']
    return [[tp[f'equip_{n + 1}'], base[n], round((q['equipment_proficiency'][n] + add[n]) * 100)] for n in range(3)]
def _growth(q): return [[q['attrs'][n], q['attrs_growth'][n], q['attrs_growth_extra'][n]] for n in COLS]

def build(i, tp, kr):
    """i = 한계돌파를 끝낸 함선 번호. 반환: s 성장, e 강화·개발, m 칸, kind, r 개조(있으면 {s, m, a})"""
    t, q = tp[i], kr[i]; g = str(t['group_type'])
    out = {'s': _growth(q), 'e': [0] * 6, 'm': _mount(t, q)}
    if g in BP:
        b = BP[g]; add = {k: 0 for k in KEYS}; prof, count = [0, 0, 0], None
        for k, n in MOD.items():
            if k in add: add[k] += sum(BPS[str(x)]['effect'][n] for x in b['strengthen_effect']) / b['attr_exp'][n]
        for x in [*b['strengthen_effect'], *b['fate_strengthen']]:
            x = BPS[str(x)]
            if x.get('special') != 1: continue
            for k, v in x['effect_attr'] or []:
                if k in add: add[k] += v
            if x['lv'] <= len(b['strengthen_effect']):
                if x['effect_equipment_proficiency']:
                    n, v = x['effect_equipment_proficiency']; prof[n - 1] += v
                count = x['effect_base'] or count
        return {**out, 'kind': 'dev', 'e': [int(add[k] + 1e-6) for k in KEYS], 'm': _mount(t, q, count, prof)}
    if g.startswith('97') and len(g) == 6: return {**out, 'kind': 'meta'}
    d = STR.get(str(t['strengthen_id']))
    if d: out['e'] = [d['durability'][MOD[k]] if k in MOD else 0 for k in KEYS]
    if g in TRANS:
        nodes = [NODE[str(n)] for col in TRANS[g]['transform_list'] for _, n in col]
        replaced = {x for n in nodes for x in n['edit_trans']}
        new, add, prof = i, {k: 0 for k in KEYS}, [0, 0, 0]
        for n in nodes:
            for a, b in n['ship_id']:
                if str(a) == i and str(b) in kr: new = str(b)
            if n['id'] in replaced: continue
            for e in n['effect'][:n['max_level']]:
                for k, v in e.items():
                    if k in add: add[k] += v
                    elif k.startswith('equipment_proficiency_'): prof[int(k[-1]) - 1] += v
        out.update(kind='kai', r={'s': _growth(kr[new]), 'm': _mount(tp.get(new, t), kr[new], None, prof), 'a': [add[k] for k in KEYS]})
    return out

def final_mount(x): return x['r']['m'] if 'r' in x else x['m']
