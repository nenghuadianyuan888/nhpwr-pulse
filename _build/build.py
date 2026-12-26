# -*- coding: utf-8 -*-
"""脉冲电源企业站生成器：5000 关键词库 → 静态站（中文根目录 + /en）。
用法：python3 build.py            # 全量构建
      python3 build.py --limit 60 # 抽样构建（调试）
"""
import os, sys, re, json, math, html, datetime, hashlib, shutil, argparse, random
from jinja2 import Environment, FileSystemLoader, select_autoescape
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kwdata, kwcopy, kwscene, kwqa
from kwprof import H, pick, profile_of

ROOT = os.environ.get('NH_OUT') or os.path.dirname(HERE)
TPL = os.path.join(HERE, 'templates')
ASSETS = os.path.join(HERE, 'assets')
DOMAIN = 'https://pulse.nhpwr.com'
SITE_NAME = '脉冲电源'
TODAY = datetime.date(*[int(x) for x in (os.environ.get('NH_TODAY') or datetime.date.today().isoformat()).split('-')])

CO = dict(name='济南能华机电设备有限公司', short='济南能华机电', tel='0531-68684888',
          mobile='18766446695', whatsapp='+8618766446695', email='18766446695@163.com',
          addr='济南市高新区联合财富广场1号楼1506', hours='周一至周六 08:30–18:00',
          wechat='18766446695')

COMPANY = CO
CO['company'] = CO

GROUPS = [
    ('按电压与功率', 'voltage-power', ['高压', '大功率', '中功率', '小功率', '大电流']),
    ('按频率与脉宽', 'frequency-width', ['高频', '中频', '低频', '纳秒', '微秒', '毫秒', '皮秒', '窄脉冲', '短脉冲', '长脉冲']),
    ('按波形与极性', 'waveform', ['方波', '矩形波', '梯形波', '单极性', '双极性', '正负双极性']),
    ('按控制方式', 'control', ['可编程', '程控', '数控', '智能', '数字化', '恒流', '恒压']),
    ('按结构与冷却', 'structure', ['水冷', '风冷', '油浸', '便携式', '机架式', '防爆', '模块化']),
    ('按等级与精度', 'grade', ['工业级', '科研级', '高精度', '低纹波', '高稳定']),
    ('整机与柜体', 'cabinet', ['柜', '装置', '模块', '机箱', '一体机', '控制柜', '整流柜', '测试台', '老化台']),
]

SUF_SLUG = {'': '', '厂家': 'changjia', '价格': 'jiage', '报价': 'baojia', '定制': 'dingzhi',
            '原理': 'yuanli', '工作原理': 'gongzuoyuanli', '参数': 'canshu', '技术参数': 'jishucanshu',
            '选型': 'xuanxing', '型号': 'xinghao', '维修': 'weixiu', '供应商': 'gongyingshang',
            '生产厂家': 'shengchanchangjia', '哪家好': 'najiahao', '多少钱': 'duoshaoqian',
            '批发': 'pifa', '说明书': 'shuomingshu', '接线图': 'jiexiantu', '电路图': 'dianlutu',
            '设计方案': 'shejifangan', '应用': 'yingyong', '公司': 'gongsi', '品牌': 'pinpai',
            '现货': 'xianhuo', '价格表': 'jiagebiao', '采购': 'caigou', '直销': 'zhixiao',
            '功率': 'gonglv', '效率': 'xiaolv', '波形': 'boxing', '上升沿': 'shangshengyan',
            '测试': 'ceshi', '故障': 'guzhang', '维修保养': 'weixiubaoyang', '选型手册': 'xuanxingshouce',
            '供货商': 'gonghuoshang', '非标定制': 'feibiaodingzhi', '加工': 'jiagong',
            '系统': 'xitong', '系统厂家': 'xitongchangjia', '系统定制': 'xitongdingzhi'}

SCENE_SLUG = {
    '电镀': 'electroplating', '硬质阳极氧化': 'hard-anodizing', '微弧氧化': 'micro-arc-oxidation',
    '电解抛光': 'electropolishing', '电化学加工': 'ecm', '电火花加工': 'edm',
    '等离子体': 'plasma', '等离子清洗': 'plasma-cleaning', '等离子刻蚀': 'plasma-etching',
    '等离子喷涂': 'plasma-spray', '磁控溅射': 'magnetron-sputtering', '离子镀': 'ion-plating',
    '真空镀膜': 'vacuum-coating', 'PVD镀膜': 'pvd-coating', 'OLED蒸镀': 'oled-evaporation',
    '激光泵浦': 'laser-pumping', '激光打标': 'laser-marking', '激光清洗': 'laser-cleaning',
    '激光焊接': 'laser-welding', '静电除尘': 'esp', '电除尘': 'electrostatic-precipitator',
    '静电喷涂': 'electrostatic-spray', '静电纺丝': 'electrospinning', '静电分选': 'electrostatic-separation',
    '静电植绒': 'flocking', '工业废水处理': 'wastewater', '电絮凝': 'electrocoagulation',
    '污泥处理': 'sludge', '脱硫脱硝': 'desox', '臭氧发生': 'ozone', '电解水制氢': 'hydrogen',
    '电解制氯': 'chlorine', '电池化成': 'battery-formation', '锂电池测试': 'battery-test',
    '超级电容充电': 'supercapacitor', '脉冲充磁': 'magnetizing', '电磁成形': 'electromagnetic-forming',
    '电磁发射': 'electromagnetic-launch', '脉冲磁场': 'pulsed-magnetic-field',
    '材料表面改性': 'surface-modification', '金属表面强化': 'surface-hardening',
    '加速器': 'accelerator', '电子束': 'electron-beam', '离子注入': 'ion-implantation',
    '半导体': 'semiconductor', '光伏电池': 'photovoltaic', '医疗器械': 'medical',
    '空气净化': 'air-purification', '油烟净化': 'fume-purification',
}

NEWS_CATS = [('tech', '技术文章'), ('qa', '选型问答'), ('case', '应用案例'), ('company', '公司动态')]


def esc(s):
    return html.escape(str(s), quote=True)


def slug_of(s):
    return SCENE_SLUG.get(s, 'kw-%d' % (H(s) % 100000))


