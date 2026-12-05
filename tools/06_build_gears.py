"""장비 상세 데이터 생성: data/gears.js  (window.GEARS = {장비 id: {...}})

입력: tools/source/gears.json (ECTL: 스펙·획득처), 게임 데이터(tools/.cache: 장비 효과 한국어)
사용법: python tools/06_build_gears.py   (04 다음에 실행)
- 스펙의 왼쪽 값은 강화 전, 오른쪽 값은 +10강
- 획득처의 이벤트 이름은 한국 서버 공식 명칭을 확인할 수 없어 영어 그대로 둠
국내 가이드(엑셀)의 파밍 글은 쓰지 않음.
"""
import importlib.util, json, os, re, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import weapons as wp
spec = importlib.util.spec_from_file_location('detail', os.path.join(HERE, '04_build_detail.py'))
d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)

TYPE = {'Augment Module':'특수장비', 'Auxiliary':'설비', 'BB Gun':'전함 주포', 'DD Gun':'구축 주포', 'CA Gun':'중순 주포', 'CL Gun':'경순 주포',
        'CB Gun':'대순 주포', 'SS Gun':'잠수함 함포', 'Torpedo Bomber':'뇌격기', 'Dive Bomber':'폭격기', 'Fighter':'전투기', 'Seaplane':'수상기',
        'ASW Bomber':'대잠기', 'AA Gun':'대공포', 'VT Gun':'대공포 (시한 신관)', 'Torpedo':'어뢰', 'Submarine Torpedo':'잠수함 어뢰',
        'Cargo':'화물', 'Missile':'미사일', 'Depth Charge':'폭뢰', 'Sonar':'설비', 'ASW Helicopter':'대잠기'}
NATION = {'Universal':'공용', 'Eagle Union':'이글 유니온', 'Sakura Empire':'사쿠라 엠파이어', 'Royal Navy':'로열 네이비', 'Iron Blood':'메탈 블러드', 'Iris Libre':'아이리스 리브레',
          'Vichya Dominion':'비시아', 'Northern Parliament':'노스 유니온', 'Sardegna Empire':'사르데냐 엠파이어', 'Dragon Empery':'이스트 글림', 'Tempesta':'템페스타',
          'Iris Orthodoxy':'아이리스 정교국', 'Neptunia':'넵튠 시리즈', 'Hololive':'홀로라이브', 'KizunaAI':'키즈나 아이', 'Venus Vacation':'비너스 배케이션',
          'The Idolmaster':'아이돌마스터', 'SSSS':'SSSS(그리드맨)', 'Date A Live':'데이트 어 라이브', 'Atelier Ryza':'라이자의 아틀리에', 'Senran Kagura':'섬란 카구라', 'META':'META',
          'To LOVE-Ru':'To LOVE루', 'Atelier Yumia':'유미아의 아틀리에', 'Kingdom of Tulipa':'튤리파 왕국', 'BLACK★ROCK SHOOTER':'블랙★록 슈터'}
AMMO = {'HE':'고폭탄', 'AP':'철갑탄', 'AP*':'철갑탄', 'APM':'철갑탄', 'Normal':'통상탄', 'SAP':'반철갑탄', 'Acoustic Homing':'음향 유도', 'Sanshikidan':'삼식탄', 'Beehive':'삼식탄'}
CHAR = {'Lock-On':'조준', 'Bracketing':'협차 사격', 'Normal':'일반', 'Acoustic Homing':'음향 유도', 'Guided':'유도', 'Scattershot':'산탄', 'Barrage':'탄막'}
# (이름, 기본 키, +10강 키, 단위)
STATS = [('내구','Health','HealthMax',''), ('포격','Firepower','FPMax',''), ('뇌장','Torpedo','TorpMax',''), ('항공','Aviation','AvMax',''),
         ('대공','AA','AAMax',''), ('장전','Reload','ReloadMax',''), ('명중','Acc','AccMax',''), ('기동','Evasion','EvasionMax',''),
         ('대잠','ASW','ASWMax',''), ('행운','Luck','LuckMax',''), ('항속','Spd','SpdMax',''), ('산소','Oxygen','OxygenMax','')]

