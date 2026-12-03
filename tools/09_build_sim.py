"""대미지 시뮬레이터(sim.html)용 숫자: data/sim.js  (window.SIM = 장비, window.SIM_SHIPS = 함선)

사용법: python tools/09_build_sim.py   (06 다음에 실행)
장비: id, ko(이름), type, k(게임의 장비 종류 번호), attr(1 포격 · 2 뇌장 · 4 항공), v = 연사 시간(초),
      아래는 강화 0단계부터 차례로 적은 목록(값이 모두 같으면 하나만)
      t = 장전 100일 때 간격(초), add = 장비가 올려 주는 스탯 {포격 0·뇌장 1·항공 2·장전 3·명중 4·운 5: 목록},
      w = 무장 [이름, 발수, 1발 대미지, 보정%, 스탯 효율%, [장갑별 효율%]]
      max = 최고 강화
함선: id → s = [포격, 뇌장, 항공, 장전, 명중, 운]의 [기본값, 성장, 100레벨 이후 성장], m = 1~3번 칸 [[장착 가능한 종류], 무장·기체 수, 효율%]
      한계돌파 완료 기준. 강화(스탯)·호감도·함대 기술·개조·개발 보너스는 별도 자료라 빠져 있음
대공포·대잠 무장은 계산식이 달라서 뺌. 발수를 모르는 무장이 있는 장비도 뺌.
"""
import importlib.util, json, os, re, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import weapons as wp
def load(*p): return json.load(open(os.path.join(HERE, 'source', *p), encoding='utf-8'))

KIND = ['구축 주포', '경순 주포', '중순 주포', '대순 주포', '전함 주포', '잠수함 함포', '어뢰', '잠수함 어뢰', '미사일', '전투기', '폭격기', '뇌격기', '수상기']

def short(v): return v[0] if len(set(v)) == 1 else v
ADD = {'cannon':0, 'torpedo':1, 'air':2, 'reload':3, 'hit':4, 'luck':5}
def added(e, top):
    """장비가 함선에 더해 주는 스탯 (강화 단계별)"""
    out = {}
    for n in (1, 2, 3):
        a = wp.at(e, 0).get(f'attribute_{n}')
        if a in ADD: out[ADD[a]] = short([int(wp.at(e, l).get(f'value_{n}') or 0) for l in range(top + 1)])
    return out

def ships():
    s = importlib.util.spec_from_file_location('detail', os.path.join(HERE, '04_build_detail.py')); d = importlib.util.module_from_spec(s); s.loader.exec_module(d)
    tp, kr, en = (d.fetch(n) for n in ['kr_template.json', 'kr_stats.json', 'en_stats.json'])
    best, by_en, by_ko = d.game_groups(tp, kr, en)
    out = {}
    for x in d.load('data', 'ships.json'):
        i = best[next(iter(d.match_group(x, tp, best, by_en, by_ko)))]; q = kr[i]
        out[x['id']] = {'s': [[q['attrs'][n], q['attrs_growth'][n], q['attrs_growth_extra'][n]] for n in (1, 2, 4, 5, 7, 10)],
                        'm': [[tp[i][f'equip_{n + 1}'], q['base_list'][n], round(q['equipment_proficiency'][n] * 100)] for n in range(3)]}
    return out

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
        top = wp.levels(e)[1]; every = range(top + 1)
        main_w = [wp.full(wp.W, wp.at(e, l)['weapon_id'][0]) for l in every]
        rows = []
        if x['type'] in KIND[9:]:
            drop = [w for w in wp.loadout(e) if not w['gun']]
            if not drop or not all(w['n'] for w in drop): skip.append(x.get('ko') or x['en']); continue
            for k, w in [(k, w) for k, w in enumerate(wp.loadout(e)) if not w['gun']]:
                q = wp.full(wp.W, w['id'])
                ws = [wp.full(wp.W, wp.at(e, l)['ammo_info'][k][1]) for l in every]
                rows.append([w['name'], w['n'], [z['damage'] for z in ws], [z.get('corrected', 100) for z in ws], q['attack_attribute_ratio'], wp.bullet(q)['mods']])
                assert q['attack_attribute'] == 4, g
            attr = 4
        else:
            if not main_w[0].get('damage'): skip.append(x.get('ko') or x['en']); continue
            attr = main_w[0]['attack_attribute']
            rows.append(['', wp.shots(e), [w['damage'] for w in main_w], [w['corrected'] for w in main_w], main_w[0]['attack_attribute_ratio'], wp.bullet(main_w[0])['mods']])
        sec = [round(wp.seconds(w['reload_max']), 3) for w in main_w]
        vol = float(v.get('VolleyTime') or 0) if attr != 4 else 0
        # 장비도감의 표기 DPS(최고 강화)와 같은 값이 나오는지 확인
        dps = sum(r[1] * r[2][-1] * r[3][-1] / 100 for r in rows) / (sec[-1] + vol)
        if x.get('d') and abs(dps - x['d']) > 0.1: bad.append((x.get('ko'), round(dps, 1), x['d']))
        out.append({'id': g, 'ko': x.get('ko') or x['en'], 'type': x['type'], 'k': wp.at(e, 0)['type'], 'attr': attr, 'max': top, 't': short(sec), 'v': vol,
                    'add': added(e, top), 'w': [[n, c, short(dm), short(co), ra, mo] for n, c, dm, co, ra, mo in rows]})
    out.sort(key=lambda x: (KIND.index(x['type']), x['ko']))
    names = [x['ko'] for x in out]
    for x in out:   # 이름이 같은 장비는 종류를 붙여 구분
        if names.count(x['ko']) > 1: x['ko'] += f" ({x['type']})"
    for n in {x['ko'] for x in out}:   # 종류까지 같으면 별 개수
        same = [x for x in out if x['ko'] == n]
        if len(same) > 1:
            for x in same: x['ko'] += f" ★{site[x['id']]['star']}"
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    sh = ships(); txt = 'window.SIM=' + js(out) + ';\nwindow.SIM_SHIPS=' + js(sh) + ';\n'
    open(os.path.join(ROOT, 'data', 'sim.js'), 'w', encoding='utf-8').write(txt)
    print('함선', len(sh))
    print(f'장비 {len(out)} · {len(txt.encode()) // 1024}KB'); print('뺀 장비:', skip); print('!! 표기 DPS와 다름:', bad)
    names = [x['ko'] for x in out]; print('이름 겹침:', sorted({n for n in names if names.count(n) > 1}))

# 07_new_gears.py의 DEX: 그림 번호가 아니라 게임 장비 id로 된 것
NEW_DEX = [int(n) for n in re.findall(r'\d+', re.search(r'^DEX = \[(.*?)\]', open(os.path.join(HERE, '07_new_gears.py'), encoding='utf-8').read(), re.M).group(1))]
if __name__ == '__main__': main()
