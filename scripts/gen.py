from lunar_python import Solar
import json

TG = {'甲': ('傷官', '點子多但說話衝，合約易漏看'), '乙': ('食神', '作品與產品好推'),
      '丙': ('正財', '正財旺，收入與案子多'), '丁': ('偏財', '偏財外快機會，但易衝動投機'),
      '戊': ('正官', '公職、官方文件、升遷順'), '己': ('七殺', '壓力大、競爭多'),
      '庚': ('正印', '利讀書考試與貴人，但思慮重'), '辛': ('偏印', '想太多、拖延、情緒內耗'),
      '壬': ('劫財', '比劫奪財，防借錢與合夥糾紛'), '癸': ('比肩', '同儕競爭、花費多')}
SE = {'甲': '木', '乙': '木', '丙': '火', '丁': '火', '戊': '土', '己': '土', '庚': '金', '辛': '金', '壬': '水', '癸': '水'}
BE = {'子': '水', '丑': '土', '寅': '木', '卯': '木', '辰': '土', '巳': '火', '午': '火', '未': '土', '申': '金', '酉': '金', '戌': '土', '亥': '水'}
EV = {'火': 1, '木': 1, '土': 0, '金': -1, '水': -1}
CHONG = {frozenset('子午'), frozenset('丑未'), frozenset('寅申'), frozenset('卯酉'), frozenset('辰戌'), frozenset('巳亥')}
HAI = {frozenset('子未'), frozenset('丑午'), frozenset('寅巳'), frozenset('卯辰'), frozenset('申亥'), frozenset('酉戌')}
PO = {frozenset('子酉'), frozenset('卯午'), frozenset('丑辰'), frozenset('寅亥'), frozenset('巳申'), frozenset('未戌')}
HE = {frozenset('子丑'), frozenset('寅亥'), frozenset('卯戌'), frozenset('辰酉'), frozenset('巳申'), frozenset('午未')}
XING = {frozenset('子卯'), frozenset('丑戌'), frozenset('戌未'), frozenset('丑未'), frozenset('寅巳'), frozenset('巳申'), frozenset('寅申')}
PALACE = {'卯': '年柱（長輩、外部、太歲）', '丑': '月柱（工作、家宅）', '酉': '日時柱（自身健康、伴侶）'}

REM = {
    'blood': '捐血或抽血健檢、洗牙（以小血光應大）；騎車開車放慢',
    'elder': '到廟裡拜拜求平安符、多關心長輩；機車汽車保養或過火',
    'move': '以動制動：先大掃除、調整書桌或交易桌位置；不搬家不大裝修',
    'doc': '合約找專業看過、各種期限提前兩週辦',
    'hai': '低調少爭論，重要話當面講清楚',
    'po': '破財消災：主動捐款、布施或請家人吃飯',
    'jie': '不借錢、不作保，合夥帳目白紙黑字',
    'pian': '收入先存一半，不臨時加碼槓桿',
    'push': '推產品、上線新功能、衝業績',
    'guan': '辦官方手續、報考、談升遷',
    'sha': '工作量砍兩成、每週運動流汗',
    'yin': '交易降低每日次數、多曬太陽、限定每天一件主任務',
}


def month_note(gz, ybr):
    s, b = gz[0], gz[1]
    score = EV[SE[s]] + EV[BE[b]]
    notes, rems = [], []
    tg, tgm = TG[s]
    natal = [('卯', '卯'), ('丑', '丑'), ('酉', '酉')]
    for nb, _ in natal:
        p = frozenset(b + nb)
        pal = PALACE[nb]
        if b == nb == '酉':
            notes.append('酉酉自刑：自我苛責、小傷'); rems.append('blood'); score -= 1.5
        elif p in CHONG:
            if nb == '酉':
                notes.append('卯酉沖日時柱：血光、交通、身體、感情口角'); rems.append('blood'); score -= 2
            elif nb == '卯':
                notes.append('卯酉沖年柱：長輩、外部環境、車關'); rems.append('elder'); score -= 1.5
            else:
                notes.append('丑未沖月柱：工作、住所、家宅變動'); rems.append('move'); score -= 1.5
        elif p in XING:
            notes.append(f'{b}{nb}相刑{pal[:2]}：' + ('長輩與外部口舌' if nb == '卯' else '文件、法律糾紛')); rems.append('elder' if nb == '卯' else 'doc'); score -= 1
        elif p in HAI:
            notes.append(f'{b}{nb}相害{pal[:2]}：' + {'卯': '長輩或外部小人', '丑': '職場小人、同事口舌', '酉': '伴侶摩擦、小病痛'}[nb]); rems.append('hai'); score -= 0.5
        elif p in PO:
            notes.append(f'{b}{nb}相破{pal[:2]}：' + {'卯': '破財', '丑': '工作小破財', '酉': '家人口舌'}[nb]); rems.append('po'); score -= 0.5
        elif p in HE:
            notes.append(f'{b}{nb}相合{pal[:2]}：' + {'卯': '貴人、合作邀約', '丑': '工作人際穩定', '酉': '合作機會'}[nb]); score += 0.3
    if b in '亥未':
        notes.append(f'{b}與卯半合木局：食傷生財'); rems.append('push'); score += 1
    if b == '巳':
        notes.append('巳酉丑三合金局：想太多，但利讀書'); rems.append('yin'); score -= 0.5
    if frozenset(b + ybr) in CHONG:
        notes.append(f'與流年{ybr}相沖：全年最動盪月份之一'); score -= 2
    if EV[SE[s]] + EV[BE[b]] <= -2:
        notes.append('金水兩旺：情緒低、交易手感差'); rems.append('yin')
    # stem
    notes.insert(0, f'{tg}月：{tgm}')
    rems += {'劫財': ['jie'], '比肩': ['jie'], '偏財': ['pian'], '正財': ['push'], '食神': ['push'],
             '正官': ['guan'], '七殺': ['sha'], '偏印': ['yin'], '正印': ['yin'], '傷官': ['doc']}[tg]
    seen = []
    for r in rems:
        if r not in seen: seen.append(r)
    if score <= -2: lv = '高風險'
    elif score <= -0.5: lv = '注意'
    elif score < 1: lv = '普通'
    else: lv = '好月'
    return lv, '；'.join(notes[:4]), '；'.join(REM[r] for r in seen[:2])


