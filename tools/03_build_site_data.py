"""사이트용 데이터·이미지 생성.

입력
  tools/source/ships.json, gears.json   ← 02_build_ectl_data.py 결과 (ECTL 원본 데이터)
  tools/source/tr_ships.json             ← 역할(한국어) + 리뷰 번역
  ECTL 저장소 build 폴더                  ← 이미지 (static/media + JS 안의 base64 이미지)
  AzurLaneTools/AzurLaneData (KR/EN)     ← 한글 함선명 (자동 다운로드)
  AzurAPI 구버전 ships.json              ← 한글명 보조 (자동 다운로드)

출력 (사이트 루트 기준)
  data/ships.json, data/ships.js, data/id_map.json
  img/ships/<id>.png, img/gears/<gear>.png, img/ui/*.png

사용법
  python tools/03_build_site_data.py <ECTL build 폴더 (static/ 가 있는 곳)> <names.json 경로>
  예) python tools/03_build_site_data.py /tmp/ectl/src /tmp/work/names.json
  names.json 은 01_extract_bundle.py 가 만든 것 (모듈 id → 파일명 매핑)
"""
import json, os, re, sys, shutil, base64, glob, unicodedata, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'tools', 'source')
CACHE = os.path.join(ROOT, 'tools', '.cache')
ECTL, NAMES = sys.argv[1], sys.argv[2]
MEDIA = os.path.join(ECTL, 'static', 'media')

NATION_KO = {'Universal':'공용','Eagle Union':'이글 유니온','Sakura Empire':'사쿠라 엠파이어','Royal Navy':'로열 네이비','Iron Blood':'메탈 블러드',
  'Iris Libre':'아이리스 리브레','Northern Parliament':'노스 유니온','Sardegna Empire':'사르데냐 엠파이어','Tempesta':'템페스타',
  'Atelier Ryza':'라이자의 아틀리에','SSSS':'SSSS(그리드맨)','Dragon Empery':'이스트 글림','To LOVE-Ru':'To LOVE루',
  'Atelier Yumia':'유미아의 아틀리에','Senran Kagura':'섬란 카구라','Kingdom of Tulipa':'튤리파 왕국','Hololive':'홀로라이브',
  'KizunaAI':'키즈나 아이','Iris Orthodoxy':'아이리스 정교국','Vichya Dominion':'비시아','META':'META',
  'Venus Vacation':'비너스 배케이션','Neptunia':'넵튠 시리즈','The Idolmaster':'아이돌마스터',
  'BLACK★ROCK SHOOTER (Nation)':'블랙★록 슈터'}

# 자동 매칭이 안 되거나 게임 데이터에 중국어로 들어 있는 이름 — 직접 입력 (인게임 표기와 다르면 여기서 수정)
MANUAL_KO = {
  'Fubuki (Senran Kagura)':'후부키 (섬란 카구라)', 'Kaga (Battleship)':'카가 (전함)', 'Kongou µ':'콩고(μ장비)',
  'Formidable µ':'포미더블(μ장비)', 'Ookami Mio':'오오카미 미오', 'Kasumi (Venus Vacation)':'카스미 (비너스 버케이션)',
  'Prinz Eugen µ':'프린츠 오이겐(μ장비)', 'Noshiro µ':'노시로(μ장비)', 'Boise µ':'보이시(μ장비)',
  'Enterprise (Royal Navy)':'엔터프라이즈 (로열 네이비)', 'Neptune (Neptunia)':'넵튠', 'Le Téméraire µ':'르 테메레르(μ장비)',
  'BLACK★ROCK SHOOTER':'블랙★록 슈터', 'DEAD MASTER':'데드 마스터', 'Evertsen':'에버트센', 'Amity':'애미티',
  'Roon':'론',  # 영문명 정규화 시 Roon µ 와 충돌해서 μ장비 이름이 붙는 문제
}

URLS = {
  'kr_stats.json':'https://raw.githubusercontent.com/AzurLaneTools/AzurLaneData/main/KR/sharecfgdata/ship_data_statistics.json',
  'en_stats.json':'https://raw.githubusercontent.com/AzurLaneTools/AzurLaneData/main/EN/sharecfgdata/ship_data_statistics.json',
  'azurapi_old.json':'https://raw.githubusercontent.com/AzurAPI/azurapi-js-setup/master/ships.json',
}

def fetch(name):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        print('download', name); urllib.request.urlretrieve(URLS[name], p)
    return json.load(open(p, encoding='utf-8'))

def norm_en(s):
    s = s.replace('µ', 'mu').replace('μ', 'mu')
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]', '', s.lower())

