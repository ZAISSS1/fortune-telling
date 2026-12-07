"""每日命理：黃在宏（1988-01-19 17:30，丁卯 癸丑 癸酉 辛酉，男）
範圍：2026-12-07 至 2033-01-18（45 歲生日前一天）
方法：
  個人分數 = 日干支五行喜忌 + 日支對本命四柱的沖刑害破合（依宮位加權）
           + 日支對大運、流年（歲破）、流月（月破）的沖 + 日干對本命天干的合沖
           + 通書：黃道／黑道、建除十二值星
  等級 = 全期 2,235 天的百分位：大凶 6%、凶 16%、平 48%、吉 22%、大吉 8%
  先破解 = 大凶、凶日之前 1–3 天內，挑「非凶、通書宜該事、不忌該事」分數最高的一天預先化解
"""
import json, os, sys
from collections import Counter
from lunar_python import Solar
from opencc import OpenCC

T = OpenCC('s2twp').convert
EV = {'火': 1, '木': 1, '土': 0, '金': -1, '水': -1}
SE = dict(zip('甲乙丙丁戊己庚辛壬癸', '木木火火土土金金水水'))
BE = dict(zip('子丑寅卯辰巳午未申酉戌亥', '水土木木土火火土金金土水'))
SS = dict(zip('甲乙丙丁戊己庚辛壬癸', ['傷官', '食神', '正財', '偏財', '正官', '七殺', '正印', '偏印', '劫財', '比肩']))
WD = '日一二三四五六'

P = lambda a: frozenset(a)
CHONG = {P('子午'), P('丑未'), P('寅申'), P('卯酉'), P('辰戌'), P('巳亥')}
XING = {P('子卯'), P('丑戌'), P('戌未'), P('丑未'), P('寅巳'), P('巳申'), P('寅申')}
HAI = {P('子未'), P('丑午'), P('寅巳'), P('卯辰'), P('申亥'), P('酉戌')}
PO = {P('子酉'), P('卯午'), P('丑辰'), P('寅亥'), P('巳申'), P('未戌')}
HE = {P('子丑'), P('寅亥'), P('卯戌'), P('辰酉'), P('巳申'), P('午未')}
SELF = set('辰午酉亥')

NATAL = [('年', '卯', 0.8, '長輩、外部、太歲'), ('月', '丑', 1.0, '工作、家宅、兄弟'),
         ('日', '酉', 1.3, '自身、伴侶'), ('時', '酉', 0.9, '部屬、子女、晚運')]
ZX_ADJ = {'破': -0.8, '危': -0.3, '閉': -0.3, '成': 0.3, '開': 0.3, '定': 0.2, '除': 0.1}

# 風險類型 → (預先破解：大凶版, 凶版, 對應通書活動(宜), 衝突通書活動(忌))
FIX = {
    'blood': (None, '檢查機車煞車與輪胎，出門多留 10 分鐘', ['求医', '治病'], ['求医', '治病', '针灸']),
    'self': ('到廟裡拜拜求平安，順便檢查機車／汽車', '打電話關心長輩，早點休息', ['祭祀', '祈福'], ['祭祀', '祈福']),
    'move': ('大掃除、整理桌面，把要簽的文件提前送出', '整理桌面與待辦，文件提前備好', ['扫舍', '解除'], ['扫舍']),
    'mouth': ('把要談的事先談完，隨身帶紅色小物', '隨身帶紅色小物，訊息先打草稿再送', ['会亲友'], ['会亲友']),
    'money': ('主動小額捐款或布施（破財消災）', '請家人吃頓飯，或買早就要買的必需品', ['出货财', '祭祀', '祈福'], ['出货财']),
    'doc': ('文件、申請提前送出，合約先請專業看過', '文件提前送出，不拖到當天', ['交易', '立券', '订盟'], ['交易', '立券', '词讼']),
    'xiaoren': ('帳務、密碼、交易紀錄自己再核一次並備份', '重要資料備份', [], []),
    'clash': ('把重大決定提前完成', '重大決定往後延', [], []),
}
ONDAY = {
    'blood': '騎車開車放慢、不做危險運動，交易最多 1 次',
    'self': '不熬夜、不逞強、不吵架，交易最多 1 次',
    'move': '不簽約、不搬遷、不動大型家具，不加槓桿',
    'mouth': '少爭辯，敏感話題不在群組回覆',
    'money': '不借錢、不作保、不衝動購物，不臨時加碼',
    'doc': '不送重要文件、不當天簽約',
    'xiaoren': '低調，少透露計畫與部位',
    'clash': '不做重大決定，照原計畫走',
}
RISK_TXT = {'blood': '血光、交通', 'self': '小傷、長輩、車關', 'move': '變動、家宅',
            'mouth': '口舌、家人摩擦', 'money': '破財、被借錢', 'doc': '文件、法律糾紛',
            'xiaoren': '小人、扯後腿', 'clash': '衝動決策'}


