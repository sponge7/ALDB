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
TYPE = {1:'구축 주포', 2:'경순 주포', 3:'중순 주포', 4:'전함 주포', 5:'어뢰', 6:'대공포', 7:'전투기', 8:'뇌격기', 9:'폭격기', 10:'설비'}
NATION = {1:'이글 유니온', 2:'로열', 3:'중앵', 4:'철혈', 5:'동황', 6:'사디아', 7:'북방연합', 8:'자유 아이리스', 9:'비시아'}
ATTR = {'cannon':'포격', 'torpedo':'뇌장', 'air':'항공', 'antiaircraft':'대공', 'hit':'명중', 'durability':'내구', 'dodge':'기동', 'reload':'장전'}

def main():
    E = lua.read_lua(os.path.join(d.ROOT, 'tools', '.cache', 'lua', 'equip_data_statistics.lua'))
    sk, names = d.fetch('kr_skills.json'), d.fetch('kr_name_code.json')
    out = []
    for get, icons in NEW.items():
        for ic in icons:
            i = next(k for k, v in E.items() if str(v.get('icon')) == str(ic) and not v.get('base'))
            e, top = E[i], E.get(str(int(i) + 10), {})   # +10강
            st = []
            for n in (1, 2, 3):
                a, v = e.get(f'attribute_{n}'), e.get(f'value_{n}')
                if a and v and str(v) != '0':
                    w = top.get(f'value_{n}') or v
                    st.append([ATTR.get(a, a), f'{v}' if str(w) == str(v) else f'{v} → {w}'])
            if e.get('damage'): st.append(['대미지', f"{e['damage']} → {top.get('damage') or e['damage']}".replace(' x ', '×')])
            if e.get('speciality') and not str(e['speciality']).startswith('<') and e['speciality'] != '없음': st.append(['특성', e['speciality']])
            w0, w1 = (wp.full(wp.W, wp.at(i, l)['weapon_id'][0]) for l in (0, wp.levels(i)[0]))
            plane = e['type'] in (7, 8, 9, 12, 15)
            st.append(['출격 간격' if plane else '발사 간격', f"{wp.num(wp.seconds(w0['reload_max']))} → {wp.num(wp.seconds(w1['reload_max']))}초"])
            if plane: st += wp.plane_rows(i)
            else: st += [wp.coef_row(i), ['사거리', (f"{w0['min_range']}~" if w0.get('min_range') else '') + str(w0['range'])], ['발사각', f"{w0['angle']}°"]] + wp.gun_rows(i)
            if e['type'] <= 4: st[-1][1] += ' (연사 시간 자료가 없어 실제보다 높을 수 있음)'
            fx = [{'name': d.clean(sk[str(x[0])]['name'], names), 'desc': d.clean(d.skill_text(sk[str(x[0])]), names)}
                  for x in e.get('skill_id') or [] if str(x[0]) in sk]
            gid = f'new_{ic}'
            out.append({'id': gid, 'ko': ' '.join(e['name'].split()), 'kind': e['type'], 'ships': sorted(set(e['part_main']) | set(e['part_sub'])),
                        'get': get, 'info': {'type': TYPE[e['type']], 'nation': NATION[e['nationality']], 'star': e['rarity'], 'lv': 10, 'stats': st, 'fx': fx, 'get': [get]}})
            p = os.path.join(d.ROOT, 'img', 'gears', gid + '.png')
            if not os.path.exists(p):
                data = urllib.request.urlopen(f'{d.FERNANDO}images/equipment/{ic}.png', timeout=60).read()
                assert data[1:4] == b'PNG'
                open(p, 'wb').write(data)
    json.dump(out, open(os.path.join(HERE, 'source', 'new_gears.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for x in out: print(x['id'], x['ko'], x['kind'], x['ships'], json.dumps(x['info'], ensure_ascii=False))

if __name__ == '__main__': main()
