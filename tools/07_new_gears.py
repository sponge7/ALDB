"""ECTL에 아직 없는 신규 장비: tools/source/new_gears.json, img/gears/<id>.png

사용법: python tools/07_new_gears.py   (04, 06 전에 실행)
- 어느 장비가 몇 기인지는 게임 화면으로 확인해서 아래 NEW에 직접 적음
- 추천 순위가 없으므로 04가 장착 가능한 슬롯에 '신규'로 넣음
"""
import importlib.util, json, os, sys, urllib.request

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import weapons as wp
def mod(name, file):
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, file)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
d, lua = mod('detail', '04_build_detail.py'), mod('lua', '00_update_game_data.py')

NEW = {'장비 연구 (9기)': [49080, 11280, 24420, 35280, 51400, 5680]}
# 게임 데이터에는 있지만 획득처를 모르는 새 장비: 함선 추천에는 넣지 않고 장비도감에만 (게임 장비 id)
DEX = [31320, 48060, 22300, 22320, 90640, 90660, 85820, 85840, 85860, 85880, 151140, 151160, 151180, 151200, 151220, 151240, 151260, 151280, 151300]
TYPE = {1:'구축 주포', 2:'경순 주포', 3:'중순 주포', 4:'전함 주포', 5:'어뢰', 6:'대공포', 7:'전투기', 8:'뇌격기', 9:'폭격기', 10:'설비'}
NATION = {0:'공용', 96:'템페스타', 1:'이글 유니온', 2:'로열 네이비', 3:'사쿠라 엠파이어', 4:'메탈 블러드', 5:'이스트 글림', 6:'사르데냐 엠파이어', 7:'노스 유니온', 8:'아이리스 리브레', 9:'비시아'}
AMMO = {1:'철갑탄', 2:'고폭탄', 3:'통상탄', 7:'반철갑탄'}   # 게임의 탄종 번호. 어뢰·함재기는 이 번호로 구분되지 않음
ATTR = {'cannon':'포격', 'torpedo':'뇌장', 'air':'항공', 'antiaircraft':'대공', 'hit':'명중', 'durability':'내구', 'dodge':'기동', 'reload':'장전', 'luck':'행운', 'raid_distance':'작전 범위', 'antisub':'대잠', 'speed':'항속'}

def main():
    E = lua.read_lua(os.path.join(d.ROOT, 'tools', '.cache', 'lua', 'equip_data_statistics.lua'))
    sk, names = d.fetch('kr_skills.json'), d.fetch('kr_name_code.json')
    out = []
    for get, icons in [*NEW.items(), (None, DEX)]:
        for ic in icons:
            i = str(ic) if get is None else next(k for k, v in E.items() if str(v.get('icon')) == str(ic) and not v.get('base'))
            e, top = E[i], E.get(str(int(i) + 10), {})   # +10강
            st = []
            for n in (1, 2, 3):
                a, v = e.get(f'attribute_{n}'), e.get(f'value_{n}')
                if a and v and str(v) != '0':
                    w = top.get(f'value_{n}') or v
                    st.append([ATTR.get(a, a), f'{v}' if str(w) == str(v) else f'{v} → {w}'])
            if e.get('damage'): st.append(['대미지', f"{e['damage']} → {top.get('damage') or e['damage']}".replace(' x ', '×').replace('<[WAVE]>', '')])
            if e.get('speciality') and not str(e['speciality']).startswith('<') and e['speciality'] != '없음': st.append(['특성', e['speciality']])
            plane = e['type'] in (7, 8, 9, 12, 15)
            if e['type'] != 10:
                w0, w1 = (wp.full(wp.W, wp.at(i, l)['weapon_id'][0]) for l in (0, wp.levels(i)[0]))
                st.append(['출격 간격' if plane else '발사 간격', f"{wp.num(wp.seconds(w0['reload_max']))} → {wp.num(wp.seconds(w1['reload_max']))}초"])
                if plane:   # 장갑별 효율·탄속·폭발 범위는 plane_rows가 넣음
                    drop = [x for x in wp.loadout(i) if not x['gun']]
                    if e['type'] == 9 and drop and wp.bullet(wp.full(wp.W, drop[0]['id']))['type'] == 3: st.append(['탄종', '스킵 폭탄 (어뢰형)'])
                    st += wp.plane_rows(i)
                else:
                    q = wp.bullet(w1); mods = None if e['type'] == 6 else q['mods']
                    st.append(['탄종', '어뢰' if e['type'] == 5 else AMMO.get(e['ammo'], '통상탄')])
                    st.append(['장갑별 효율', wp.mods_text(mods) if mods else '해당 없음 (적 함재기를 공격)'])
                    if mods: st.append(['탄속', str(q['speed'])])
                    if mods and q['area']: st.append(['폭발 범위', str(q['area'])])
                    st += [wp.coef_row(i), ['사거리', (f"{w0['min_range']}~" if w0.get('min_range') else '') + str(w0['range'])], ['발사각', f"{w0['angle']}°"]] + wp.gun_rows(i, 0, mods)
                if e['type'] <= 4: next(x for x in st if x[0] == '표기 DPS')[1] += ' (연사 시간 자료가 없어 실제보다 높을 수 있음)'
            fx = [{'name': d.clean(sk[str(x[0])]['name'], names), 'desc': d.clean(d.skill_text(sk[str(x[0])]), names)}
                  for x in e.get('skill_id') or [] if str(x[0]) in sk]
            gid, ico = f'new_{ic}', e['icon']
            out.append({'id': gid, 'ko': ' '.join(e['name'].split()), 'kind': e['type'], 'ships': sorted(set(e['part_main']) | set(e['part_sub'])),
                        'get': get, **({'dex': 1} if get is None else {}), 'info': {'type': TYPE[e['type']], 'nation': NATION.get(e['nationality'], '콜라보'), 'star': e['rarity'], 'lv': wp.levels(i)[0] or 10, 'stats': st, **({'note': n} if (n := wp.plane_notes(i, {7: 'fighter', 8: 'torpedo'}.get(e['type'], '')) if plane else wp.torpedo_notes(i) if e['type'] in (5, 13) else []) else {}), 'fx': fx, 'get': [get] if get else []}})
            p = os.path.join(d.ROOT, 'img', 'gears', gid + '.png')
            if not os.path.exists(p):
                data = urllib.request.urlopen(f'{d.FERNANDO}images/equipment/{ico}.png', timeout=60).read()
                assert data[1:4] == b'PNG'
                open(p, 'wb').write(data)
    json.dump(out, open(os.path.join(HERE, 'source', 'new_gears.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for x in out: print(x['id'], x['ko'], x['kind'], x['ships'], json.dumps(x['info'], ensure_ascii=False))

if __name__ == '__main__': main()