def slug(x):
    x = x.replace('µ', ' mu').replace('μ', ' mu')
    x = unicodedata.normalize('NFKD', x).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', x).strip('-')

# ---------- 한글 이름 ----------
def korean_names(ships):
    kr, en, old = fetch('kr_stats.json'), fetch('en_stats.json'), fetch('azurapi_old.json')
    m = {}
    for i, v in en.items():
        if i in kr and kr[i].get('name'):
            m.setdefault(norm_en(v['name']), kr[i]['name'].strip())
    for v in old:
        k = v['names'].get('kr')
        if k and re.search('[가-힣]', k):
            m.setdefault(norm_en(v['names']['en']), k)
    res, miss = {}, []
    for s in ships:
        if s['name'] in MANUAL_KO: res[s['id']] = MANUAL_KO[s['name']]; continue
        k = m.get(norm_en(s['name']))
        if k and not re.search(r'[一-鿿぀-ヿ]', k): res[s['id']] = k
        else: miss.append(s['name']); res[s['id']] = s['name']
    if miss: print('!! 한글명 없음 → 영문으로 둠, MANUAL_KO에 추가하세요:', miss)
    return res

# ---------- 이미지 ----------
def media_index():
    base = {}
    for f in os.listdir(MEDIA):
        mm = re.match(r'(.+)\.[0-9a-f]{20}\.png$', f)
        if mm: base[mm.group(1)] = os.path.join(MEDIA, f)
    # 10KB 이하 이미지는 webpack이 JS 안에 base64로 넣어둠
    names = json.load(open(NAMES, encoding='utf-8'))
    inline = {}
    for f in glob.glob(os.path.join(ECTL, 'static', 'js', '*.js')):
        t = open(f, encoding='utf-8').read()
        for mm in re.finditer(r'(\d+):\(?\w+\)?=>\{(?:"use strict";)?\w+\.exports="data:image/png;base64,([A-Za-z0-9+/=]+)"\}', t):
            for nm in names.get(mm.group(1), []): inline[nm[:-4]] = mm.group(2)
    return base, inline

def put(key, dest, base, inline):
    if key in base: shutil.copy(base[key], dest); return True
    if key in inline: open(dest, 'wb').write(base64.b64decode(inline[key])); return True
    return False

UI_KEYS = {'antiair','armor','aug','boss','fast','firepower','flag','flag_inverse','heal','mobs','tank','4s','5s',
           'dd','cl','ca','cb','bb','bc','bbv','bm','cv','cvl','ar','ae','ss','ssv'}

def main():
    ships = json.load(open(os.path.join(SRC, 'ships.json'), encoding='utf-8'))
    gears = json.load(open(os.path.join(SRC, 'gears.json'), encoding='utf-8'))
    tr = json.load(open(os.path.join(SRC, 'tr_ships.json'), encoding='utf-8'))
    ko = korean_names(ships)
    base, inline = media_index()

    for d in ['ships', 'gears', 'ui']: os.makedirs(os.path.join(ROOT, 'img', d), exist_ok=True)
    idmap, out, miss = {}, [], []
    for s in ships:
        g = slug(s['id'])
        assert g not in idmap.values(), f'id 충돌: {g}'
        idmap[s['id']] = g
        if not put(s['id'] + 'icon', os.path.join(ROOT, 'img', 'ships', g + '.png'), base, inline): miss.append(s['id'])
        out.append({'id': g, 'ko': ko[s['id']], 'en': s['name'], 'code': s['code'],
                    'nation': NATION_KO.get(s['nation'], s['nation']), 'rarity': s['rarity'],
                    'tier': s['tiername'].replace('Tier ', ''), 't': int(s['tier']), 'o': int(s['order']),
                    'kai': s['kai'] in (True, 'True'), 'role': tr.get(s['id'], {}).get('role', '')})
    gmiss = [k for k in gears if not put(k, os.path.join(ROOT, 'img', 'gears', k + '.png'), base, inline)]
    for k in UI_KEYS: put(k, os.path.join(ROOT, 'img', 'ui', k + '.png'), base, inline)
    if miss or gmiss: print('!! 이미지 없음 — 함선:', miss, '장비:', gmiss)

    D = os.path.join(ROOT, 'data'); os.makedirs(D, exist_ok=True)
    txt = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(D, 'ships.json'), 'w', encoding='utf-8').write(txt)
    open(os.path.join(D, 'ships.js'), 'w', encoding='utf-8').write('window.SHIPS=' + txt + ';')
    json.dump(idmap, open(os.path.join(D, 'id_map.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'함선 {len(out)} · 장비 이미지 {len(gears) - len(gmiss)}/{len(gears)}')

if __name__ == '__main__':
    main()
