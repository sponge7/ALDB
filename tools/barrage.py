"""전탄 발사(특수 탄막) 해석: 스킬 번호 → 발동 조건과 탄 목록. 09_build_sim.py에서 사용.

게임 데이터(gamecfg/buff, gamecfg/skill, barrage_template)를 따라감. 없는 파일은 tools/.cache/lua/skill 에 자동 다운로드.
조건에 따라 갈리는 탄막은 '아무 조건도 안 갖춘 기본 상태'를 고름 (전용 특수장비, 개조 스킬 등으로 강화된 탄막은 제외).
"""
import os, re, urllib.request

import weapons as wp

DIR = os.path.join(wp.lua.CACHE, 'lua', 'skill')
URL = wp.lua.BASE + 'gamecfg/'

def read(kind, i):
    p = os.path.join(DIR, f'{kind}_{i}.lua')
    if not os.path.exists(p):
        os.makedirs(DIR, exist_ok=True)
        try: data = urllib.request.urlopen(f'{URL}{kind}/{kind}_{i}.lua', timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code != 404: raise
            data = b'return { effect_list = {} }'   # 버프만 있고 스킬은 없는 번호
        open(p, 'wb').write(data)
    t = open(p, encoding='utf-8').read()
    return wp.lua.parse(t, t.index('return') + 6)[0]

def _barrages():
    out = {}
    for n in ('barrage_template', 'barrage_template_2', 'barrage_template_3'):
        p = os.path.join(wp.lua.CACHE, 'lua', n + '.lua')
        if not os.path.exists(p): print('download', n); urllib.request.urlretrieve(wp.lua.BASE + 'sharecfgdata/' + n + '.lua', p)
        t = open(p, encoding='utf-8').read().replace('= ture', '= nil')   # 원본 오타
        out.update({m.group(1): wp.lua.parse(t, m.end())[0] for m in re.finditer(r'^\t?(?:_G\.)?pg\.base\.\w+\[(\d+)\] = ', t, re.M)})
    return out
BR = _barrages()
BL = {**wp.B, **wp.read('bullet_template_3')}

def base_branch(effects, gun=None):
    """조건이 붙은 효과 중 기본 상태만 남김. gun='CL'이면 장비에 따라 갈릴 때 경순 주포 쪽을 고름"""
    labels = [e['arg_list'].get('label') or [] for e in effects if isinstance(e.get('arg_list'), dict) and e['arg_list'].get('check_weapon')]
    pick = next((n for n, l in enumerate(labels) if gun in l), 0); n = -1
    out = []
    for e in effects:
        a = e['arg_list'] if isinstance(e.get('arg_list'), dict) else {}
        if a.get('ship_tag_list') and a.get('minTargetNumber'): continue       # 강화 조건을 갖췄을 때만
        if a.get('check_weapon'):                                              # 장비에 따라 갈림
            n += 1
            if n != pick: continue
        if a.get('ship_type_list') and 'maxTargetNumber' in a: continue        # 르 테리블: 구축함이 자기뿐일 때
        out.append((e, a))
    return out

def resolve(buff, gun=None):
    """→ {'count': 주포 공격 횟수 또는 None, 'sub': 잠수함식 발동, 'fire': [(무기 id, 비율, 대상 지정)], 'other': 해석 못 한 효과}"""
    r = {'count': None, 'sub': False, 'fire': [], 'other': []}
    seen = set()
    def walk(kind, i, share):
        if (kind, i) in seen: return
        seen.add((kind, i))
        eff = read(kind, i)['effect_list']
        if not eff: return
        counts = {a.get('countType'): a['countTarget'] for e, a in base_branch(eff, gun) if e['type'] == 'BattleBuffCount' and 'countTarget' in a and 'onFire' in (e.get('trigger') or [])}
        for e, a in base_branch(eff, gun):
            s = share
            if e['type'] == 'BattleBuffCount':
                if a.get('countType') in counts and r['count'] is None: r['count'] = a['countTarget']
                continue
            if str(e.get('trigger')).find('onSubmarine') >= 0: r['sub'] = True
            if a.get('countType') in counts and r['count'] and counts[a['countType']] != r['count']: s = share * r['count'] / counts[a['countType']]   # Z52: 20회마다 추가
            if e['type'] == 'BattleSkillFire' and a.get('weapon_id'): r['fire'].append((a['weapon_id'], s, e.get('target_choise'), a.get('attack_attribute_convert')))
            elif e['type'] in ('BattleBuffCastSkill', 'BattleBuffCastSkillRandom') and a.get('skill_id') and not a.get('rant'): walk('skill', a['skill_id'], s)
            elif e['type'] in ('BattleBuffAddBuff', 'BattleSkillAddBuff') and a.get('buff_id') and not a.get('rant'): walk('buff', a['buff_id'], s)
            else: r['other'].append((e['type'], {k: v for k, v in a.items() if k not in ('target', 'countType')}))
    walk('buff', buff, 1)
    return r

def shells(fire):
    """탄 묶음 [(무기, 탄, 탄막, 발수)]"""
    w = wp.full(wp.W, fire[0])
    for u, v in zip(w['bullet_ID'], w['barrage_ID']):
        b = wp.full(BR, v)
        yield w, wp.full(BL, u), b, (b['primal_repeat'] + 1) * (b['senior_repeat'] + 1)