def rel_factors(b):
    """日支對本命四柱"""
    out = []  # (分數, 風險類型, 說明)
    for name, nb, w, pal in NATAL:
        p = P(b + nb)
        if b == nb and b in SELF:
            out.append((-1.0 * w, 'self', f'{b}{nb}自刑（{name}柱：{pal}）'))
        elif b == nb:
            out.append((-0.3 * w, 'xiaoren', f'伏吟{name}柱（{pal}）'))
        elif p in CHONG:
            k = {'卯': 'self', '丑': 'move', '酉': 'blood'}[nb]
            out.append((-2.0 * w, k, f'{b}{nb}沖{name}柱（{pal}）'))
        elif p in XING:
            out.append((-1.0 * w, 'doc' if nb == '丑' else 'mouth', f'{b}{nb}相刑{name}柱（{pal}）'))
        elif p in HAI:
            out.append((-0.7 * w, 'xiaoren' if nb == '卯' else 'mouth' if nb == '酉' else 'money', f'{b}{nb}相害{name}柱（{pal}）'))
        elif p in PO:
            out.append((-0.5 * w, 'money' if nb != '酉' else 'mouth', f'{b}{nb}相破{name}柱（{pal}）'))
        elif p in HE:
            out.append((0.5 * w, None, f'{b}{nb}六合{name}柱（{pal}）'))
    if b in '亥未':
        out.append((1.0, None, f'{b}卯半合木局（食傷生財）'))
    if b == '巳':
        out.append((-0.5, None, '巳酉丑三合金局（印過旺、想太多）'))
    return out


def stem_factors(s):
    out = []
    if s == '戊': out.append((0.3, None, '戊癸合（官星合身，利公事）'))
    if s == '丁': out.append((-1.0, 'money', '丁癸沖（財星沖身，衝動花錢）'))
    if s == '乙': out.append((-0.4, None, '乙辛沖時干'))
    if s == '丙': out.append((0.2, None, '丙辛合時干'))
    if s == '壬': out.append((-0.6, 'money', '丁壬合（年干財星被合走）'))
    if s == '己': out.append((-0.5, None, '七殺攻身（壓力）'))
    return out