# 획득처 문구: 위에서부터 차례로 적용
RULES = [
  (r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1'), (r'\S*px\|link=\|', ''), ('‎', ''), (r'\s*\n\s*', ' '),
  (r'Blueprints can (?:also )?be (?:obtained|acquired) through Research', '설계도는 장비 연구에서도 획득'),
  (r'(?:Acquired through )?[Rr]esearch (?:only )?\(all series\)', '장비 연구 (전 시즌)'),
  (r'(?:Acquired through )?[Rr]esearch (?:only )?\([Ss]eries ([\d/]+)\)', r'장비 연구 (\1기)'),
  (r'(?:or )?(?:the )?Prototype Shop \(limited to 50 blueprints total\)', '/ 시제품 상점 (설계도 총 50장 한정)'),
  (r'Core Data \(Mo\.\)', '코어 데이터 상점 (월간)'), (r'Core Data \(Ltd\.\)', '코어 데이터 상점 (한정)'),
  (r'Core Data Exchange \((\d+)\)', r'코어 데이터 상점 (\1)'),
  (r'Core (?:Data )?(?:Exchange Shop|Exchange|Shop)|Core Data', '코어 데이터 상점'),
  (r'Any (T\d/T?\d) Tech [Bb]ox', r'모든 \1 장비상자'), (r'Non-Ironblood (T\d/T?\d) Tech Boxes', r'메탈 블러드 제외 \1 장비상자'),
  (r'(T\d/T?\d) Eagle Tech [Bb]ox', r'\1 이글 유니온 장비상자'), (r'(T\d/T?\d) Royal Tech [Bb]ox', r'\1 로열 네이비 장비상자'),
  (r'(T\d/T?\d) Sakura Tech [Bb]ox', r'\1 사쿠라 엠파이어 장비상자'), (r'(T\d/T?\d) Iron ?[Bb]lood Tech [Bb]ox', r'\1 메탈 블러드 장비상자'),
  (r'^Augmentation$', '특수장비 제작'), (r'^Gear Lab$', '장비 개발'),
  (r'Clear the Supply Line Disruption Daily|Supply Line Disruption', '일일 임무 (Supply Line Disruption)'),
  (r'Collection Reward \((.+?) (\d)(?:st|nd|rd) rank\)', r'도감 수집 보상 (\1, \2단계)'),
  (r'Stock equipment on ', '기본 장착 장비: '),
  (r'(?:Milestone [Rr]eward|Reward|Drop) from ', ''), (r'\s*(?:Point Accumulation|individual point) [Rr]eward| Milestones? ?[Rr]ewards?| Point milestonereward| Milestones?\b', ' (포인트 보상)'),
  (r'\s*[Ee]vent ?[Ss]hops?', ' (이벤트 상점)'), (r'\s*[Mm]ission [Rr]eward| Missions\b', ' (임무 보상)'), (r'\s*(?:event shop and )?map drop', ' (해역 드롭)'),
  (r' [Ee]vent reward| reward\b| Special Reward', ' (이벤트 보상)'), (r'Blueprints', '설계도'), (r'[Aa]cquired through ', ''),
  (r'\s+', ' '),
]
# 규칙으로는 문장이 깨지는 것: 이 글자로 시작하면(링크 표시를 뗀 원문 기준) 통째로 바꿈
MANUAL = {
  'Available as Point Accumulation reward during': 'Looking Glass of Fact and Fiction (포인트 보상)',
  'Available from Empyreal Tragicomedy event shop': 'Empyreal Tragicomedy (이벤트 상점, 1000)',
  'Available in Daedalian Hymn': 'Daedalian Hymn (이벤트 상점, D3·SP 드롭), Virtual Tower SP4, Interlude of Illusions HT3·SP',
  'Available through map drop blueprints during Visitors': 'Visitors Dyed in Red 본편·복각 (해역 드롭, 설계도). 설계도는 장비 연구에서도 획득',
  'Drop and event shop in Skybound Oratorio': 'Skybound Oratorio (드롭, 이벤트 상점)',
  'Iris of Light and Dark (D2)': 'Iris of Light and Dark (D2, 이벤트 상점), Skybound Oratorio (D1), Universe in Unison (μSP)',
  'Iris of the Light and the Dark D3': 'Iris of Light and Dark (D3, 이벤트 상점), Crescendo of Polaris SP5, Skybound Oratorio (SP, 이벤트 상점), 코어 데이터 상점 (설계도)',
  'Northern Overture and Khorovod': "Northern Overture·Khorovod of Dawn's Rime (이벤트 상점), Frostfall (포인트 보상, TS3·SP 드롭은 설계도), 코어 데이터 상점",
  'Northern Overture event shop and map drop': "Northern Overture (이벤트 상점, 해역 드롭), Khorovod of Dawn's Rime (해역 드롭), 코어 데이터 상점",
  'Tempesta and the Fountain of Youth event shop, T6': 'Tempesta and the Fountain of Youth (이벤트 상점, T6·SP 드롭, 만쥬 현상금), Tempesta and the Sleeping Sea (이벤트 상점, T6·SP 드롭)',
  'Acquired through Research (Series 2), Tower': '장비 연구 (2기), Tower of Transcendence D3 (해역 드롭)',
  'Acquired through Research (all series), Mirror': '장비 연구 (전 시즌), Mirror Involution, Abyssal Refrain D3 (해역 드롭)',
  'Core Data (Ltd.), "Decryption"': '코어 데이터 상점 (한정), Northern Overture "Decryption" 이벤트',
  'Core Data (Ltd.), Silver Archives': '코어 데이터 상점 (한정), Silver Archives (7일차 보상)',
  'Complete Round 7 of Butt Battle': 'Butt Battle 7라운드 클리어',
  'Visitors Dyed in Red (D3), and': 'Visitors Dyed in Red (D3), Universe in Unison (SP5). 설계도는 장비 연구에서도 획득',
  'Acquired through Angel of the Iris, Research': 'Angel of the Iris, 장비 연구',
  'Clear the Supply Line Disruption Daily': '일일 임무 (Supply Line Disruption)',
  'Acquired in Visitors Dyed in Red and its rerun': 'Visitors Dyed in Red 본편·복각 (이벤트 상점, 2500), 장비 연구 (1/2기)',
  'An Exercise Gone Slightly Wrong and': 'An Exercise Gone Slightly Wrong, Happy Lunar New Year 2023 (드롭)',
  'Available from point exchange during': 'Looking Glass of Fact and Fiction (포인트 교환)',
  'Available from the "Resistance Rally"': 'Looking Glass of Fact and Fiction (미니게임 Resistance Rally)',
  'Letters and Travels event milestone': 'Letters and Travels (포인트 보상)',
  'Scherzo of Iron and Blood event milestone': 'Scherzo of Iron and Blood (포인트 보상), 코어 데이터 상점',
  'Summons From the Sakura Empire Day 7': 'Summons From the Sakura Empire (7일차 보상)',
}
def place(x):
    raw = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1', x).strip()
    for a, b in MANUAL.items():
        if raw.startswith(a): return b
    # "Drop from X, Y" → "X (드롭), Y"
    for a, b in (('Drop from', '드롭'), ('Milestone reward from', '포인트 보상'), ('Reward from', '이벤트 보상')):
        raw = re.sub(a + r' +([^,.]+)', lambda m: f'{m.group(1).strip()} ({b})', raw)
    raw = re.sub(r'\s*<br ?/?>\s*', ', ', raw)
    for a, b in RULES: raw = re.sub(a, b, raw)
    raw = raw.replace('코어 데이터 상점 Available in Empyreal Tragicomedy (이벤트 상점) for 2000', '코어 데이터 상점, Empyreal Tragicomedy (이벤트 상점, 2000)').replace(" Sardegna's Glory. The Flame", ', The Flame').replace('and Aurora Noctis as a (해역 드롭) in D3', 'Aurora Noctis D3 (해역 드롭)').replace(', and more', ' 등').replace('Event Map Reward', '이벤트 해역 보상')
    return raw.replace('Map Drop (D3)', '해역 드롭 (D3)').replace(' Exchange', ' (교환 상점)').replace(' Rerun Shop', ' 복각 (이벤트 상점)').replace(' Rerun', ' 복각').replace(' Shop', ' (이벤트 상점)').replace(' points gacha', ' 포인트 뽑기').strip(' .')

def kind(x, table):
    """탄종의 세부 기호(HE*, AP+ 등)는 큰 분류로 묶음"""
    if x in table: return table[x]
    for a, b in (('Normal', '통상탄'), ('HE', '고폭탄'), ('AP', '철갑탄'), ('Acoustic', '음향 유도'), ('Magnetic', '자기 유도'), ('Oxygen', '산소 어뢰')):
        if str(x).startswith(a): return b

def num(x): return f'{x:g}' if isinstance(x, (int, float)) else str(x)
def packed(x):
    """특수장비 스탯은 '값*1000 + 무작위 추가치'로 들어 있음: 17005 → 17~22"""
    a, r = divmod(int(x), 1000)
    return f'{a}~{a + r}' if r and a else num(a or r)

# ---------- 상세 설명: 함선 추천 장비의 설명(ECTL 팁, 한국어)을 장비별로 모음 ----------
NATION_WORDS = re.compile('이글 유니온|로열 네이비|사쿠라 엠파이어|메탈 블러드|이스트 글림|사르데냐 엠파이어|노스 유니온|아이리스 리브레|비시아|템페스타|META')
BONUS = re.compile(r'(?:가|이) (?:쓰면|장착하면|사용하면) (?:효율|보정)이 \d+% (?:증가|상승)')   # 'OO가 쓰면 효율이 15% 증가' = 장비의 사실
NAME_FIX = {'기타카제': '키타카제'}   # 번역문 오타
DUP = {'nointercept': re.compile('패시브 대공')}   # 자동 문구(note)와 같은 말
def gear_tips(ships, tips, ship_names, guns):
    """(장비 id, 용도) → 문장 목록. 용도: 함포(guns)는 1번 칸이면 m(주포), 나머지 칸이면 s(부포), 그 밖의 장비는 m. 함선마다 조금씩 다른 설명을 문장 단위로 쪼개서
    ① 특정 함선 얘기(이 함선·그녀·함선 이름)는 빼고 ② 적게 쓰인 문장은 빼고 ③ 비슷한 문장은 하나만 남김"""
    count = {}
    for s in ships:
        for n, sl in enumerate(s['slots']):
            for i in sl['items']:
                role = 's' if i['gear'] in guns and n > 0 else 'm'
                k = tips.get((i.get('tip') or '').strip())
                if not k: continue
                for k in re.split(r'(?<=[.!?])\s+', k):
                    for a, b in NAME_FIX.items(): k = k.replace(a, b)
                    if k.strip(): c = count.setdefault((i['gear'], role), {}); c[k.strip()] = c.get(k.strip(), 0) + 1
    words = lambda x: set(re.findall(r'[가-힣A-Za-z0-9%·]+', x))
    out = {}
    for g, c in count.items():
        merged = {}   # 진영 이름만 다른 문장은 하나로, 짧은 쪽을 남김
        for x, n in c.items():
            k = ' '.join(NATION_WORDS.sub('', x).split())
            y, m = merged.get(k, (x, 0)); merged[k] = (min(x, y, key=len), m + n)
        ranked = sorted(merged.values(), key=lambda z: -z[1]); top = ranked[0][1]; keep = []
        for x, n in ranked:
            bonus = BONUS.search(x)
            if not bonus and (re.search(r'이 함선|그녀|이 슬롯|이 주포는|에게 (?:최고|훌륭|좋)', x) or any(s in x for s in ship_names)): continue
            if not bonus and len(ranked) > 2 and n < max(2, top * 0.1): continue
            a = words(x)
            # 비슷한 문장: 낱말이 대부분 겹치면 하나만. 짧은 문장이 긴 문장에 거의 다 들어 있으면 정보가 많은 긴 쪽을 남김
            same = [n for n, y in enumerate(keep) if len(a & (b := words(y))) / len(a | b) >= 0.6 or len(a & b) / min(len(a), len(b)) >= 0.75]
            if not same: keep.append(x)
            elif len(x) > len(keep[same[0]]): keep[same[0]] = x
        out[g] = keep[:5]
    return out

# ---------- 총평: 같은 종류 장비끼리 비교한 두 줄 ----------
PLANE_TYPES = ('전투기', '폭격기', '뇌격기', '수상기')
GROUP = {'구축 주포': '구축포', '경순 주포': '경순포', '중순 주포': '중순포', '대순 주포': '대순포', '전함 주포': '전함포',
         '어뢰': '어뢰', '잠수함 어뢰': '잠수함 어뢰', '대공포': '대공포', '전투기': '전투기', '폭격기': '폭격기', '뇌격기': '뇌격기', '수상기': '수상기'}
NEW_DEX = [int(n) for n in re.findall(r'\d+', re.search(r'^DEX = \[(.*?)\]', open(os.path.join(HERE, '07_new_gears.py'), encoding='utf-8').read(), re.M).group(1))]
ARMOR = ('경장갑', '중형장갑', '중장갑')

def figures(x):
    """비교용 숫자 (값이 클수록 좋게 맞춤): d DPS, a 장갑별 DPS, t 간격(음수), r 사거리, v 탄속·기체 속도, h 기체 내구"""
    s = dict(x['stats']); f = {}
    last = lambda v: float(re.findall(r'[\d.]+', v)[-1])
    if 'd' in x: f['d'] = x['d']
    a = x.get('a') or x.get('_pa')
    if a: f['a'] = a
    for k in ('발사 간격', '출격 간격'):
        if k in s: f['t'] = -last(s[k])
    if '사거리' in s: f['r'] = last(s['사거리'])
    if '탄속' in s: f['v'] = last(s['탄속'])
    if '기체 속도' in s: f['v'] = last(s['기체 속도'])
    if '기체 내구' in s: f['h'] = last(s['기체 내구'])
    return f

# 용도: 장갑 상대 DPS가 모두 낮은 장비는 성능 대신 쓰임새만 적음. 추천 설명(ECTL)의 낱말로 찾고, 없으면 수치로 짐작
USE = [('스킬 발동', '스킬·전탄 발사 발동용'), ('타이밍', '타이밍 조절용'), ('실드', '실드 파괴용'), ('자폭정', '자폭정 처리용'),
       ('장갑 파괴', '장갑 파괴용'), ('대공 (?:효율|스탯)|대공이 (?:뛰어|높)', '대공 스탯용'), ('과도기', '과도기용')]

STAT_OF = {'구축 주포': '포격', '경순 주포': '포격', '중순 주포': '포격', '대순 주포': '포격', '전함 주포': '포격', '어뢰': '뇌장', '잠수함 어뢰': '뇌장',
           '대공포': '대공', '전투기': '항공', '폭격기': '항공', '뇌격기': '항공', '수상기': '항공'}
SLOT_KIND = {'구축 주포': 1, '경순 주포': 2, '중순 주포': 3, '대순 주포': 11, '전함 주포': 4, '어뢰': 5, '잠수함 어뢰': 13, '대공포': 6,
             '전투기': 7, '뇌격기': 8, '폭격기': 9, '수상기': 12}

def typical_stats(d):
    """종류별 '보통 함선'의 공격 스탯: 그 장비를 끼는 함선들의 중앙값 (125레벨, 강화·개조·개발 최대, 호감도 사랑 +6%).
    함포는 1번 칸(주포)에 끼는 함선만 봄. 부포로 끼는 전함 등이 섞이면 너무 높아짐"""
    import statistics, shipstat
    tp, kr, en = (d.fetch(n) for n in ['kr_template.json', 'kr_stats.json', 'en_stats.json'])
    best, by_en, by_ko = d.game_groups(tp, kr, en)
    vals = {}
    for s in d.load('data', 'ships.json'):
        i = best[next(iter(d.match_group(s, tp, best, by_en, by_ko)))]; x = shipstat.build(i, tp, kr)
        g, add = (x['r']['s'], x['r']['a']) if 'r' in x else (x['s'], [0] * 6)
        v = lambda n: (g[n][0] + g[n][1] * .124 + g[n][2] * .025 + x['e'][n]) * 1.06 + add[n]
        q = kr[i]; aa = (q['attrs'][3] + q['attrs_growth'][3] * .124 + q['attrs_growth_extra'][3] * .025) * 1.06
        stat = {'포격': v(0), '뇌장': v(1), '항공': v(2), '대공': aa}
        for n, m in enumerate(shipstat.final_mount(x)):
            for ty, k in SLOT_KIND.items():
                if k in m[0] and (n == 0 or STAT_OF[ty] != '포격'): vals.setdefault(ty, []).append(stat[STAT_OF[ty]])
    return {ty: round(statistics.median(v)) for ty, v in vals.items() if v}

# 다나까체 문장 만들기: (이어 쓸 때, 끝낼 때)
SAY = {'매우 강함': ('매우 강하고', '매우 강합니다'), '상대적으로 강함': ('상대적으로 강하고', '상대적으로 강합니다'), '약함': ('약하고', '약합니다'),
       '장전 빠름': ('장전이 빠르고', '장전이 빠릅니다'), '장전 느림': ('장전이 느리고', '장전이 느립니다'), '사거리 김': ('사거리가 길고', '사거리가 깁니다'),
       '사거리 짧음': ('사거리가 짧고', '사거리가 짧습니다'), '탄속 빠름': ('탄속이 빠르고', '탄속이 빠릅니다'), '탄속 느림': ('탄속이 느리고', '탄속이 느립니다'),
       '기체 빠름': ('기체가 빠르고', '기체가 빠릅니다'), '기체 느림': ('기체가 느리고', '기체가 느립니다'), '기체 튼튼함': ('기체가 튼튼하고', '기체가 튼튼합니다'),
       '기체 약함': ('기체 내구가 낮고', '기체 내구가 낮습니다')}
LEVELS = ['매우 강함', '상대적으로 강함', '약함']

def sentence(parts):
    """{'경장갑': '매우 강함', ...} 또는 ['장전 빠름', ...] → '경장갑에 매우 강하고, 중장갑에 약합니다.'"""
    if isinstance(parts, dict):
        if '화력' in parts:
            return f"대공 화력이 {SAY[parts['화력']][1]}." if parts['화력'] else '대공 화력은 무난합니다.'
        by = {}
        for a, v in parts.items():
            if v: by.setdefault(v, []).append(a)
        if not by: return '모든 장갑에 무난합니다.'
        items = [('모든 장갑' if len(n) == 3 else '·'.join(n)) + '에 ' + v for v, n in sorted(by.items(), key=lambda z: LEVELS.index(z[0]))]
        say = lambda s, end: s.split('에 ')[0] + '에 ' + SAY[s.split('에 ')[1]][end]
    else:
        items = parts; say = lambda s, end: SAY[s][end]
    return ', '.join(say(s, 0) for s in items[:-1]) + (', ' if len(items) > 1 else '') + say(items[-1], 1) + '.'

def summarize(out, tip, typical):
    """무장 장비마다 sum = [1줄, 2줄]. 최고 강화 기준, 같은 종류끼리 비교
    1줄: '다른 ○○ 대비 장갑별 상대 DPS. 그 밖의 강점·약점.' 세 장갑 모두 약하면 대신 쓰임새만. 연사 시간 자료가 없으면 비교 안 함
    2줄: 특정 함선이 쓰면 강해지는 점"""
    groups = {}
    for g, x in out.items():
        if x['type'] in GROUP: groups.setdefault(x['type'], []).append((g, figures(x)))
    for ty, L in groups.items():
        # 장비가 주는 공격 스탯까지 넣은 DPS로 비교: 보통 함선 스탯 + 장비 스탯(+10강)
        base = typical.get(ty, 0)
        for g, f in L:
            x = out[g]; gs = [int(n) for k, v in x['stats'] if k == STAT_OF[ty] for n in re.findall(r'\d+', v)]
            mult = 1 + (base + (gs[-1] if gs else 0)) * (x.get('_pr') or 100) / 10000
            if 'a' in f: f['a'] = [v * mult for v in f['a']]
            if 'd' in f: f['d'] = f['d'] * mult
        # 연사 시간 자료가 없는 신규 장비는 DPS가 부풀려져 있어 비교에서 뺌
        unknown = {g for g, _ in L if '연사 시간 자료가 없어' in str(out[g]['stats'])}
        for g in unknown: out[g]['sum'] = [f'연사 시간 자료가 없어 다른 {GROUP[ty]}와 비교하지 않았습니다.']
        L = [(g, f) for g, f in L if g not in unknown]
        def pct(key, val, i=None):   # 0에 가까울수록 상위
            vals = [f[key] if i is None else f[key][i] for _, f in L if key in f]
            return (sum(v > val for v in vals) + 0.5) / len(vals) if len(vals) >= 4 else None
        for g, f in L:
            x = out[g]; armor, good, bad = {}, [], []
            if 'a' in f:
                for k, a in enumerate(ARMOR):
                    p = pct('a', f['a'][k], k)
                    if p is None: continue
                    armor[a] = '매우 강함' if p <= 0.1 else '상대적으로 강함' if p <= 0.3 else '약함' if p >= 0.75 else ''
            elif 'd' in f and (p := pct('d', f['d'])) is not None:   # 대공포처럼 장갑이 없는 무장
                armor['화력'] = '매우 강함' if p <= 0.1 else '상대적으로 강함' if p <= 0.3 else '약함' if p >= 0.75 else ''
            for key, yes, no in (('t', '장전 빠름', '장전 느림'), ('r', '사거리 김', '사거리 짧음'),
                                 ('v', '기체 빠름' if ty in PLANE_TYPES else '탄속 빠름', '기체 느림' if ty in PLANE_TYPES else '탄속 느림'), ('h', '기체 튼튼함', '기체 약함')):
                p = pct(key, f[key]) if key in f else None
                if p is not None and p <= 0.25: good.append(yes)
                elif p is not None and p >= 0.75: bad.append(no)
            all_weak = len(armor) == 3 and all(v == '약함' for v in armor.values())
            if all_weak:
                said = ' '.join(tip.get((g, 'm'), []) + tip.get((g, 's'), []))
                use = [u for w, u in USE if re.search(w, said)][:2]
                aa = max([int(n) for k, v in x['stats'] if k == '대공' for n in re.findall(r'\d+', v)] or [0])
                if not use: use = ['적기 요격용'] if 'intercept' in x.get('note', []) else ['대공 스탯용'] if aa >= 25 else ['부포용'] if '부포' in x.get('ko', '') else ['스킬·전탄 발사 발동용'] if '장전 빠름' in good else ['과도기용']
                first = ', '.join(use) + '으로 씁니다.'
            else:
                first = f'다른 {GROUP[ty]} 대비 ' + sentence(armor) + (' ' + sentence(good + bad) if good or bad else '')
            lines = [first]
            bonus = [y for r in ('m', 's') for y in tip.get((g, r), []) if BONUS.search(y)]
            if bonus: lines.append(' '.join(dict.fromkeys(bonus)))
            x['sum'] = lines
            for k in ('tip', 'alt', 'tr'): x.pop(k, None)   # 무장 장비는 총평이 대신함
    for x in out.values(): x.pop('_pa', None); x.pop('_pr', None)

def tips_of(g, tip, use, note):
    """장비 창용: tip = 주로 쓰는 용도의 설명, alt = 다른 용도({'m' 또는 's': 설명}), tr = tip의 용도.
    주포·부포 설명이 한 창에 섞이지 않게 나눔. 함선 페이지에서는 그 칸에 맞는 쪽을 보여 줌"""
    clean = lambda r: [x for x in tip.get((g, r), []) if not any(DUP[n].search(x) for n in note if n in DUP)]
    m, s = clean('m'), clean('s')
    if not s: return {'tip': m} if m else {}
    if not m: return {'tip': s, 'tr': 's'}
    main = 'm' if use.get(g, {'m': 1, 's': 0})['m'] >= use[g]['s'] else 's'
    return {'tip': m if main == 'm' else s, 'tr': main, 'alt': {'s': s} if main == 'm' else {'m': m}}

def main():
    gears = d.load('tools', 'source', 'gears.json')
    ko = {**d.gear_names_ko(), **d.official_names(gears)}
    q = os.path.join(HERE, 'source', 'extra_gears.json')   # 08_extra_gears.py 결과 (도감 전용)
    if os.path.exists(q):
        extra = json.load(open(q, encoding='utf-8'))
        gears = {**gears, **extra}; ko.update({g: v['ko'] for g, v in extra.items()})
    by_name = {v['Name']: ko.get(g) for g, v in gears.items()}
    eq, sp, sk, names = (d.fetch(n) for n in ['kr_equip.json', 'kr_spweapon.json', 'kr_skills.json', 'kr_name_code.json'])
    sp_icon = {}
    for i, w in sp.items():   # 같은 아이콘 중 가장 낮은 단계에서 시작
        if w.get('icon') and w.get('level') == 1 or w.get('icon') and str(w['icon']) not in sp_icon: sp_icon.setdefault(str(w['icon']), i)
    def effect(i):
        k = sk.get(str(i))
        return k and {'name': d.clean(k['name'], names), 'desc': d.clean(d.skill_text(k), names)}

    out, odd, no_get = {}, set(), []
    tips_ko = {k.strip(): v for k, v in d.load('tools', 'source', 'tr_tips.json').items()}
    ships = d.load('tools', 'source', 'ships.json')
    guns = {g for g, v in gears.items() if v['Type'] in ('DD Gun', 'CL Gun', 'CA Gun', 'CB Gun', 'BB Gun')}
    tip = gear_tips(ships, tips_ko, {s['ko'] for s in d.load('data', 'ships.json') if len(s['ko']) > 1} | set(NAME_FIX.values()), guns)
    use = {}   # 함포를 주포·부포 어느 쪽으로 더 많이 추천했는지
    for s in ships:
        for n, sl in enumerate(s['slots'][:3]):
            for i in sl['items']:
                if i['gear'] in guns: u = use.setdefault(i['gear'], {'m': 0, 's': 0}); u['s' if n else 'm'] += 1
    for g, v in gears.items():
        aug = v['Type'] == 'Augment Module'
        fmt = packed if aug else num
        val = lambda k: v.get(k) if v.get(k) not in (None, '', 0, '0') else None
        st = []
        def add(label, a, b=None, unit='', f=num):
            a, b = val(a), val(b) if b else None
            if a is None and b is None: return
            a = '0' if a is None else f(a)
            st.append([label, a + unit if b is None or f(b) == a else f'{a} → {f(b)}{unit}'])
        for label, a, b, u in STATS: add(label, a, b, u, fmt)
        add('대미지', 'Damage', 'DamageMax')
        if val('Shells'): st.append(['발사 수', f"{num(v['Shells'])}발" + (f" × {num(v['Salvoes'])}회" if val('Salvoes') else '')])
        elif val('Number'): st.append(['발사 수', f"{num(v['Number'])}발"])
        plane = 'Bomber' in v['Type'] or v['Type'] in ('Fighter', 'Seaplane')
        add('출격 간격' if plane else '발사 간격', 'RoF', 'RoFMax', '초')
        ammo, char = (kind(v[k], t) if val(k) else None for k, t in (('Ammo', AMMO), ('Characteristic', CHAR)))
        if 'Torpedo' == v['Type'] and ammo == '통상탄': ammo = '일반 어뢰'
        for label, k, x in (('탄종', 'Ammo', ammo), ('탄도', 'Characteristic', char if char != ammo else None)):
            if x: st.append([label, x])
            elif val(k) and not (k == 'Characteristic' and char): odd.add((label, v[k]))
        eid = wp.find(v['BaseID'], v['Image'], [ko.get(g)]) if not aug else None
        known = eid and wp.at(eid, 0).get('weapon_id') and wp.full(wp.W, wp.at(eid, 0)['weapon_id'][0])
        if known and val('Coef'): st.append(wp.coef_row(eid))   # ECTL의 CoefMax는 +10강이 아니라 최고 강화 값이라 게임 데이터를 씀
        mods = [v[k] for k in ('ArmorModL', 'ArmorModM', 'ArmorModH')] if val('ArmorModL') else None
        air = v['Type'] in ('AA Gun', 'VT Gun')
        if known and not plane and not air:
            game = wp.bullet(wp.full(wp.W, wp.at(eid, 0)['weapon_id'][0]))['mods']
            if mods and [int(x) for x in mods] != game: odd.add(('장갑 효율이 게임과 다름', g))
            mods = game
        if mods: st.append(['장갑별 효율', wp.mods_text([num(x) for x in mods])])
        elif air: st.append(['장갑별 효율', '해당 없음 (적 함재기를 공격)'])
        if val('WepRange'): st.append(['사거리', (num(v['WepRangeMin']) + '~' if val('WepRangeMin') else '') + num(v['WepRange'])])
        add('발사각', 'Angle', None, '°'); add('탄 퍼짐', 'Spread'); add('탄속', 'ProjSpeed'); add('폭발 범위', 'AoE')
        add('기체 내구', 'PlaneHP', 'PlaneHPMax'); add('기체 속도', 'PlaneSpeed'); 
        # 표기 대미지 → DPS. 요격 여부는 스펙이 아니라 상세 설명에 둠 (충돌 피해 CrashDamage는 표시 안 함)
        note = wp.plane_notes(eid, {'Fighter': 'fighter', 'Torpedo Bomber': 'torpedo'}.get(v['Type'], '')) if known and plane else []
        if known and v['Type'] in ('Torpedo', 'Submarine Torpedo'): note += wp.torpedo_notes(eid)
        pa = wp.plane_armor_dps(eid) if known and plane else None   # 총평 비교용 함재기 장갑별 DPS
        pr = wp.plane_ratio(eid) if pa else None
        if known and plane: st += wp.plane_rows(eid)
        elif known and val('Damage'):
            st += wp.gun_rows(eid, float(val('VolleyTime') or 0), mods)

        fx = []
        if aug:
            m = re.search(r'\d+', str(v['Image']))
            w = sp.get(sp_icon.get(m.group())) if m else None
            while w and w.get('next') and str(w['next']) in sp: w = sp[str(w['next'])]   # 최종 강화 단계
            if w:
                ids = [w.get('effect_id') or w.get('effect_id_display')] + [x[1] for x in w.get('skill_upgrade') or []]
                fx = [e for e in map(effect, dict.fromkeys(ids)) if e]
        else:
            e = eq.get(str(v['BaseID'])) or {}
            fx = [x for x in (effect(i[0] if isinstance(i, list) else i) for i in e.get('skill_id') or []) if x]

        get = []
        if v.get('DropLocation'): get.append(place(v['DropLocation']))
        if v.get('LabFrom'):
            parts = [re.sub(r'#.*', '', p[0]).replace('_', ' ') if not p[1] else p[1] for p in re.findall(r'\[\[([^\]|]*)\|?([^\]]*)\]\]', v['LabFrom'])]
            parts = [by_name.get(p.strip()) or p.strip() for p in dict.fromkeys(parts)]
            if parts: get.append('장비 개발 (재료: ' + ', '.join(parts) + ')')
        if not get: no_get.append(ko.get(g) or v['Name'])
        for k, t in (('Type', TYPE), ('Nationality', NATION)):
            if v[k] not in t: odd.add((k, v[k]))
        out[g] = {**({'ko': ko[g]} if g in ko else {}), 'en': v['Name'], 'type': TYPE.get(v['Type'], v['Type']), 'nation': NATION.get(v['Nationality'], v['Nationality']), 'star': v['Stars'],
                  'lv': wp.levels(eid)[0] or 10 if known else 10, 'stats': st, **({'note': note} if note else {}), **tips_of(g, tip, use, note), **({'_pa': pa, '_pr': pr} if pa else {}), 'fx': fx, 'get': get}

    p = os.path.join(d.ROOT, 'tools', 'source', 'new_gears.json')   # 07_new_gears.py 결과
    if os.path.exists(p): out.update({x['id']: {'ko': x['ko'], 'new': 1, **x['info']} for x in json.load(open(p, encoding='utf-8'))})
    # 장비도감 목록·정렬용: d = 최고 강화 DPS, a = 장갑별 DPS [경, 중형, 중], m = 장갑별 효율 글
    for g, x in out.items():   # 신규 장비(07)의 함재기 장갑별 DPS
        if g.startswith('new_') and x['type'] in PLANE_TYPES:
            ic = g[4:]; e = ic if int(ic) in NEW_DEX else next((k for k, q in wp.E.items() if str(q.get('icon')) == ic and not q.get('base')), None)
            if e and (pa := wp.plane_armor_dps(e)): x['_pa'] = pa; x['_pr'] = wp.plane_ratio(e)
    for x in out.values():
        for k, val in x['stats']:
            if k == '표기 DPS': x['d'] = float(re.findall(r'강 ([\d.]+)', val)[-1])
            elif k.startswith('장갑별 DPS'): x['a'] = [float(n) for n in re.findall(r'장갑 ([\d.]+)', val)]
            elif k == '장갑별 효율' and '%' in val: x.setdefault('m', []).append('/'.join(re.findall(r'장갑 ([\d.]+)%', val)))
        x['star'] = int(x['star'])
    summarize(out, tip, typical_stats(d))
    # 3성 이하(파란 장비 등)는 어느 함선 추천에도 없으면 상세 설명을 통째로 뺌
    used = {i['gear'] for s in ships for sl in s['slots'] for i in sl['items']}
    for g, x in out.items():
        if x['star'] <= 3 and g not in used:
            for k in ('sum', 'note', 'tip', 'alt', 'tr'): x.pop(k, None)
    txt = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(d.ROOT, 'data', 'gears.js'), 'w', encoding='utf-8').write('window.GEARS=' + txt + ';')
    print(f'장비 {len(out)} · {len(txt.encode()) // 1024}KB · 스펙 없음 {sum(not x["stats"] for x in out.values())} · 효과 있음 {sum(bool(x["fx"]) for x in out.values())}')
    print('획득처 없음:', no_get)
    if odd: print('!! 번역 없는 값:', sorted(map(str, odd)))

if __name__ == '__main__': main()
