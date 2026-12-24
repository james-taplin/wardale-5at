"""Draws the 5AT's catalogue pages from the project's own assets by the same steps Custom Car Loader takes, beside the game's S282.
python compare.py CONTENT_FOLDER OUT_FOLDER [LICENCE_ICON]"""
import sys, os, re, copy, json, math, pickle, struct, glob
import yaml, draw
from PIL import Image
C, OUT = sys.argv[1:3]; LIC = sys.argv[3] if len(sys.argv) > 3 else None
root = list(pickle.load(open(f'{draw.WORK}/pages.pkl', 'rb'))['pages'].values())[0]; native = {k['name'].replace('VCVehiclePage_', ''): k for k in root['kids']}
def asset(path): t = open(path, encoding='utf8').read(); return [(m.group(1), m.group(2), yaml.safe_load(m.group(3)), m.group(3)) for m in re.finditer(r'--- !u!(\d+) &(-?\d+)[^\n]*\n(.*?)(?=\n--- |\Z)', t, re.S)]
def one(pattern): return glob.glob(f'{C}/{pattern}', recursive=True)[0]
def kid(n, path):
    for q in path.split('/'): n = next(c for c in n['kids'] if c['name'] == q)
    return n
def walk(n):
    yield n
    for c in n['kids']: yield from walk(c)
words = {}
for p in native.values():
    for n in walk(p):
        b = draw.find(n, 'Localize'); t = draw.find(n, 'TextMeshProUGUI')
        if b and t:
            for m in re.findall(rb'vc/[a-zA-Z0-9_/]+', b): words[m.decode()] = draw.text_at(t)[0].strip()
for t in json.loads(asset(one('**/translations.asset'))[0][2]['MonoBehaviour']['_termsJson']): words[t['Term']] = t['Data']['Items'][0]['Value']
def say(n, text):
    out = []
    for k, i, b in n['mono']:
        if k == 'TextMeshProUGUI': _, o = draw.text_at(b); r = text.encode(); b = b[:72] + struct.pack('<i', len(r)) + r + b'\0' * (-len(r) % 4) + b[o:]
        out.append((k, i, b))
    n['mono'] = out
def tint(n, c): n['mono'] = [(k, i, b[:44] + struct.pack('<4f', *c) + b[60:] if k == 'Image' else b) for k, i, b in n['mono']]
def show_picture(n, pid): n['mono'] = [(k, i, b[:72] + struct.pack('<iq', 0, pid) + b[84:] if k == 'Image' else b) for k, i, b in n['mono']]
number = lambda v: f'{v:,.1f}'.rstrip('0').rstrip('.')
W = 'Template Canvas/BackgroundImage/OuterWrapper/'