def main():
    birth = Solar.fromYmdHms(1988, 1, 19, 17, 30, 0)
    yun = birth.getLunar().getEightChar().getYun(1)
    dys = [(d.getStartYear(), d.getGanZhi()) for d in yun.getDaYun()[1:]]
    ys = yun.getStartSolar()
    switch_md = (ys.getMonth(), ys.getDay())

    def dayun(sd):
        cur = None
        for y, gz in dys:
            if (sd.getYear(), sd.getMonth(), sd.getDay()) >= (y, *switch_md): cur = gz
        return cur

    start, end = Solar.fromYmd(2026, 12, 7), Solar.fromYmd(2033, 1, 18)
    days = []
    i = 0
    while True:
        sd = start.next(i)
        if sd.isAfter(end): break
        l = sd.getLunar()
        gz = l.getDayInGanZhiExact(); s, b = gz[0], gz[1]
        ygz, mgz = l.getYearInGanZhiByLiChun(), l.getMonthInGanZhiExact()
        dy = dayun(sd)
        f = []
        f.append((EV[SE[s]] * 1.0, None, None))
        f.append((EV[BE[b]] * 0.8, None, None))
        f += rel_factors(b)
        f += stem_factors(s)
        if P(b + dy[1]) in CHONG: f.append((-1.0, 'clash', f'沖大運{dy}'))
        elif b == dy[1]: f.append((-0.4, 'xiaoren', f'伏吟大運{dy}'))
        if P(b + ygz[1]) in CHONG: f.append((-1.5, 'clash', f'歲破（沖流年{ygz}）'))
        if P(b + mgz[1]) in CHONG: f.append((-1.0, 'clash', f'月破（沖流月{mgz}）'))
        zx = T(l.getZhiXing())
        f.append((ZX_ADJ.get(zx, 0), None, None))
        luck = l.getDayTianShenLuck()
        f.append((0.5 if luck == '吉' else -0.5, None, None))
        score = round(sum(x[0] for x in f), 2)
        neg = sorted([x for x in f if x[0] < 0 and x[2]], key=lambda x: x[0])
        pos = sorted([x for x in f if x[0] > 0 and x[2]], key=lambda x: -x[0])
        ev = EV[SE[s]] + EV[BE[b]]
        if ev <= -1: neg.append((0, None, f'{SE[s]}{BE[b]}日（忌神當令）'))
        if ev >= 1: pos.insert(0, (0, None, f'{SE[s]}{BE[b]}日（喜用當令）'))
        risk = next((x[1] for x in neg if x[1]), None)
        days.append(dict(
            d=f'{sd.getYear()}-{sd.getMonth():02d}-{sd.getDay():02d}', w=WD[sd.getWeek()],
            nl=T(f'{l.getMonthInChinese()}月{l.getDayInChinese()}'), gz=gz, ss=SS[s],
            yz=ygz, mz=mgz, dy=dy, zx=zx, ts=T(l.getDayTianShen()), hd='黃道' if luck == '吉' else '黑道',
            sc=score, risk=risk, neg=[x[2] for x in neg][:3], pos=[x[2] for x in pos][:2],
            yi=[T(x) for x in l.getDayYi()][:6], ji=[T(x) for x in l.getDayJi()][:6],
            yi_raw=l.getDayYi(), ji_raw=l.getDayJi(),
            chong=T(f'沖{l.getDayChongDesc()} 煞{l.getDaySha()}'), cai=T(l.getDayPositionCaiDesc()),
            el=SE[s] + BE[b], fix=[], sched=None))
        i += 1

    sc = sorted(x['sc'] for x in days); n = len(sc)
    q = lambda p: sc[int(n * p)]
    t_dx, t_x, t_p, t_j = q(0.06), q(0.22), q(0.70), q(0.92)
    for x in days:
        v = x['sc']
        x['lv'] = '大凶' if v <= t_dx else '凶' if v <= t_x else '平' if v < t_p else '吉' if v < t_j else '大吉'

    last = {'donate': -999, 'teeth': -999, 'check': -999}
    for idx, x in enumerate(days):
        if x['lv'] in ('大凶', '凶') and x['risk']:
            k = x['risk']
            big, small, want, avoid = FIX[k]
            if k == 'blood' and x['lv'] == '大凶':
                if idx - last['donate'] >= 84: act = '捐血（主動見紅，以小血光應大）'; tag = 'donate'
                elif idx - last['teeth'] >= 84: act = '洗牙（主動見紅）'; tag = 'teeth'
                else: act = '刮痧或拔罐（主動見紅）'; tag = None
            else:
                act = big if x['lv'] == '大凶' else small; tag = None
            best, bscore = None, -99
            for back in (1, 2, 3):
                j = idx - back
                if j < 0: break
                c = days[j]
                if c['lv'] in ('大凶', '凶'): continue
                if '诸事不宜' in c['ji_raw'] or any(a in c['ji_raw'] for a in avoid): continue
                cs = c['sc'] + (2 if any(a in c['yi_raw'] for a in want) else 0) - back * 0.2
                if cs > bscore: best, bscore = j, cs
            if best is None and idx == 0:
                best, note = 0, '（今天一早做）'
            elif best is None:
                best = idx - 1
                note = '（前 3 天沒有合適吉日，前一天低調進行）'
            else:
                note = '（通書宜）' if any(a in days[best]['yi_raw'] for a in want) else ''
            if tag: last[tag] = idx
            md = lambda s: f"{int(s[5:7])}/{int(s[8:])}"
            days[best]['fix'].append(f"{act}{note} → 化解 {md(x['d'])}({x['w']}) {x['gz']}日{RISK_TXT[k]}")
            x['sched'] = f"已排 {md(days[best]['d'])}({days[best]['w']}) 先破解：{act}"
        x['onday'] = ONDAY.get(x['risk'], '') if x['lv'] in ('大凶', '凶') else ''
        if x['lv'] in ('吉', '大吉'):
            s, b = x['gz'][0], x['gz'][1]
            if s in '丙丁' or b in '巳午': kind = '財氣日：談價、收款、報價'
            elif b == '亥' or b == '未': kind = '三合木局：上線、發表、推產品'
            elif s in '甲乙' or b == '寅': kind = '食傷日：寫內容、做作品、上線功能'
            elif s == '戊': kind = '官星合身：送件、報考、跑公家機關'
            else: kind = '平穩吉日：處理累積的雜事'
            extra = []
            if any(a in x['yi_raw'] for a in ('交易', '立券', '纳财')): extra.append('通書宜交易：簽約、收款最好')
            if '开市' in x['yi_raw']: extra.append('通書宜開市：開張、上線')
            if '出行' in x['yi_raw']: extra.append('通書宜出行：拜訪、出差')
            x['loop'] = '；'.join([kind] + extra)
        else:
            x['loop'] = ''
        x['trade'] = {'大凶': '休息或最多 1 次', '凶': '減到 1–2 次', '平': '正常 3 次', '吉': '正常 3 次', '大吉': '正常 3 次，照計畫出手'}[x['lv']]

    os.makedirs('/home/claude/work/site', exist_ok=True)
    by = {}
    for x in days:
        x.pop('yi_raw'); x.pop('ji_raw')
        by.setdefault(x['d'][:4], []).append(x)
    for y, arr in by.items():
        with open(f'/home/claude/work/site/d{y}.json', 'w') as fh:
            fh.write('[\n' + ',\n'.join(json.dumps(a, ensure_ascii=False, separators=(',', ':')) for a in arr) + '\n]\n')
    json.dump(days, open('/home/claude/work/days.json', 'w'), ensure_ascii=False)
    print(n, Counter(x['lv'] for x in days), Counter(x['risk'] for x in days if x['lv'] in ('大凶', '凶')))
    print('thresholds', t_dx, t_x, t_p, t_j, 'dayun switch', switch_md, dys[3:6])
    return days


if __name__ == '__main__':
    d = main()
    for x in d[:10]:
        print(x['d'], x['w'], x['gz'], x['lv'], x['sc'], x['risk'], x['neg'][:2], '| fix:', x['fix'], '| sched:', x['sched'], '| loop:', x['loop'])
