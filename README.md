# pulse.nhpwr.com

济南能华机电设备有限公司 · 脉冲电源企业站（中文根目录 + 英文 /en）。

- 静态站，构建产物在仓库根目录，由 `_build/build.py` 生成（Jinja2）。
- 每日 05:10（北京时间）由 `.github/workflows/daily-publish.yml` 自动新增 10 篇技术问答并推送 IndexNow。
- 关键词库：飞书表「脉冲电源关键词库5000」快照 `_build/data/kw.json`。
- 站点文件：sitemap 三分片 + `sitemap-en.xml`、`llms.txt`、`rss.xml`、`robots.txt`、`404.html`。

本地构建：

```bash
pip install jinja2
python3 _build/build.py            # 全量
python3 _build/build.py --limit 3  # 小样
```

部署：GitHub Pages（main 分支 / 根目录），CNAME 指向 `pulse.nhpwr.com`。
