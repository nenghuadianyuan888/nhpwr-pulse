# -*- coding: utf-8 -*-
"""5000 关键词库解析：词根聚类 → 产品栏目 / 场景 / 地区 / 问句 / 英文 五类落点。"""
import json, csv, io, os, re, collections

BASE = os.path.dirname(os.path.abspath(__file__))
KWJSON = os.path.join(BASE, "data", "kw.json")
PLAN = os.path.join(BASE, "data", "plan.json")

SUF = ['生产厂家', '厂家直销', '厂家价格', '厂家报价', '供应商', '供货商', '价格表', '报价单', '多少钱',
       '非标定制', '工作原理', '技术参数', '选型手册', '选型计算', '维修保养', '接线图', '电路图',
       '设计方案', '技术协议', '说明书', '哪家好', '厂家', '价格', '报价', '定制', '原理', '参数',
       '选型', '型号', '维修', '保养', '应用', '案例', '公司', '品牌', '现货', '批发', '采购', '直销',
       '功率', '效率', '波形', '上升沿', '测试', '故障', '加工', '系统', '改造', '升级', '图片', '规格',
       '方案', '技术', '规格书']
SUF.sort(key=len, reverse=True)


def root_of(kw):
    t = kw
    changed = True
    while changed:
        changed = False
        for s in SUF:
            if t.endswith(s) and len(t) > len(s) + 1:
                t = t[:-len(s)]
                changed = True
                break
    return t


def intent_of(kw):
    if any(s in kw for s in ('多少钱', '价格', '报价', '价格表', '报价单')):
        return 'price'
    if any(s in kw for s in ('厂家', '供应商', '供货商', '直销', '批发', '采购', '哪家好', '公司', '品牌', '现货')):
        return 'buy'
    if any(s in kw for s in ('原理', '工作原理', '参数', '技术参数', '波形', '效率', '功率', '上升沿', '测试', '故障', '电路图', '接线图')):
        return 'tech'
    if any(s in kw for s in ('选型', '选型手册', '方案', '设计方案', '技术协议', '定制')):
        return 'select'
    if any(s in kw for s in ('维修', '保养', '维修保养', '说明书')):
        return 'service'
    return 'learn'


