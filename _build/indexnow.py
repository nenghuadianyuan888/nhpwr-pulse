# -*- coding: utf-8 -*-
"""把 sitemap 中今日更新的 URL 推送到 IndexNow（Bing / Yandex 等）。"""
import os, re, json, glob, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HOST = 'pulse.nhpwr.com'
KEY = open(os.path.join(ROOT, 'indexnow-key.txt')).read().strip()


def today_urls():
    urls = []
    for f in glob.glob(os.path.join(ROOT, 'sitemap-*.xml')):
        s = open(f, encoding='utf-8').read()
        for m in re.finditer(r'<url><loc>([^<]+)</loc><lastmod>(\d{4}-\d{2}-\d{2})</lastmod>', s):
            urls.append(m.group(1))
    return sorted(set(urls))


def main():
    urls = today_urls()
    if not urls:
        print('no urls')
        return
    payload = {'host': HOST, 'key': KEY, 'keyLocation': 'https://%s/%s.txt' % (HOST, KEY), 'urlList': urls[:10000]}
    req = urllib.request.Request('https://api.indexnow.org/indexnow',
                                 data=json.dumps(payload).encode(),
                                 headers={'Content-Type': 'application/json; charset=utf-8'})
    try:
        r = urllib.request.urlopen(req, timeout=30)
        print('indexnow', r.status, len(urls))
    except Exception as e:
        print('indexnow failed', e, len(urls))


if __name__ == '__main__':
    main()