SUM = {
 2028: ('戊申', 40, '中上', '正官年，戊癸合身，官印相生：公職考試、升遷、官方文件最順的一年；但申金使金更旺，財運偏弱、思慮重。',
        '利考試與穩定工作；不宜投機與大額投資，交易以保本為主。'),
 2029: ('己酉', 41, '最弱', '七殺年，流年與大運己酉伏吟，卯酉沖年柱（屬兔沖太歲），三酉自刑：45 歲前壓力最大、最需防血光與車關的一年，也要多注意長輩。',
        '立春前安太歲；年初捐血或抽血健檢；全年不擴張、不搬家、交易降倉。'),
 2030: ('庚戌', 42, '普通', '正印年，卯戌合年柱（合太歲）有貴人；但丑戌相刑月柱、酉戌相害日時，文件、法律與伴侶口角要留意。',
        '貴人合作可談，但每份合約找專業看過；與伴侶固定溝通時間。'),
 2031: ('辛亥', 43, '中上', '偏印年，亥卯半合木局：食傷生財，作品與產品最能變現；但亥水加重水勢，朋友合夥易爭財。也是己酉大運最後一年，明年換運前後容易有轉折。',
        '專心推一個產品；錢的往來白紙黑字；年底為換運預留緩衝資金。'),
 2032: ('壬子', 44, '偏弱', '劫財年，丁壬合走年干財星、子卯相刑年柱（刑太歲）：45 歲前最容易破財的一年；換入戊申大運，戊癸合身，工作與身分可能轉換。',
        '立春前安太歲；不借錢、不作保、不合夥新事業；破財消災主動捐款。'),
}

out = {}
for y in range(2028, 2033):
    ygz, age, lv, s1, s2 = SUM[y]
    rows = []
    d = Solar.fromYmd(y, 1, 1)
    seen = []
    for i in range(0, 372):
        sd = d.next(i); m = sd.getLunar().getMonthInGanZhiExact()
        if not seen or seen[-1][0] != m:
            seen.append((m, sd))
    seen = [x for x in seen if not (x[1].getMonth() == 1 and x[1].getDay() == 1)]
    seen = seen[:12]
    for idx, (m, sd) in enumerate(seen):
        nxt = seen[idx + 1][1] if idx + 1 < len(seen) else None
        end = nxt.next(-1) if nxt else Solar.fromYmd(y + 1, 1, 5)
        # month in jan belongs to previous year's branch
        ybr = (Solar.fromYmd(y - 1, 6, 1) if sd.getMonth() == 1 else Solar.fromYmd(y, 6, 1)).getLunar().getYearZhi()
        lvl, note, rem = month_note(m, ybr)
        rows.append(f'| {sd.getMonth()}/{sd.getDay()}–{end.getMonth()}/{end.getDay()} | {m} | {lvl} | {note} | {rem} |')
    md = (f'# {y} {ygz}年（{age} 歲）\n\n**整體：{lv}。**{s1}\n\n**全年策略：**{s2}\n\n'
          f'1 月（丑月）仍屬前一年的命理年，立春（約 2/4）後才換新流年。\n\n'
          '| 期間 | 月柱 | 等級 | 注意事項 | 破解之法 |\n| --- | --- | --- | --- | --- |\n' + '\n'.join(rows))
    out[y] = md
json.dump(out, open('/home/claude/work/years.json', 'w'), ensure_ascii=False)