PINYIN = {
    '高压': 'gaoya', '大功率': 'dadonglv', '中功率': 'zhonggonglv', '小功率': 'xiaogonglv',
    '高频': 'gaopin', '中频': 'zhongpin', '低频': 'dipin', '纳秒': 'namiao', '微秒': 'weimiao',
    '毫秒': 'haomiao', '皮秒': 'pimiao', '窄脉冲': 'zhaipulse', '短脉冲': 'duanpulse',
    '长脉冲': 'changpulse', '方波': 'fangbo', '矩形波': 'juxingbo', '梯形波': 'tixingbo',
    '双极性': 'shuangjixing', '单极性': 'danjixing', '正负双极性': 'zhengfu',
    '可编程': 'kebiancheng', '程控': 'chengkong', '数控': 'shukong', '智能': 'zhineng',
    '数字化': 'shuzihua', '模块化': 'mokuaihua', '水冷': 'shuileng', '风冷': 'fengleng',
    '油浸': 'youjin', '便携式': 'bianxieshi', '机架式': 'jiajishi', '防爆': 'fangbao',
    '工业级': 'gongyeji', '科研级': 'keyanji', '恒流': 'hengliliu', '恒压': 'hengya',
    '脉冲电源柜': 'guiti', '脉冲电源': 'pulse', '脉冲电源装置': 'zhuangzhi',
    '脉冲电源模块': 'mokuai', '脉冲电源机箱': 'jixiang', '脉冲电源一体机': 'yitiji',
    '脉冲电源控制柜': 'kongzhi-gui', '脉冲电源整流柜': 'zhengliu-gui',
    '脉冲电源测试台': 'ceshitai', '脉冲电源老化台': 'laohuat',
    '高精度': 'gaojingdu', '低纹波': 'diwenbo', '高稳定': 'gaowending', '大电流': 'dadianliu',
}
CITY_PY = {
    '山东': 'shandong', '江苏': 'jiangsu', '浙江': 'zhejiang', '广东': 'guangdong', '上海': 'shanghai',
    '北京': 'beijing', '天津': 'tianjin', '河北': 'hebei', '河南': 'henan', '湖北': 'hubei',
    '湖南': 'hunan', '安徽': 'anhui', '福建': 'fujian', '江西': 'jiangxi', '山西': 'shanxi',
    '陕西': 'shaanxi', '辽宁': 'liaoning', '吉林': 'jilin', '黑龙江': 'heilongjiang',
    '四川': 'sichuan', '重庆': 'chongqing', '云南': 'yunnan', '贵州': 'guizhou', '广西': 'guangxi',
    '海南': 'hainan', '甘肃': 'gansu', '青海': 'qinghai', '宁夏': 'ningxia', '新疆': 'xinjiang',
    '内蒙': 'neimenggu', '内蒙古': 'neimenggu', '西藏': 'xizang',
    '济南': 'jinan', '青岛': 'qingdao', '淄博': 'zibo', '潍坊': 'weifang', '烟台': 'yantai',
    '泰安': 'taian', '济宁': 'jining', '临沂': 'linyi', '德州': 'dezhou', '聊城': 'liaocheng',
    '滨州': 'binzhou', '菏泽': 'heze', '枣庄': 'zaozhuang', '日照': 'rizhao', '威海': 'weihai',
    '东营': 'dongying', '莱芜': 'laiwu', '苏州': 'suzhou', '无锡': 'wuxi', '常州': 'changzhou',
    '南京': 'nanjing', '南通': 'nantong', '徐州': 'xuzhou', '盐城': 'yancheng', '扬州': 'yangzhou',
    '杭州': 'hangzhou', '宁波': 'ningbo', '温州': 'wenzhou', '绍兴': 'shaoxing', '台州': 'taizhou',
    '嘉兴': 'jiaxing', '金华': 'jinhua', '广州': 'guangzhou', '深圳': 'shenzhen', '东莞': 'dongguan',
    '佛山': 'foshan', '中山': 'zhongshan', '珠海': 'zhuhai', '惠州': 'huizhou', '汕头': 'shantou',
    '成都': 'chengdu', '武汉': 'wuhan', '长沙': 'changsha', '郑州': 'zhengzhou', '西安': 'xian',
    '合肥': 'hefei', '南昌': 'nanchang', '太原': 'taiyuan', '石家庄': 'shijiazhuang',
    '唐山': 'tangshan', '保定': 'baoding', '洛阳': 'luoyang', '沈阳': 'shenyang', '大连': 'dalian',
    '长春': 'changchun', '哈尔滨': 'haerbin', '昆明': 'kunming', '贵阳': 'guiyang', '南宁': 'nanning',
    '福州': 'fuzhou', '厦门': 'xiamen', '泉州': 'quanzhou', '兰州': 'lanzhou', '乌鲁木齐': 'wulumuqi',
    '呼和浩特': 'huhehaote', '银川': 'yinchuan', '西宁': 'xining', '拉萨': 'lasa', '海口': 'haikou',
    '昆山': 'kunshan', '江门': 'jiangmen', '肇庆': 'zhaoqing', '莆田': 'putian', '漳州': 'zhangzhou',
}


def load_rows():
    d = json.load(open(KWJSON, encoding='utf-8'))
    rows = list(csv.reader(io.StringIO(d['csv'])))[1:]
    out = []
    for r in rows:
        if len(r) > 2 and r[0].strip():
            out.append(dict(seq=int(r[0]), kw=r[1].strip(), typ=r[2].strip(),
                            intent=r[3].strip(), landing=r[4].strip()))
    return out