def ours(id):
    page = asset(one(f'**/{id}-page.asset'))[0][2]['MonoBehaviour']; js = {k: json.loads(v) for k, v in page.items() if k.startswith('_')}; livery = asset(one(f'**/{id}_livery.asset'))[0][2]['MonoBehaviour']; car = asset(one(f'**/{id}_cartype.asset'))[0][2]['MonoBehaviour']
    p = copy.deepcopy(native['DE2-480']); H = kid(p, W + 'VCHeader'); at = lambda q: kid(H, q); c = page['HeaderColour']; tint(at('LocoColorBg'), [c[k] for k in 'rgba']); first = lambda k: js[k]['Items'][0]['Value']
    say(at('LocoName'), first('_pageNameJson')); say(at('LocoUnits'), str(page['ConsistUnits'])); nick = at('LocoNickname'); nick['on'] = page['HasNickname']; say(nick, first('_nicknameJson')); icon = at('LocoIcon')
    pic = None
    if livery['icon'].get('guid'): 
        pic = next((m[:-5] for m in glob.glob(f'{C}/**/*.png.meta', recursive=True) if livery['icon']['guid'] in open(m).read()), None)
    if pic: draw.own[900 + len(draw.own)] = pic; show_picture(icon, 899 + len(draw.own))
    else: show_picture(icon, 0)
    Y = 'InfoGroup/Locations/YearPriceContainer/'; years = str(page['ProductionYears'] or ''); at(Y + 'LocoYears')['on'] = bool(years); say(at(Y + 'LocoYears'), years); lic = [at('InfoGroup/Licenses/' + n) for n in ('License', 'License (1)', 'License (2)')]; at(Y + 'License1-LockIcon')['on'] = at(Y + 'License1-PriceValue')['on'] = True; say(at(Y + 'License1-PriceValue'), '$75,000')
    if LIC: draw.own[800] = LIC; show_picture(lic[0], 800)
    else: show_picture(lic[0], 0)
    L = kid(p, W + 'Content/ColumnRight/VCLoadRating'); kid(L, 'LoadRatingText')['on'] = page['ShowLoadRatings']
    for n, k in (('VCLoadRating', '_loadJson'), ('VCLoadRating (1)', '_loadInclineJson'), ('VCLoadRating (2)', '_loadInclineWetJson')):
        r = kid(L, 'HorLayout/' + n); r['on'] = page['ShowLoadRatings']; say(kid(r, 'TonnageText'), f"{js[k]['Tonnage']}t")
        for q in ('Bad', 'Medium', 'Good'): kid(r, 'Rating' + q)['on'] = q == js[k]['Rating']
    V = kid(p, W + 'Content/ColumnLeft/VCVehicleType/VehicleType'); say(V, {1: 'Locomotive', 2: 'Tender'}.get(page['Type'], 'Tender' if 'tender' in id else 'Locomotive')); R = kid(V, 'VehicleRoles'); role = {11: 'shunting_heavy', 20: 'hauling_light', 21: 'hauling_heavy', 30: 'fuel_supply'}
    for i in (1, 2): r = kid(R, f'VehicleRole{i}'); v = page[f'Role{i}']; r['on'] = v != 0; v and say(r, words['vc/role/' + role[v]])
    # diagram
    D = kid(p, W + 'Content/ColumnLeft/VCDiagram/Bg/VehicleDiagrams')
    for k in D['kids']: k['on'] = k['name'] == 'DiagramVehicle'
    D = kid(D, 'DiagramVehicle'); x = js['_diagramJson']; kid(D, 'BufferL')['on'] = x['HasFrontBumper']; kid(D, 'BufferR')['on'] = x['HasRearBumper']
    for n, k in (('XText', 'Length'), ('YText', 'Height'), ('ZText', 'Width')): say(kid(D, n), f'{x[k]} mm')
    dmg = car['damage']; say(kid(D, 'VehiclePrice'), '$' + f"{sum(dmg[k] for k in dmg if k.endswith('Price')):,}"); say(kid(D, 'Mass/MassEmpty/Text (TMP)'), number(car['mass'] / 1000) + 't'); say(kid(D, 'Mass/MassFull/Text (TMP)'), {'PROTO5AT': '80.3t', 'PROTO5AT_tender': '80t'}[id])
    docs = asset(one(f'**/{id}-diagram.prefab')); rect = {d['RectTransform']['m_GameObject']['fileID']: d['RectTransform'] for _, _, d, _ in docs if 'RectTransform' in d}; T = kid(p, W + 'Content/ColumnRight/VCTechList/VCTechItem'); all_ = native['DE2-480']; dia = kid(all_, W + 'Content/ColumnLeft/VCDiagram/Bg/VehicleDiagrams')
    kinds = ['', 'Generic', 'ClosedCab', 'OpenCab', 'CrewCompartment', 'CompressedAirBrakeSystem', 'DirectBrakeSystem', 'DynamicBrakeSystem', 'ElectricPowerSupplyAndTransmission', 'ExternalControlInterface', 'HeatManagement', 'HydraulicTransmission', 'InternalCombustionEngine', 'MechanicalTransmission', 'PassengerCompartment', 'SpecializedEquipment', 'SteamEngine', 'UnitEffect', 'CrewDelivery']
    slot = lambda k: 'VCTechIcon' + {'Generic': '', 'ClosedCab': '_CabClosed', 'OpenCab': '_CabOpen'}.get(k, '_' + k)
    def put(src, x, y, size=None, flip=False):
        n = copy.deepcopy(src); n['on'] = True; t = n['tr']; pv = t['m_Pivot']; s = size or t['m_SizeDelta']; t.update(m_AnchorMin=dict(x=.5, y=.5), m_AnchorMax=dict(x=.5, y=.5), m_SizeDelta=dict(s), m_AnchoredPosition=dict(x=x, y=y)); 
        if flip: t['m_LocalScale'] = dict(x=-1, y=1, z=1)
        D['kids'].append(n)
    for _, _, d, raw in docs:
        m = d.get('MonoBehaviour')
        if not m: continue
        a = rect[m['m_GameObject']['fileID']]['m_AnchoredPosition']
        if 'Icon' in m: put(kid(T, slot(kinds[m['Icon']])), a['x'], a['y'], flip=m['Flip'])
        elif 'Wheels' in m:
            raw = re.search(r'Wheels: (\d+)', raw).group(1); w = [raw[i + 1] == '1' for i in range(0, len(raw), 2)]; n = len(w); even = n % 2 == 0; v = -20 * (n - 1) - (2.5 if even else 0); links = []
            for j, power in enumerate(w):
                put(kid(dia, 'DiagramVehicle_DM1P-150/' + ('VCBogie_1x1/Wheel' if power else 'VCBogie_1x0/Wheel')), a['x'] + v, a['y']); v += 20; links.append(v); v += 20
                if even and j + 1 == n // 2: v += 5
            if m['Pivots']: put(kid(dia, 'DiagramVehicle_DH4-670/VCBogie_2x2/Bogie (1)' if even else 'DiagramVehicle_DM1P-150/VCBogie_1x0/Bogie (1)'), a['x'], a['y'] + (15 if even else 22))
            for q in links[:-1]: put(kid(dia, 'DiagramVehicle_DH4-670/VCBogie_2x2/Bogie'), a['x'] + q, a['y'], dict(x=10, y=10))
    # technology list
    TL = kid(p, W + 'Content/ColumnRight/VCTechList')
    for i in range(7):
        s = kid(TL, 'VCTechItem' + (f' ({i})' if i else '')); t = js['_techJson'][f'Tech{i + 1}']; s['on'] = t['Icon'] != 'None'
        for k in s['kids']: k['on'] = False
        if not s['on']: continue
        kid(s, slot(t['Icon']))['on'] = True
        for n, k in (('TechnologyDesc', 'Description'), ('TechnologyType', 'Type')): q = kid(s, n); q['on'] = bool(t[k]); say(q, words.get(t[k], t[k]))
    # scores
    order = {'_easeScore': ('Left/VCScoreList', 'LearningSimplicity BrakeOperation WarningSystems MisuseTolerance RemoteConnectivity ControlsLayout ItemStorage ReversingComfort LightingOperation SoundComfort'), '_maintScore': ('Left/VCScoreList (1)', 'EnergyEconomy RepairEconomy SanderAdjustability WheelsLifetime PowertrainLifetime CollisionToughness'), '_haulScore': ('Right/VCScoreList', 'LoadRating TopSpeed AdhesionControl HeatManagement Range CruiseDrivingEase HillclimbDrivingEase DynamicBraking'), '_shuntScore': ('Right/VCScoreList (1)', 'Visibility Responsiveness ShuntAcceleration AccelerationDrivingEase SoloBraking CompressorStrength Compactness OutsideAccess')}
    for k, (where, names) in order.items():
        g = kid(p, W + 'Content/Column' + where); S = kid(g, 'ScoreListTotalScore'); s = js[k]; vals = [s[n] for n in names.split()]; mode = s['TotalScoreDisplay']
        for q in S['kids']: q['on'] = False
        if mode != 'None':
            total = sum(v['Value'] for v in vals) / len(vals); pick = 'Bg' + ('Disqualified' if mode == 'NotApplicable' else '40+' if total >= 4 else '35+' if total >= 3.5 else '30+' if total >= 3 else '10+'); kid(S, 'ScoreListTotalScore' + pick)['on'] = True; q = kid(S, 'ScoreListTotalScore'); q['on'] = True; say(q, '-' if mode == 'NotApplicable' else number(math.floor(total * 10 + .5) / 10))
        for i, v in enumerate(vals):
            item = kid(g, 'ScoreList/VCScoreItem' + (f' ({i})' if i else '')); bar = {'NotApplicable': 'BarScore0', 'Score': f"BarScore{v['Value']}", 'PositiveSharedEffect': f"BarSharedEffect+{v['Value']}", 'NegativeSharedEffect': f"BarSharedEffect-{v['Value']}"}.get(v['ScoreType'])
            for q in item['kids']: q['on'] = q['name'] in ('BarBg', 'ScoreName', bar)
    return p


os.makedirs(OUT, exist_ok=True); bad = 0
for id in ('PROTO5AT', 'PROTO5AT_tender'):
    rep = {}; draw.draw(ours(id), 1, rep).save(f'{OUT}/{id}.png')
    for v in rep.values():   # a text that does not fit even at its smallest size runs over its neighbours
        if len(v) > 5 and v[5].strip() and v[6] and v[6] <= v[7] + .01 and v[7] < v[6] + .01 and draw.font(v[6] * 4, False).getlength(v[5].strip().split('\n')[0]) / 4 > v[3] * 1.02: print('does not fit:', id, v[0], repr(v[5]), round(v[3])); bad += 1
for n in ('S282-730A', 'S282-730B'): draw.draw(native[n], 1).save(f'{OUT}/{n}.png')
print('pages drawn', 'with %d texts too long' % bad if bad else '')