class Builder:
    def __init__(self, limit=0):
        self.out = ROOT
        self.env = Environment(loader=FileSystemLoader(TPL), autoescape=select_autoescape(['html']),
                               trim_blocks=True, lstrip_blocks=True)
        self.plan = kwdata.build_plan()
        self.limit = limit
        self.urls = []
        self.pages = 0
        self.articles = []
        self._setup_images()
        self._setup_cats()
        self._setup_scenes()

    # ---------------------------------------------------------------- 结构
    def _setup_cats(self):
        self.cats = []
        for c in self.plan['cats']:
            attr = c['root'].replace('脉冲电源', '') or c['root']
            for gname, gslug, attrs in GROUPS:
                if attr in attrs:
                    group = (gname, gslug)
                    break
            else:
                group = GROUPS[6][:2]
            c['attr'] = attr
            c['group'] = group[0]
            c['group_slug'] = group[1]
            c['url'] = '/products/%s/' % c['slug']
            c['name'] = c['root']
            from kwprof import profile_of as _pf
            _pr = _pf(c['root'])[1]
            c['img'] = self.img_for(c['slug'])
            c['count'] = len(c['kws'])
            c['desc'] = '%s–%s，频率 %s，%s。' % (kwcopy.p_range(_pr), kwcopy.v_range(_pr), _pr['freq'], _pr['cool'])
            self.cats.append(c)
        # 栏目分组目录
        self.groups = []
        for gname, gslug, _ in GROUPS:
            sub = [c for c in self.cats if c['group_slug'] == gslug]
            if sub:
                self.groups.append(dict(name=gname, slug=gslug, url='/products/%s/' % gslug, cats=sub))

    def _setup_scenes(self):
        self.scenes = []
        for s in self.plan['scenes']:
            root = s['root']
            prof = kwscene.SCENES.get(root, kwscene.SCENES['电镀'])
            s['slug'] = slug_of(root)
            s['url'] = '/solutions/%s/' % s['slug']
            s['prof'] = prof
            s['name'] = root
            s['img'] = self.img_for(root)
            self.scenes.append(s)

    def _setup_images(self):
        self.b_imgs = sorted(f[:-5] for f in os.listdir(os.path.join(ASSETS, 'img', 'b')) if f.endswith('.webp'))
        self.p_imgs = sorted(f[:-5] for f in os.listdir(os.path.join(ASSETS, 'img', 'p')) if f.endswith('.webp'))

    def rel_cards(self, n=3):
        return [dict(name=c['name'], url=c['url'], tag=c['group'], note='产品栏目', img=c['img'])
                for c in self.cats[:n]]

    def img_for(self, key, ban=False):
        pool = self.b_imgs if ban else self.p_imgs
        return pool[H(key) % len(pool)]

    # ---------------------------------------------------------------- 渲染
    def base_ctx(self, **kw):
        nav_groups = [dict(name=g['name'], url=g['url']) for g in self.groups]
        nav_scenes = [dict(name=s['name'], url=s['url']) for s in self.scenes[:10]]
        foot_cats = [dict(name=c['name'], url=c['url']) for c in self.cats[:8]]
        if not kw.get('alt_zh'):
            kw['alt_zh'] = kw.get('canonical', DOMAIN + '/')
        ctx = dict(co=CO, base='', site_url=DOMAIN, year=TODAY.year,
                   nav_groups=nav_groups, nav_scenes=nav_scenes, foot_cats=foot_cats,
                   news_cats=[dict(slug=s, name=n) for s, n in NEWS_CATS], stat=self.stat(),
                   jsonld=[], keywords='')
        ctx.update(kw)
        return ctx

    def stat(self):
        return dict(updated=TODAY.strftime('%Y-%m-%d'), pages='@@PAGES@@', sitemap_files=3,
                    sitemap_date=TODAY.strftime('%Y-%m-%d'), schema_types=7,
                    indexnow=TODAY.strftime('%Y-%m-%d 06:30'), llms='已发布',
                    content_date=TODAY.strftime('%Y-%m-%d'), products='{:,}'.format(len(self.cats)),
                    news='{:,}'.format(max(len(self.articles), 0)), rss='已启用')

    def render(self, tpl, path, **ctx):
        cr = ctx.get('crumb')
        if cr:
            ctx['crumb'] = [dict(name=x[0], url=x[1]) if isinstance(x, (tuple, list)) else x for x in cr]
        htmls = self.env.get_template(tpl).render(**self.base_ctx(**ctx))
        htmls = re.sub(r'<!--(?!\[if).*?-->', '', htmls, flags=re.S)
        htmls = re.sub(r'\n[ \t]+', '\n', htmls)
        htmls = re.sub(r'>\n+<', '><', htmls)
        full = os.path.join(self.out, path.lstrip('/'))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, 'w', encoding='utf-8').write(htmls)
        self.pages += 1
        return htmls

    def add(self, url, pri=0.6, freq='weekly'):
        self.urls.append((url, TODAY.strftime('%Y-%m-%d'), pri, freq))

    # ---------------------------------------------------------------- JSON-LD
    def ld_org(self):
        return json.dumps(dict({
            '@context': 'https://schema.org', '@type': 'Organization', '@id': DOMAIN + '/#org',
            'name': CO['name'], 'alternateName': '能华脉冲电源', 'url': DOMAIN + '/',
            'logo': DOMAIN + '/assets/logo.svg', 'telephone': CO['tel'], 'email': CO['email'],
            'address': {'@type': 'PostalAddress', 'streetAddress': CO['addr'], 'addressLocality': '济南市',
                        'addressRegion': '山东省', 'postalCode': '250101', 'addressCountry': 'CN'},
            'contactPoint': [{'@type': 'ContactPoint', 'telephone': CO['mobile'], 'contactType': 'sales',
                              'areaServed': 'CN', 'availableLanguage': ['zh-CN', 'en']}],
            'sameAs': []}), ensure_ascii=False)

    def ld_web(self):
        return json.dumps({'@context': 'https://schema.org', '@type': 'WebSite', '@id': DOMAIN + '/#site',
                           'url': DOMAIN + '/', 'name': CO['name'] + ' · 脉冲电源',
                           'publisher': {'@id': DOMAIN + '/#org'}, 'inLanguage': 'zh-CN',
                           'potentialAction': {'@type': 'SearchAction',
                                               'target': DOMAIN + '/news/?q={search_term_string}',
                                               'query-input': 'required name=search_term_string'}}, ensure_ascii=False)

    def ld_crumb(self, items):
        return json.dumps({'@context': 'https://schema.org', '@type': 'BreadcrumbList',
                           'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n,
                                                'item': DOMAIN + u} for i, (n, u) in enumerate(items)]}, ensure_ascii=False)

    def ld_faq(self, faqs):
        return json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage',
                           'mainEntity': [{'@type': 'Question', 'name': q,
                                           'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faqs]},
                          ensure_ascii=False)

    def ld_product(self, name, desc, url, img):
        return json.dumps({'@context': 'https://schema.org', '@type': 'Product', 'name': name,
                           'description': desc, 'url': DOMAIN + url, 'image': DOMAIN + '/assets/img/' + img + '.webp',
                           'brand': {'@type': 'Brand', 'name': '能华机电'},
                           'manufacturer': {'@id': DOMAIN + '/#org'},
                           'offers': {'@type': 'AggregateOffer', 'priceCurrency': 'CNY', 'lowPrice': '6000',
                                      'highPrice': '800000', 'offerCount': '39', 'availability': 'https://schema.org/InStock',
                                      'seller': {'@id': DOMAIN + '/#org'}}}, ensure_ascii=False)

    # ---------------------------------------------------------------- 产品
    def cat_kw_rows(self, cat):
        rows = []
        for k in cat['kws']:
            suf = k['kw'].replace(cat['root'], '') if k['kw'].startswith(cat['root']) else None
            if suf is None:
                continue
            rows.append(dict(kw=k['kw'], suf=suf, url=cat['url'] + (SUF_SLUG.get(suf, 'k%d' % (H(k['kw']) % 9999)) + '/'), intent=k['intent']))
        return rows

    def build_product_pages(self):
        # 产品中心首页
        self.render('products.html', 'products/index.html', h1='产品中心：脉冲电源全系列',
                    title='脉冲电源产品中心_高压/大功率/纳秒脉冲电源选型_%s' % CO['name'],
                    desc='脉冲电源产品中心：按电压功率、频率脉宽、波形极性、控制方式、结构与精度分类，覆盖 1 kW–600 kW、6 V–100 kV，'
                         '每个栏目附参数表、选型计算与报价区间。',
                    canonical=DOMAIN + '/products/', crumb=[('首页', '/'), ('产品中心', '/products/')],
                    groups=self.groups, total=len(self.cats), nav_on='products',
                    b_img='', b_sub='按工况定参数的脉冲电源：1 kW–600 kW、6 V–100 kV，覆盖电镀、氧化、等离子、静电除尘、电解与科研脉冲功率。',
                    b_meta=['%d 个产品栏目' % len(self.cats), '39 类工艺关键词', '图纸与参数逐台确认'],
                    jsonld=[self.ld_org(), self.ld_crumb([('首页', '/'), ('产品中心', '/products/')])],
                    og_image='/assets/img/hero-hall.webp')
        self.add('/products/', 0.9)

        # 分组页
        for g in self.groups:
            self.render('products.html', 'products/%s/index.html' % g['slug'],
                        h1=g['name'] + '：脉冲电源',
                        title='%s脉冲电源_%s' % (g['name'], CO['name']),
                        desc='%s分类下的脉冲电源栏目：%s。附参数表、选型要点与报价区间。' % (g['name'], '、'.join(c['name'] for c in g['cats'])),
                        canonical=DOMAIN + g['url'], crumb=[('首页', '/'), ('产品中心', '/products/'), (g['name'], g['url'])],
                        groups=[g], total=len(g['cats']), nav_on='products', b_img=self.img_for(g['slug'], True),
                        b_sub='、'.join(c['name'] for c in g['cats']),
                        b_meta=['%d 个栏目' % len(g['cats'])], jsonld=[self.ld_crumb([('首页', '/'), ('产品中心', '/products/'), (g['name'], g['url'])])],
                        og_image='/assets/img/b/%s.webp' % self.img_for(g['slug'], True))
            self.add(g['url'], 0.7)

        cats = self.cats[:self.limit] if self.limit else self.cats
        for cat in cats:
            rows = self.cat_kw_rows(cat)
            base = [r for r in rows if r['suf'] == '']
            base = base[0] if base else rows[0]
            content = kwcopy.page_content(cat['root'], base['kw'])
            related = [dict(name=r['kw'], url=r['url'], tag=cat['attr'], note=cat['name'], img=self.img_for(r['kw'])) for r in rows if r['suf'] in ('厂家', '价格', '原理', '选型', '参数')]
            kws = [dict(kw=r['kw'], url=r['url']) for r in rows if r['suf'] != '']
            title = '%s_%s_%s_%s' % (base['kw'], base['kw'] + '厂家', base['kw'] + '价格', CO['name'])
            desc = content['key'][:150]
            crumb = [('首页', '/'), ('产品中心', '/products/'), (cat['group'], '/products/%s/' % cat['group_slug']), (cat['name'], cat['url'])]
            faqs = [b[1] for s in content['sections'] for b in s[1] if b[0] == 'faq'][0]
            self.render('doc.html', 'products/%s/index.html' % cat['slug'],
                        h1=base['kw'], title=title, desc=desc, canonical=DOMAIN + cat['url'],
                        crumb=crumb, b_sub=content['key'], b_meta=[cat['group'], '%d 个相关关键词' % len(rows), '参数与报价按协议核定'],
                        b_img=self.img_for(cat['slug'], True), keybox=dict(text=content['key'], facts=content['facts']),
                        sections=content['sections'], kw_list=kws[:38], kw_title='本栏目相关关键词',
                        related_cards=related, side_params=[('功率', kwcopy.p_range(profile_of(cat['root'])[1])),
                                                          ('电压', kwcopy.v_range(profile_of(cat['root'])[1])),
                                                          ('频率', content['freq']), ('占空比', content['duty'])],
                        side_list=dict(title='同一分组', items=[dict(name=c['name'], url=c['url'], count='') for c in self.groups[[g['slug'] for g in self.groups].index(cat['group_slug'])]['cats'][:10]]),
                        nav_on='products', jsonld=[self.ld_org(), self.ld_crumb([(n, u) for n, u in crumb] + [(base['kw'], cat['url'])]),
                                                   self.ld_faq(faqs), self.ld_product(base['kw'], desc, cat['url'], self.img_for(cat['slug'], True))],
                        og_image='/assets/img/b/%s.webp' % self.img_for(cat['slug'], True),
                        og_type='product', aside_tag=cat['name'] + ' 询价')
            self.add(cat['url'], 0.8)

            # 子关键词页
            for r in rows:
                if r['suf'] == '':
                    continue
                c2 = kwcopy.page_content(cat['root'], r['kw'])
                faqs2 = [b[1] for s in c2['sections'] for b in s[1] if b[0] == 'faq'][0]
                rel = [dict(name=x['kw'], url=x['url'], tag=cat['attr'], note=cat['name'], img=self.img_for(x['kw'])) for x in rows if x['suf'] in ('厂家', '价格', '选型') and x['suf'] != r['suf']][:6]
                t2 = '%s_%s_%s_%s' % (r['kw'], cat['root'], cat['root'] + '选型', CO['name'])
                self.render('doc.html', 'products/%s/%s/index.html' % (cat['slug'], r['url'].rstrip('/').split('/')[-1]),
                            h1=r['kw'], title=t2, desc=c2['key'][:150], canonical=DOMAIN + r['url'],
                            crumb=crumb + [(r['kw'], r['url'])],
                            b_sub=c2['key'], b_meta=[cat['group'], cat['name'], '按技术协议核定'],
                            b_img=self.img_for(r['kw'], True),
                            keybox=dict(text=c2['key'], facts=c2['facts']), sections=c2['sections'],
                            kw_list=[dict(kw=x['kw'], url=x['url']) for x in rows if x['kw'] != r['kw']][:20],
                            kw_title='同系列关键词', related_cards=rel, nav_on='products',
                            side_list=dict(title='本栏目关键词', items=[dict(name=x['kw'], url=x['url'], count='') for x in rows[:12]]),
                            jsonld=[self.ld_crumb([(n, u) for n, u in crumb] + [(r['kw'], r['url'])]), self.ld_faq(faqs2)],
                            og_image='/assets/img/b/%s.webp' % self.img_for(r['kw'], True), og_type='article',
                            aside_tag=cat['name'] + ' 询价')
                self.add(r['url'], 0.6)

    # ---------------------------------------------------------------- 场景
    def build_scene_pages(self):
        self.render('solutions_index.html', 'solutions/index.html',
                    h1='应用方案：按工艺选脉冲电源', title='脉冲电源应用方案_电镀/氧化/等离子/静电除尘_%s' % CO['name'],
                    desc='按工艺分类的脉冲电源应用方案：电镀、硬质阳极氧化、微弧氧化、等离子、真空镀膜、静电除尘、水处理、电解制氢、电池化成等 49 个场景，附工艺参数与配置建议。',
                    canonical=DOMAIN + '/solutions/', crumb=[('首页', '/'), ('应用方案', '/solutions/')],
                    scenes=self.scenes, nav_on='solutions', b_img=self.img_for('solutions', True),
                    b_sub='49 个下游工艺场景：给出电源参数、现场痛点与配置建议，可直接用于技术协议。',
                    b_meta=['49 个场景', '1100 条场景关键词', '按工艺窗口定参数'],
                    jsonld=[self.ld_crumb([('首页', '/'), ('应用方案', '/solutions/')])],
                    og_image='/assets/img/b/%s.webp' % self.img_for('solutions', True))
        self.add('/solutions/', 0.8)
        scenes = self.scenes[:self.limit] if self.limit else self.scenes
        for s in scenes:
            prof = s['prof']
            rows = kwscene.scene_rows(prof)
            rel_cards = self.rel_cards()
            kws = [dict(kw=k['kw'], url=s['url'] + '#kw') for k in s['kws']]
            sections = [
                ('工艺背景', [('p', prof['proc']),
                          ('p', '这个工艺对电源的核心要求是：%s；%s；%s。下面的参数区间来自同类槽体与产线的通用配置，'
                                '具体项目按槽液体系、工件面积与节拍调整。' % (prof['volt'], prof['freq'], prof['pol']))]),
                ('电源参数要求', [('table', rows),
                            ('p', '上表为工艺常用区间，非设备极限；订货时把实际值写入技术协议，并注明测量条件。')]),
                ('现场常见问题', [('ul', ['%s —— 处理办法：%s' % (p_, pick([
                    '把峰值电流与占空比分开设定，先在低占空比下找到稳定点。',
                    '增加输出阻尼或调整斜率，避免容性负载冲击。',
                    '与槽液循环、温控联锁，参数随温度做小幅补偿。',
                    '按实际波形校正控制参数，并留存基线记录。'], p_ + s['name'])) for p_ in prof['pains']])]),
                ('推荐配置', [('p', prof['cfg'] + '。'),
                          ('table2', [['配置项', '建议'],
                                      ['电源形式', prof['pol']],
                                      ['功率', prof['cfg'].split('，')[-1] if '，' in prof['cfg'] else '按槽体核算'],
                                      ['冷却', '水冷为主，具备循环水条件时优先水冷'],
                                      ['控制', '配方化参数 + 电流/电压/温度记录'],
                                      ['联锁', '槽液循环、温控、行车到位信号']])]),
                ('验收指标', [('ul', prof['kpi']),
                          ('p', '验收建议按工艺结果而非仅按电源参数：连续运行 2 h，抽检 3 个批次的外观与膜厚/镀层分布，'
                                '并把波形截图与参数记录作为基线留存。')]),
            ]
            faqs = [
                ('%s用什么电源？' % s['name'], '常规用%s，%s，功率按槽体与节拍核算。' % (prof['pol'], prof['cfg'])),
                ('%s的电源功率怎么算？' % s['name'], '按电流密度或负载电流 × 电压 × 1.2 倍余量估算；容性负载还要按峰值校核。'),
                ('能先在现场试机吗？', '可以提供样机试用或来料打样，试验参数与波形记录一并交付。'),
                ('%s对电源的纹波要求高吗？' % s['name'], '外观与膜层致密度要求高的场合建议纹波 ≤0.3%，精密件取 ≤0.1%。' if s['name'] in ('电镀', '电解抛光', '硬质阳极氧化') else '一般场合 ≤0.3% 即可，科研与精密测量场合另议。'),
            ]
            self.render('doc.html', 'solutions/%s/index.html' % s['slug'],
                        h1=s['name'] + '脉冲电源方案', title='%s_%s_%s' % (s['kws'][0]['kw'], s['name'] + '脉冲电源选型', CO['name']),
                        desc='%s工艺的脉冲电源方案：输出电压 %s、频率 %s、占空比 %s，附现场痛点、配置建议与验收指标。' % (s['name'], prof['volt'], prof['freq'], prof['duty']),
                        canonical=DOMAIN + s['url'], crumb=[('首页', '/'), ('应用方案', '/solutions/'), (s['name'], s['url'])],
                        b_sub='%s：%s，%s' % (s['name'], prof['volt'], prof['freq']),
                        b_meta=['%d 条场景关键词' % len(s['kws']), '按工艺窗口定参数'], b_img=self.img_for(s['name'], True),
                        keybox=dict(text='%s脉冲电源：输出 %s，频率 %s，占空比 %s，%s。' % (s['name'], prof['volt'], prof['freq'], prof['duty'], prof['pol']),
                                    facts=['工艺参数：%s' % prof['cd'], '推荐配置：%s' % prof['cfg'], '验收：%s' % prof['kpi'][0]]),
                        sections=sections, kw_list=kws, kw_title='本场景覆盖的关键词',
                        related_cards=rel_cards, side_params=rows, nav_on='solutions',
                        side_list=dict(title='其他场景', items=[dict(name=x['name'], url=x['url'], count='') for x in self.scenes[:12]]),
                        jsonld=[self.ld_crumb([('首页', '/'), ('应用方案', '/solutions/'), (s['name'], s['url'])]), self.ld_faq(faqs)],
                        og_image='/assets/img/b/%s.webp' % self.img_for(s['name'], True), aside_tag=s['name'] + ' 方案')
            self.add(s['url'], 0.7)

    # ---------------------------------------------------------------- 地区
    def build_region_pages(self):
        regs = self.plan['regions']
        groups = {}
        for r in regs:
            groups.setdefault(r['city'][:2], []).append(r)
        self.render('region_index.html', 'region/index.html',
                    h1='地区服务：脉冲电源供货与现场调试',
                    title='脉冲电源地区服务_山东/江苏/浙江/广东等省市_%s' % CO['name'],
                    desc='脉冲电源地区服务页：山东、江苏、浙江、广东、上海、北京等地供货、调试与售后响应说明，附当地常见工艺与配置建议。',
                    canonical=DOMAIN + '/region/', crumb=[('首页', '/'), ('地区服务', '/region/')],
                    regions=regs, nav_on='', b_img=self.img_for('region', True),
                    b_sub='覆盖 %d 个省市：省内 24 h 到场，省外 48 h 到场，远程支持 2 h 响应。' % len(regs),
                    b_meta=['%d 个地区' % len(regs), '486 条地区关键词'],
                    jsonld=[self.ld_crumb([('首页', '/'), ('地区服务', '/region/')])],
                    og_image='/assets/img/b/%s.webp' % self.img_for('region', True))
        self.add('/region/', 0.6)
        regs2 = regs[:self.limit] if self.limit else regs
        for r in regs2:
            city = r['city']
            url = '/region/%s/' % r['slug']
            kws = [dict(kw=k['kw'], url=url) for k in r['kws']]
            near = [x for x in regs if x['city'] != city][:10]
            sections = [
                ('%s的脉冲电源供货与服务' % city, [
                    ('p', '%s及周边地区的电镀、铝氧化、五金表面处理与环保水处理企业，是脉冲电源的主要使用场景。'
                          '我们在%s方向常配的机型包括单/双脉冲电源、微弧氧化电源与电絮凝电源，功率 5–300 kW，'
                          '可按槽体容积与节拍给出配置建议。' % (city, city)),
                    ('p', '省内（山东）客户 24 h 到场，省外 48 h 到场；远程支持 2 h 内响应，常见故障可先通过故障记录与波形截图定位。'),
                ]),
                ('%s常见配置' % city, [('table2', [['工艺', '常用机型', '功率段'],
                    ['电镀（挂镀/滚镀）', '单脉冲 / 双脉冲', '10–200 kW'],
                    ['铝型材氧化', '双极性脉冲', '60–200 kW'],
                    ['微弧氧化', '微弧氧化专用', '100–300 kW'],
                    ['电絮凝/废水', '换向脉冲', '10–100 kW'],
                    ['科研/等离子', '高压纳秒', '1–50 kW']])]),
                ('交付与响应', [('ol', ['需求确认：提供槽体尺寸、工艺、电流密度与现场供电条件。',
                                      '方案与报价：24 h 内出配置建议与区间价。',
                                      '生产与老化：常规档 15–25 天，非标 25–45 天。',
                                      '到场调试：按合同约定，含工艺参数初调与验收。'])]),
            ]
            faqs = [('%s能上门调试吗？' % city, '可以，山东省内 24 h、省外 48 h 到场，调试含参数初调与操作培训。'),
                    ('%s有备件库吗？' % city, '济南总部常备风机、熔断器、控制板与水冷快插等易损件，可航空件次日达。')]
            self.render('doc.html', 'region/%s/index.html' % r['slug'],
                        h1='%s脉冲电源厂家与配置建议' % city,
                        title='%s_%s_%s' % (r['kws'][0]['kw'], city + '高压脉冲电源', CO['name']),
                        desc='%s脉冲电源供货与调试：%s。附当地常见工艺的机型与功率段建议。' % (city, '、'.join(k['kw'] for k in r['kws'][:3])),
                        canonical=DOMAIN + url, crumb=[('首页', '/'), ('地区服务', '/region/'), (city, url)],
                        b_sub='%s及周边：供货、调试与售后响应说明' % city, b_meta=['%d 条地区关键词' % len(r['kws'])],
                        b_img=self.img_for(city, True), sections=sections, kw_list=kws, kw_title='本地区相关关键词',
                        nav_on='', side_list=dict(title='附近地区', items=[dict(name=x['city'], url='/region/%s/' % x['slug'], count='') for x in near]),
                        jsonld=[self.ld_crumb([('首页', '/'), ('地区服务', '/region/'), (city, url)]), self.ld_faq(faqs)],
                        og_image='/assets/img/b/%s.webp' % self.img_for(city, True), aside_tag=city + ' 项目咨询')
            self.add(url, 0.5)

    # ---------------------------------------------------------------- 案例
    def build_cases(self):
        from pages import CASES
        cases = CASES
        self.render('cases.html', 'cases/index.html', h1='应用案例：按工艺看配置',
                    title='脉冲电源应用案例_电镀/氧化/等离子/环保配置案例_%s' % CO['name'],
                    desc='脉冲电源典型配置案例：电镀线整线改造、硬质氧化、微弧氧化、PCB 通孔电镀、电絮凝、电池化成等，'
                         '给出工艺条件、电源配置与效果指标。',
                    canonical=DOMAIN + '/cases/', crumb=[('首页', '/'), ('应用案例', '/cases/')],
                    cases=cases, nav_on='cases', b_img=self.img_for('cases', True),
                    b_sub='%d 个典型配置：工艺条件、电源选型与验收指标，可按同类工况直接对照。' % len(cases),
                    b_meta=['%d 个案例' % len(cases), '按工艺分类'],
                    jsonld=[self.ld_crumb([('首页', '/'), ('应用案例', '/cases/')])],
                    og_image='/assets/img/b/%s.webp' % self.img_for('cases', True))
        self.add('/cases/', 0.7)
        for i, c in enumerate(cases):
            url = '/cases/%s/' % c['slug']
            sections = [('项目背景', [('p', c['bg'])]),
                        ('配置方案', [('p', c['cfg']), ('table2', c['table'])]),
                        ('运行结果', [('ul', c['result'])]),
                        ('可复用的经验', [('ol', c['lessons'])])]
            faqs = [('%s这类工况要注意什么？' % c['ind'], c['faq'])]
            self.render('doc.html', url.lstrip('/').replace('cases/', 'cases/') + 'index.html',
                        h1=c['title'], title='%s_%s' % (c['title'], CO['name']),
                        desc=c['bg'][:150], canonical=DOMAIN + url,
                        crumb=[('首页', '/'), ('应用案例', '/cases/'), (c['ind'], url)],
                        b_sub='%s · %s' % (c['ind'], c['power']), b_meta=[c['ind'], c['power'], c['pol']],
                        b_img=self.img_for(c['slug'], True), sections=sections,
                        related_cards=self.rel_cards(),
                        nav_on='cases', jsonld=[self.ld_crumb([('首页', '/'), ('应用案例', '/cases/'), (c['ind'], url)]),
                                                self.ld_faq(faqs)],
                        og_image='/assets/img/b/%s.webp' % self.img_for(c['slug'], True), aside_tag=c['ind'] + ' 同类配置')
            self.add(url, 0.6)

    # ---------------------------------------------------------------- 资讯
    def build_news(self):
        qa = self.plan['qa']
        if self.limit:
            qa = qa[:self.limit * 4]
        else:
            # 按日分批：上线日 20 篇，其后每天 10 篇
            days = max(0, (TODAY - datetime.date(2026, 12, 26)).days)
            qa = qa[:min(len(qa), 20 + days * 10)]
        for i, item in enumerate(qa):
            q = item['kw']
            secs, faqs = kwqa.article(q)
            slug = 'qa-%04d' % (i + 1)
            url = '/news/qa/%s/' % slug
            self.articles.append(dict(title=q, url=url, cat='qa', date=TODAY - datetime.timedelta(days=(i // 10)),
                                      excerpt=secs[0][1][0][1][:90], q=q))
            self.render('doc.html', 'news/qa/%s/index.html' % slug,
                        h1=q, title='%s_%s' % (q, CO['name']), desc=secs[0][1][0][1][:150],
                        canonical=DOMAIN + url, crumb=[('首页', '/'), ('新闻中心', '/news/'), ('选型问答', '/news/qa/'), (q, url)],
                        b_sub='脉冲电源 · 选型问答', b_meta=[(TODAY - datetime.timedelta(days=(i // 10))).strftime('%Y-%m-%d'), '选型问答'],
                        b_img='', sections=secs, related_cards=self.rel_cards(),
                        nav_on='news', jsonld=[self.ld_crumb([('首页', '/'), ('新闻中心', '/news/'), ('选型问答', '/news/qa/'), (q, url)]),
                                                self.ld_faq(faqs)], aside_tag='技术咨询')
            self.add(url, 0.5)
        # 列表页
        self.render('news.html', 'news/index.html', h1='新闻中心：技术文章与选型问答',
                    title='脉冲电源技术文章与选型问答_%s' % CO['name'],
                    desc='脉冲电源技术文章与选型问答：价格、选型、原理、接线、故障与维护，共 %d 篇，按问题类型分类。' % len(self.articles),
                    canonical=DOMAIN + '/news/', crumb=[('首页', '/'), ('新闻中心', '/news/')],
                    items=self.articles[:60], nav_on='news', b_img=self.img_for('news', True),
                    b_sub='按真实问句组织的技术资料：价格、选型、原理、接线、故障维护与采购。',
                    b_meta=['%d 篇' % len(self.articles), '每日更新'], total=len(self.articles),
                    jsonld=[self.ld_crumb([('首页', '/'), ('新闻中心', '/news/')])],
                    og_image='/assets/img/b/%s.webp' % self.img_for('news', True))
        self.add('/news/', 0.7)
        for slug, name in NEWS_CATS:
            items = [a for a in self.articles if a['cat'] == slug]
            self.render('news.html', 'news/%s/index.html' % slug, h1=name,
                        title='%s_脉冲电源_%s' % (name, CO['name']),
                        desc='%s：脉冲电源相关%s共 %d 篇。' % (name, name, len(items)),
                        canonical=DOMAIN + '/news/%s/' % slug, crumb=[('首页', '/'), ('新闻中心', '/news/'), (name, '/news/%s/' % slug)],
                        items=items[:60], nav_on='news', b_img=self.img_for(slug, True), b_sub=name,
                        b_meta=['%d 篇' % len(items)], total=len(items),
                        jsonld=[self.ld_crumb([('首页', '/'), ('新闻中心', '/news/'), (name, '/news/%s/' % slug)])], og_image='')
            self.add('/news/%s/' % slug, 0.5)

    # ---------------------------------------------------------------- 静态
    def build_static(self):
        from pages import ABOUT, CONTACT, FAQS
        for path, data in (('about', ABOUT), ('contact', CONTACT)):
            self.render('doc.html', '%s/index.html' % path, h1=data['h1'], title=data['title'], desc=data['desc'],
                        canonical=DOMAIN + '/%s/' % path, crumb=[('首页', '/'), (data['h1'], '/%s/' % path)],
                        b_sub=data['sub'], b_img=data.get('img', ''), b_meta=data.get('meta', []),
                        sections=data['sections'], nav_on=path,
                        jsonld=[self.ld_org(), self.ld_crumb([('首页', '/'), (data['h1'], '/%s/' % path)])],
                        side_list=dict(title='快速入口', items=[dict(name='产品中心', url='/products/', count=''),
                                                          dict(name='应用方案', url='/solutions/', count=''),
                                                          dict(name='应用案例', url='/cases/', count=''),
                                                          dict(name='新闻中心', url='/news/', count=''),
                                                          dict(name='联系我们', url='/contact/', count='')]),
                        og_image='/assets/img/hero-hall.webp')
            self.add('/%s/' % path, 0.8)
        self.render('doc.html', 'faq/index.html', h1='脉冲电源技术问答', title='脉冲电源常见问题_选型/接线/故障/维护_%s' % CO['name'],
                    desc='脉冲电源常见问题汇总：选型计算、接线与安装、常见故障排查、维护保养与报价，按问题归类整理。',
                    canonical=DOMAIN + '/faq/', crumb=[('首页', '/'), ('技术问答', '/faq/')],
                    b_sub='按问题归类的技术问答，直接给出结论与依据', b_img=self.img_for('faq', True),
                    b_meta=['%d 组问答' % len(FAQS)], sections=[('常见问题', [('faq', FAQS)])], nav_on='',
                    jsonld=[self.ld_crumb([('首页', '/'), ('技术问答', '/faq/')]), self.ld_faq(FAQS)], aside_tag='技术咨询')
        self.add('/faq/', 0.6)

        # 首页
        hot = self.cats[:12]
        self.render('home2.html', 'index.html', h1='脉冲电源：按工况定参数',
                    title='脉冲电源_高压脉冲电源_大功率脉冲电源厂家_%s' % CO['name'],
                    desc='济南能华机电：脉冲电源研发制造，覆盖 1 kW–600 kW、6 V–100 kV，含高压、大功率、纳秒、双极性、微编程与防爆机型，'
                         '提供选型计算、图纸确认与出厂老化，%s。' % CO['tel'],
                    canonical=DOMAIN + '/', crumb=[], b_img='hero-hall',
                    cats=self.cats, groups=self.groups, scenes=self.scenes[:10], articles=self.articles[:6],
                    stat=dict(news=len(self.articles)),
                    nav_on='home', jsonld=[self.ld_org(), self.ld_web()], og_image='/assets/img/hero-hall.webp')
        self.add('/', 1.0)


    # ---------------------------------------------------------------- 英文站
    def _en_pages(self):
        import kwen
        pages = []

        def add(slug, h1, v, p, f, apps, group, note, duty='5%–100%', pol='unipolar'):
            pages.append(dict(slug=slug, h1=h1, v=v, p=p, f=f, apps=apps, group=group,
                              note=note, duty=duty, pol=pol))

        add('pulse-power-supply', 'Pulse Power Supply',
            '6 V–100 kV', '1–600 kW', '1 Hz–100 kHz',
            ['Industrial plating, anodizing and electrocleaning lines',
             'Plasma, coating and surface activation equipment',
             'Water treatment, precipitators and electrolysis plants'],
            'Core range', 'This is the umbrella range: the same control platform with different output stages, so a 5 kW laboratory unit and a 300 kW line supply share the same interface and documentation.',
            pol='unipolar or bipolar')
        for kv in kwen.KV:
            p = {1: '1–30 kW', 2: '1–30 kW', 5: '1–20 kW', 10: '5–50 kW',
                 20: '5–50 kW', 30: '5–100 kW', 50: '10–100 kW', 100: '20–200 kW'}[kv]
            f = '0.5–5 kHz' if kv >= 50 else ('1–10 kHz' if kv >= 10 else '1–20 kHz')
            add('%dkv-pulse-power-supply' % kv, '%d kV Pulse Power Supply' % kv,
                '0–%d kV' % kv, p, f,
                ['Electrostatic precipitators and flue gas treatment',
                 'Plasma reactors, DBD and corona discharge loads',
                 'Capacitor charging and pulsed power research'],
                'High voltage',
                'The high voltage section is oil-immersed or epoxy cast, and the discharge energy per pulse is limited in hardware, not only in software. '
                'Ask for the arc energy figure if your load flashes over.')
        for kw in kwen.PKW:
            v = {1: '6–300 V', 5: '6–300 V', 10: '6–400 V', 50: '6–600 V',
                 100: '12–800 V', 500: '24–800 V'}[kw]
            add('%dkw-pulse-power-supply' % kw, '%d kW Pulse Power Supply' % kw, v, '%d kW' % kw,
                '1–20 kHz' if kw <= 100 else '1–10 kHz',
                ['Plating and anodizing lines at production scale',
                 'Electrolysis and hydrogen generation',
                 'Battery formation and capacitor charging'],
                'Power class',
                'Cabinet size, busbar cross-section and cooling are decided by the current, not the kilowatt figure: the same %d kW appears as a compact air-cooled box or a water-cooled cabinet depending on the voltage class.' % kw)
        for kf in kwen.KFR:
            add('%dkhz-pulse-power-supply' % kf, '%d kHz Pulse Power Supply' % kf,
                '6–400 V', '1–100 kW', '%d kHz nominal (%s)' % (kf, {1: '20 Hz–2 kHz', 10: '1–20 kHz', 100: '20–100 kHz'}[kf]),
                ['Fine-grain plating where a short pulse period is required',
                 'Low-ripple processes such as gold and silver plating',
                 'Plasma and corona loads driven at high repetition rate'],
                'Frequency class',
                'At %d kHz the transformer and the output rectifier dominate the design; above roughly 50 kHz the cable between supply and load becomes part of the circuit.' % kf)
        for slug, name, v, duty, pol, apps in kwen.APPS:
            add(slug, name + ' Pulse Power Supply', v, '1–200 kW', '50 Hz–30 kHz', apps,
                'Application', 'Configurations for this process are quoted with the bath or chamber data: %s.' % duty,
                duty=duty, pol=pol)
        for slug, name, v, f, pol, apps in kwen.FEATURES:
            add(slug, name, v, '1–600 kW', f, apps, 'Technology',
                'Function built into the pulse stage rather than added on afterwards: %s.' % pol, pol=pol)
        return pages

    def build_en(self):
        import kwen
        eco = kwen.EN_CO
        pages = self._en_pages()
        for i, pg in enumerate(pages):
            pg['url'] = '/en/products/%s/' % pg['slug']
            pg['img'] = self.img_for(pg['slug'])
            pg['desc'] = '%s: %s, %s, %s.' % (pg['h1'], pg['v'], pg['p'], pg['f'])
            pg['meta'] = pg['group']
        navcats = pages[:12]
        apps = [p for p in pages if p['group'] == 'Application']
        guides = [dict(slug=s, name=n, intro=i, bullets=b, url='/en/guides/%s/' % s) for s, n, i, b in kwen.GUIDES]

        ctx_common = dict(eco=eco, nav_cats=navcats, nav_apps=apps[:8])

        # 首页
        self.render('en_home.html', 'en/index.html',
                    h1='Pulse Power Supply Manufacturer', title='Pulse Power Supply 1–600 kW, 6 V–100 kV | Nenghua China',
                    desc='Pulse power supplies from Jinan Nenghua: 1–600 kW, 6 V–100 kV, unipolar, bipolar, nanosecond and programmable. '
                         'Factory burn-in, measured waveform, export documentation.',
                    canonical=DOMAIN + '/en/', alt_zh=DOMAIN + '/',
                    items=pages[:9], apps=apps[:9], total=len(pages), crumb=[], stat=self.stat(),
                    jsonld=[self.ld_org(), self.ld_web_en()], og_image='/assets/img/hero-hall.webp', **ctx_common)
        self.add('/en/', 0.9)

        # 产品列表
        self.render('en_list.html', 'en/products/index.html',
                    h1='Pulse Power Supply Products', title='Pulse Power Supply Products | Voltage, Power & Application Lines | Nenghua',
                    desc='Product lines by voltage class, power rating, frequency, waveform, cooling and application. 1–600 kW, 6 V–100 kV.',
                    canonical=DOMAIN + '/en/products/', alt_zh=DOMAIN + '/products/',
                    b_sub='Every line below is a configuration family, not a single model: voltage, current, waveform and enclosure are set per project.',
                    b_meta=['%d product lines' % len(pages), '1–600 kW', '6 V–100 kV'],
                    b_img=self.img_for('en-products', True), items=pages, stat=self.stat(),
                    jsonld=[self.ld_crumb([('Home', '/en/'), ('Products', '/en/products/')])], **ctx_common)
        self.add('/en/products/', 0.8)

        # 产品页
        for pg in pages:
            secs, faqs = kwen.article(pg)
            self.render('en_doc.html', 'en/products/%s/index.html' % pg['slug'],
                        h1=pg['h1'], title='%s | %s | Nenghua' % (pg['h1'], pg['v']),
                        desc=pg['desc'], canonical=DOMAIN + pg['url'], alt_zh=DOMAIN + '/products/pulse/',
                        crumb=[('Home', '/en/'), ('Products', '/en/products/'), (pg['h1'], pg['url'])],
                        b_sub='%s · %s · %s' % (pg['v'], pg['p'], pg['f']),
                        b_meta=[pg['group'], pg['v'], pg['p']], b_img=self.img_for(pg['slug'], True),
                        keybox=dict(text='%s with %s output and %s pulse frequency, supplied with a measured waveform record.' % (pg['h1'], pg['v'], pg['f']),
                                    facts=['Output: %s / %s' % (pg['v'], pg['p']), 'Pulse: %s' % pg['f'], 'Cooling and interface configured per project']),
                        sections=secs, faqs=faqs, side_params=[('Voltage', pg['v']), ('Power', pg['p']), ('Frequency', pg['f']), ('Duty', pg['duty'])],
                        related=[p for p in pages if p['slug'] != pg['slug']][:3],
                        side_list=dict(title='Other product lines', items=[dict(name=x['h1'], url=x['url']) for x in pages[:12]]),
                        nav_on='products', stat=self.stat(),
                        jsonld=[self.ld_crumb([('Home', '/en/'), ('Products', '/en/products/'), (pg['h1'], pg['url'])]), self.ld_faq(faqs)],
                        og_image='/assets/img/b/%s.webp' % self.img_for(pg['slug'], True), **ctx_common)
            self.add(pg['url'], 0.7)

        # 应用列表
        self.render('en_list.html', 'en/applications/index.html',
                    h1='Applications', title='Pulse Power Supply Applications | Plating, Plasma, Coating, Water Treatment | Nenghua',
                    desc='Process-specific pulse power supply configurations for plating, anodizing, micro-arc oxidation, plasma, sputtering, coating, water treatment, precipitators, hydrogen and battery formation.',
                    canonical=DOMAIN + '/en/applications/', alt_zh=DOMAIN + '/solutions/',
                    b_sub='Each application page gives the typical voltage, current density, waveform and the selection notes for that process.',
                    b_meta=['%d applications' % len(apps)], b_img=self.img_for('en-apps', True),
                    items=apps, nav_on='apps', stat=self.stat(),
                    jsonld=[self.ld_crumb([('Home', '/en/'), ('Applications', '/en/applications/')])], **ctx_common)
        self.add('/en/applications/', 0.7)

        # 指南列表
        self.render('en_list.html', 'en/guides/index.html',
                    h1='Technical Guides', title='Pulse Power Supply Technical Guides | Sizing, Principle, Price | Nenghua',
                    desc='Practical guides: how to choose a pulse power supply, working principle, pulsed versus DC, price ranges, datasheet reading and OEM cooperation.',
                    canonical=DOMAIN + '/en/guides/', alt_zh=DOMAIN + '/faq/',
                    b_sub='Written for engineers who have to defend the specification in a meeting.',
                    b_meta=['%d guides' % len(guides)], b_img=self.img_for('en-guides', True),
                    items=[dict(name=g['name'], url=g['url'], desc=g['intro'][:110], meta='Guide', img=self.img_for(g['slug'])) for g in guides],
                    nav_on='guides', stat=self.stat(),
                    jsonld=[self.ld_crumb([('Home', '/en/'), ('Guides', '/en/guides/')])], **ctx_common)
        self.add('/en/guides/', 0.6)

        for g in guides:
            secs = [('Summary', [('p', g['intro'])]), ('Key points', [('ol', g['bullets'])])]
            faqs = [('Can you quote from these guidelines?', 'Yes. Send the load details and we confirm the rating, the waveform and the price range in writing.'),
                    ('Do you supply on OEM basis?', 'Yes, with private label and custom specifications; see the OEM page for details.')]
            self.render('en_doc.html', 'en/guides/%s/index.html' % g['slug'],
                        h1=g['name'], title='%s | Nenghua Pulse Power' % g['name'],
                        desc=g['intro'][:150], canonical=DOMAIN + g['url'], alt_zh=DOMAIN + '/faq/',
                        crumb=[('Home', '/en/'), ('Guides', '/en/guides/'), (g['name'], g['url'])],
                        b_sub=g['intro'][:110], b_meta=['Guide', 'Engineering'], b_img='',
                        sections=secs, faqs=faqs, nav_on='guides', stat=self.stat(),
                        related=pages[:3],
                        jsonld=[self.ld_crumb([('Home', '/en/'), ('Guides', '/en/guides/'), (g['name'], g['url'])]), self.ld_faq(faqs)],
                        og_image='/assets/img/hero-hall.webp', **ctx_common)
            self.add(g['url'], 0.6)

        # About / Contact
        about_secs = [
            ('Who we are', [('p', 'Jinan Nenghua Mechanical &amp; Electrical Equipment Co., Ltd. designs and builds pulse power supplies, '
                                  'high voltage generators and industrial rectifiers in Jinan, Shandong. Output ranges from 1 kW to 600 kW '
                                  'and from 6 V to 100 kV, with unipolar, bipolar, nanosecond, programmable, water-cooled and '
                                  'explosion-proof versions.'),
                            ('p', 'We work from the load backwards: current and voltage first, then waveform, then cooling and enclosure. '
                                  'The specification you sign is the specification we test.')]),
            ('What we build ourselves', [('ul', ['Inverter stacks and driver boards',
                                                 'Pulse transformers, wound and tested in-house',
                                                 'Control platform with recipes, waveform logging and fieldbus options',
                                                 'Sheet metal cabinets, busbars and water-cooling manifolds',
                                                 'Full-load burn-in bench with waveform capture'])]),
            ('Quality and documentation', [('p', 'Incoming components are batch-sampled; busbar joint resistance, insulation resistance and '
                                                 'dielectric strength are recorded per unit. Every supply runs four hours at rated load before shipment, '
                                                 'and the delivery file includes the wiring diagram, parameter table, maintenance manual, spare parts '
                                                 'list and the measured waveform.')]),
            ('Export and support', [('p', 'We ship worldwide with CE documentation prepared for the destination market where required. '
                                          'Support is by email and video first, with spare modules shipped by air; for larger lines we schedule '
                                          'on-site commissioning with the integrator.')]),
        ]
        self.render('en_doc.html', 'en/about/index.html',
                    h1='About Nenghua', title='About Jinan Nenghua | Pulse Power Supply Factory in China',
                    desc='Jinan Nenghua Mechanical & Electrical Equipment Co., Ltd. — pulse power supply factory in Jinan, China. 1–600 kW, 6 V–100 kV, in-house power stage, transformers and control.',
                    canonical=DOMAIN + '/en/about/', alt_zh=DOMAIN + '/about/',
                    crumb=[('Home', '/en/'), ('About', '/en/about/')],
                    b_sub='A factory that builds the power stage, the transformer and the control itself.', b_meta=['Jinan, Shandong, China', 'Since 2009'],
                    b_img=self.img_for('en-about', True), sections=about_secs, nav_on='about', stat=self.stat(),
                    side_list=dict(title='Quick links', items=[dict(name='Products', url='/en/products/'), dict(name='Applications', url='/en/applications/'),
                                                              dict(name='Guides', url='/en/guides/'), dict(name='Contact', url='/en/contact/')]),
                    jsonld=[self.ld_org(), self.ld_crumb([('Home', '/en/'), ('About', '/en/about/')])], **ctx_common)
        self.add('/en/about/', 0.7)

        contact_secs = [
            ('Contact', [('table', [('Company', eco['name']), ('Address', eco['addr']), ('Tel', eco['tel']),
                                    ('Mobile / WhatsApp', eco['mobile']), ('Email', eco['email']), ('Hours', eco['hours'])])]),
            ('What to send for a quotation', [('ol', ['Load type and process: plating, anodizing, plasma, precipitator, electrolysis, battery test.',
                                                     'Rated and peak voltage and current, bath size or load capacitance/inductance.',
                                                     'Waveform: frequency, duty cycle, pulse width, rise time, polarity.',
                                                     'Duty regime: continuous or intermittent, hours per day, shared tanks.',
                                                     'Site conditions: supply voltage and capacity, cooling water, ambient temperature, hazardous area.',
                                                     'Commercial: destination port, required documents, target delivery date.'])]),
            ('Response time', [('p', 'Engineering replies within one working day. For standard ratings we send a datasheet and a price '
                                     'range immediately; for non-standard voltage or edge requirements we confirm feasibility before quoting.')]),
        ]
        self.render('en_doc.html', 'en/contact/index.html',
                    h1='Contact', title='Contact Nenghua | Pulse Power Supply Quotation',
                    desc='Contact Jinan Nenghua for pulse power supply quotations: %s, %s, %s.' % (eco['tel'], eco['mobile'], eco['email']),
                    canonical=DOMAIN + '/en/contact/', alt_zh=DOMAIN + '/contact/',
                    crumb=[('Home', '/en/'), ('Contact', '/en/contact/')],
                    b_sub='Send the load details and we answer with a configuration, a datasheet and a price range.',
                    b_meta=[eco['tel'], eco['mobile'], eco['hours']], b_img=self.img_for('en-contact', True),
                    sections=contact_secs, nav_on='contact', stat=self.stat(),
                    jsonld=[self.ld_org(), self.ld_crumb([('Home', '/en/'), ('Contact', '/en/contact/')])], **ctx_common)
        self.add('/en/contact/', 0.8)

    def ld_web_en(self):
        return json.dumps({'@context': 'https://schema.org', '@type': 'WebSite', '@id': DOMAIN + '/en/#site',
                           'url': DOMAIN + '/en/', 'name': 'Nenghua Pulse Power',
                           'inLanguage': 'en', 'publisher': {'@id': DOMAIN + '/#org'}})

    # ---------------------------------------------------------------- SEO 文件
    def build_seo(self):
        import glob as _g
        base = DOMAIN
        def rows(lst):
            return ''.join('<url><loc>%s%s</loc><lastmod>%s</lastmod><changefreq>%s</changefreq><priority>%.1f</priority></url>'
                           % (base, u, d, f, p) for u, d, p, f in lst)
        head = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        groups = {'sitemap-pages.xml': [x for x in self.urls if not x[0].startswith(('/products/', '/news/', '/en/'))],
                  'sitemap-en.xml': [x for x in self.urls if x[0].startswith('/en/')],
                  'sitemap-products.xml': [x for x in self.urls if x[0].startswith('/products/')],
                  'sitemap-news.xml': [x for x in self.urls if x[0].startswith('/news/')]}
        for fn, lst in groups.items():
            open(os.path.join(self.out, fn), 'w', encoding='utf-8').write(head + rows(lst) + '</urlset>')
        idx = ('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + ''.join('<sitemap><loc>%s/%s</loc><lastmod>%s</lastmod></sitemap>' % (base, fn, TODAY.strftime('%Y-%m-%d')) for fn in groups)
               + '</sitemapindex>')
        open(os.path.join(self.out, 'sitemap.xml'), 'w', encoding='utf-8').write(idx)

        kf = os.path.join(self.out, 'indexnow-key.txt')
        if os.path.exists(kf):
            k = open(kf).read().strip()
            open(os.path.join(self.out, '%s.txt' % k), 'w', encoding='utf-8').write(k)

        # Bing 站长平台站点验证文件（勿删）
        open(os.path.join(self.out, 'BingSiteAuth.xml'), 'w', encoding='utf-8').write(
            '<?xml version="1.0"?>\n<users>\n\t<user>5DA1AF5C8B8A709EBDC27DA0A48F680B</user>\n</users>\n')

        open(os.path.join(self.out, 'robots.txt'), 'w', encoding='utf-8').write(
            'User-agent: *\nAllow: /\n\n'
            'User-agent: GPTBot\nAllow: /\n\nUser-agent: ClaudeBot\nAllow: /\n\n'
            'User-agent: PerplexityBot\nAllow: /\n\nUser-agent: Bingbot\nAllow: /\n\n'
            'Sitemap: %s/sitemap.xml\nSitemap: %s/sitemap-en.xml\n' % (base, base))

        # llms.txt：给 AI 抓取的站点摘要
        lines = ['# %s · 脉冲电源' % CO['name'], '',
                 '> 脉冲电源研发制造企业站。覆盖高压、大功率、纳秒、双极性、可编程、防爆等 %d 个产品栏目，%d 个工艺应用方案，%d 篇技术问答。'
                 % (len(self.cats), len(self.scenes), len(self.articles)), '',
                 '联系方式：%s / %s / %s' % (CO['tel'], CO['mobile'], CO['email']), '',
                 '## 产品栏目']
        for c in self.cats[:50]:
            lines.append('- [%s](%s%s)：%s' % (c['name'], base, c['url'], c['group']))
        lines += ['', '## 应用方案']
        for s in self.scenes:
            lines.append('- [%s脉冲电源](%s%s)：%s' % (s['name'], base, s['url'], s['prof']['volt']))
        lines += ['', '## 技术问答（节选）']
        for a in self.articles[:30]:
            lines.append('- [%s](%s%s)' % (a['title'], base, a['url']))
        lines += ['', '## 站点结构', '- 产品中心 %s/products/' % base, '- 应用方案 %s/solutions/' % base,
                  '- 应用案例 %s/cases/' % base, '- 新闻中心 %s/news/' % base,
                  '- 公司介绍 %s/about/' % base, '- 联系我们 %s/contact/' % base,
                  '- 地区服务 %s/region/' % base, '- Sitemap %s/sitemap.xml' % base]
        open(os.path.join(self.out, 'llms.txt'), 'w', encoding='utf-8').write('\n'.join(lines))

        # RSS
        items = ''.join('<item><title>%s</title><link>%s%s</link><guid>%s%s</guid><pubDate>%s</pubDate>'
                        '<description>%s</description></item>'
                        % (esc(a['title']), base, a['url'], base, a['url'],
                           (a['date'].strftime('%a, %d %b %Y 00:00:00 +0800')), esc(a['excerpt']))
                        for a in self.articles[:50])
        open(os.path.join(self.out, 'rss.xml'), 'w', encoding='utf-8').write(
            '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>%s 技术资讯</title>'
            '<link>%s/</link><description>脉冲电源技术文章与选型问答</description><language>zh-CN</language>%s</channel></rss>'
            % (esc(CO['name']), base, items))

        # 404
        self.render('404.html', '404.html', h1='页面未找到', title='404_%s' % CO['name'], desc='页面不存在',
                    canonical=DOMAIN + '/404.html', crumb=[], nav_on='', jsonld=[])

    # ---------------------------------------------------------------- 主流程
    def build(self):
        if not os.environ.get('NH_KEEP'):
            for name in os.listdir(self.out):
                if name in ('.git', '.gitignore', '_build', '.github', 'CNAME', '.nojekyll', 'README.md', 'indexnow-key.txt'):
                    continue
                p = os.path.join(self.out, name)
                if os.path.isdir(p):
                    shutil.rmtree(p)
                else:
                    os.remove(p)
        if os.path.isdir(os.path.join(ASSETS, 'img')):
            shutil.copytree(ASSETS, os.path.join(self.out, 'assets'), dirs_exist_ok=True)
        self.build_product_pages()
        self.build_scene_pages()
        self.build_region_pages()
        self.build_cases()
        self.build_news()
        self.build_en()
        self.build_static()
        self.build_seo()
        # 回填页数
        val = ('{:,}'.format(self.pages)).encode()
        for root, _, files in os.walk(self.out):
            if '_build' in root:
                continue
            for fn in files:
                if fn.endswith('.html'):
                    fp = os.path.join(root, fn)
                    data = open(fp, 'rb').read()
                    if b'@@PAGES@@' in data:
                        open(fp, 'wb').write(data.replace(b'@@PAGES@@', val))
        return dict(pages=self.pages, urls=len(self.urls), articles=len(self.articles))




def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--out', default='')
    a = ap.parse_args()
    global ROOT
    if a.out:
        ROOT = os.path.abspath(a.out)
    b = Builder(limit=a.limit)
    r = b.build()
    print(json.dumps(r, ensure_ascii=False))


if __name__ == '__main__':
    main()