def build_plan():
    rows = load_rows()
    prod = [r for r in rows if r['typ'] == '产品核心词']
    scene = [r for r in rows if r['typ'] == '场景应用词']
    longt = [r for r in rows if r['typ'] == '组合长尾词']
    en = [r for r in rows if r['typ'] == '英文外贸词']

    groups = collections.OrderedDict()
    for r in prod:
        groups.setdefault(root_of(r['kw']), []).append(r)
    # 只保留词根聚类（>=3 个词）作为栏目；散词并入“基础产品”栏目
    cats = []
    misc = []
    for g, lst in groups.items():
        if len(lst) >= 3:
            cats.append((g, lst))
        else:
            misc.extend(lst)
    # 属性词根在前，按 desc 长度排序，基础/形态词根归入“整机与柜体”
    def attr_rank(item):
        g, lst = item
        base = g.replace('脉冲电源', '')
        order = ['高压', '大功率', '中功率', '小功率', '高频', '中频', '低频', '纳秒', '微秒', '毫秒',
                 '皮秒', '窄脉冲', '短脉冲', '长脉冲', '方波', '矩形波', '梯形波', '单极性', '双极性',
                 '正负双极性', '可编程', '程控', '数控', '智能', '数字化', '模块化', '恒流', '恒压',
                 '高精度', '低纹波', '高稳定', '大电流', '水冷', '风冷', '油浸', '便携式', '机架式',
                 '防爆', '工业级', '科研级']
        if base in order:
            return order.index(base)
        return 100
    cats.sort(key=attr_rank)

    # 场景词根
    sc = collections.OrderedDict()
    for r in scene:
        k = r['kw']
        k = re.sub(r'(脉冲电源|电源)', '', k)
        k = re.sub(r'(用|专用|高压|大功率|双极性|可编程|纳秒|厂家|定制|选型|价格|方案|应用|系统|参数|改造|升级|原理|案例)$', '', k)
        k = re.sub(r'^脉冲电源在?', '', k)
        k = k.replace('中的应用', '').replace('应用', '')
        sc.setdefault(k or '通用', []).append(r)

    # 地区
    reg = collections.OrderedDict()
    pat = re.compile(r'^([\u4e00-\u9fa5]{2,4})(脉冲电源|高压脉冲电源|大功率脉冲电源)(厂家|定制|生产厂家)?$')
    qa = []
    for r in longt:
        m = pat.match(r['kw'])
        if m:
            city = re.sub(r'高压$', '', m.group(1))
            reg.setdefault(city, []).append(r)
        else:
            qa.append(r)

    # 英文词根
    enr = collections.OrderedDict()
    for r in en:
        k = re.sub(r' (manufacturer|supplier|factory|price|custom|for sale|China|OEM|datasheet|wholesale)$', '', r['kw'])
        enr.setdefault(k, []).append(r)

    plan = dict(
        cats=[dict(root=g, slug=PINYIN.get(g) or PINYIN.get(g.replace('脉冲电源', '')) or PINYIN.get(g.replace('电源', '')) or 'cat%d' % i,
                   kws=[dict(kw=x['kw'], intent=intent_of(x['kw']), intent_cn=x['intent']) for x in lst])
              for i, (g, lst) in enumerate(cats)],
        misc=[dict(kw=x['kw'], intent=intent_of(x['kw']), intent_cn=x['intent']) for x in misc],
        scenes=[dict(root=g, kws=[dict(kw=x['kw'], intent_cn=x['intent']) for x in lst])
                for g, lst in sc.items() if len(lst) >= 3],
        scene_misc=[dict(kw=x['kw']) for g, lst in sc.items() if len(lst) < 3 for x in lst],
        regions=[dict(city=g, slug=CITY_PY.get(g, 'c%d' % i),
                      kws=[dict(kw=x['kw'], intent_cn=x['intent']) for x in lst])
                 for i, (g, lst) in enumerate(reg.items())],
        qa=[dict(kw=x['kw'], intent_cn=x['intent']) for x in qa],
        en=[dict(root=g, kws=[x['kw'] for x in lst]) for g, lst in enr.items()],
        counts=dict(total=len(rows), prod=len(prod), scene=len(scene), long=len(longt), en=len(en)),
    )
    json.dump(plan, open(PLAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return plan


if __name__ == '__main__':
    p = build_plan()
    print('cats', len(p['cats']), 'misc', len(p['misc']))
    for c in p['cats']:
        print(' ', c['root'], len(c['kws']), c['slug'])
    print('scenes', len(p['scenes']), [s['root'] for s in p['scenes']][:60])
    print('scene_misc', len(p['scene_misc']))
    print('regions', len(p['regions']), [r['city'] for r in p['regions']])
    print('qa', len(p['qa']))
    print('en', len(p['en']), p['counts'])
