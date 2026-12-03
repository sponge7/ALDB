"""대미지 시뮬레이터(sim.html)에서 장비를 고르면 채워 줄 숫자: data/sim.js  (window.SIM = [...])

사용법: python tools/09_build_sim.py   (06 다음에 실행)
항목: id, ko(이름), type, attr(1 포격 · 2 뇌장 · 4 항공), t = 장전 100일 때 간격(초) [중간 강화, 최고 강화], v = 연사 시간(초),
      lv = [중간, 최고 강화], w = 무장 [이름, 발수, [중간 강화, 최고 강화의 1발 대미지], [보정%], 스탯 효율%, [장갑별 효율%]]
대공포·대잠 무장은 계산식이 달라서 뺌. 발수를 모르는 무장이 있는 장비도 뺌.
"""
import json, os, re, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import weapons as wp
def load(*p): return json.load(open(os.path.join(HERE, 'source', *p), encoding='utf-8'))

KIND = ['구축 주포', '경순 주포', '중순 주포', '대순 주포', '전함 주포', '잠수함 함포', '어뢰', '잠수함 어뢰', '미사일', '전투기', '폭격기', '뇌격기', '수상기']

def main():
    t = open(os.path.join(ROOT, 'data', 'gears.js'), encoding='utf-8').read()
    site = json.loads(t[t.index('{'):t.rindex('}') + 1])
    src = {**load('gears.json'), **load('extra_gears.json')}
    out, skip, bad = [], [], []
    for g, x in site.items():
        if x['type'] not in KIND: continue
        v = src.get(g, {})
        if g.startswith('new_'):
            ic = g[4:]
            e = ic if ic in wp.E and int(ic) in NEW_DEX else next(k for k, q in wp.E.items() if str(q.get('icon')) == ic and not q.get('base'))
        else: e = wp.find(v['BaseID'], v['Image'], [x.get('ko')])
        if not e or not wp.at(e, 0).get('weapon_id'): skip.append(x.get('ko') or x['en']); continue
        lv = wp.levels(e)
        main_w = [wp.full(wp.W, wp.at(e, l)['weapon_id'][0]) for l in lv]
        rows = []
        if x['type'] in KIND[9:]:
            drop = [w for w in wp.loadout(e) if not w['gun']]
            if not drop or not all(w['n'] for w in drop): skip.append(x.get('ko') or x['en']); continue
            for w in drop:
                q = wp.full(wp.W, w['id'])
                rows.append([w['name'], w['n'], w['dmg'][1:], w['coef'][1:], q['attack_attribute_ratio'], wp.bullet(q)['mods']])
                assert q['attack_attribute'] == 4, g
            attr = 4
        else:
            if not main_w[0].get('damage'): skip.append(x.get('ko') or x['en']); continue
            attr = main_w[0]['attack_attribute']
            rows.append(['', wp.shots(e), [w['damage'] for w in main_w], [w['corrected'] for w in main_w], main_w[0]['attack_attribute_ratio'], wp.bullet(main_w[0])['mods']])
        sec = [round(wp.seconds(w['reload_max']), 3) for w in main_w]
        vol = float(v.get('VolleyTime') or 0) if attr != 4 else 0
        out.append({'id': g, 'ko': x.get('ko') or x['en'], 'type': x['type'], 'attr': attr, 'lv': lv, 't': sec, 'v': vol, 'w': rows})
        # 장비도감의 표기 DPS와 같은 값이 나오는지 확인
        dps = sum(r[1] * r[2][1] * r[3][1] / 100 for r in rows) / (sec[1] + vol)
        if x.get('d') and abs(dps - x['d']) > 0.1: bad.append((x.get('ko'), round(dps, 1), x['d']))
    out.sort(key=lambda x: (KIND.index(x['type']), x['ko']))
    names = [x['ko'] for x in out]
    for x in out:   # 이름이 같은 장비는 종류를 붙여 구분
        if names.count(x['ko']) > 1: x['ko'] += f" ({x['type']})"
    for n in {x['ko'] for x in out}:   # 종류까지 같으면 별 개수
        same = [x for x in out if x['ko'] == n]
        if len(same) > 1:
            for x in same: x['ko'] += f" ★{site[x['id']]['star']}"
    txt = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(ROOT, 'data', 'sim.js'), 'w', encoding='utf-8').write('window.SIM=' + txt + ';')
    print(f'장비 {len(out)} · {len(txt.encode()) // 1024}KB'); print('뺀 장비:', skip); print('!! 표기 DPS와 다름:', bad)
    names = [x['ko'] for x in out]; print('이름 겹침:', sorted({n for n in names if names.count(n) > 1}))

# 07_new_gears.py의 DEX: 그림 번호가 아니라 게임 장비 id로 된 것
NEW_DEX = [int(n) for n in re.findall(r'\d+', re.search(r'^DEX = \[(.*?)\]', open(os.path.join(HERE, '07_new_gears.py'), encoding='utf-8').read(), re.M).group(1))]
if __name__ == '__main__': main()
