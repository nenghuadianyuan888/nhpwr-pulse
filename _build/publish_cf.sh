#!/bin/bash
# 脉冲电源站 pulse.nhpwr.com 每日增量发布
# - 重建站点（build_news 按日期自动 +10 篇问答/新闻）
# - 同步到 GitHub 仓库（源码与产物备份）
# - 部署到 Cloudflare Pages（当前生产托管）
# - IndexNow 推送新增 URL
set -u
export PATH=/opt/nodejs/22/bin:/home/user/.npm-global/bin:/usr/local/bin:/usr/bin:/bin
export GIT_SSH_COMMAND="ssh -i /home/user/.ssh/id_ed25519_nhpwr -o IdentitiesOnly=yes -o StrictHostKeyChecking=no"

SITE=/home/user/Doubao/chats/38462064262722306/pulse-site
CF_STATE=/home/user/Doubao/chats/38460144742976002/sitefarm/state/d1.json
LOG=/home/user/Doubao/chats/38462064262722306/pulse-site/_build/publish.log
STAGE=/tmp/pulse-deploy

cd "$SITE" || exit 1
echo "=== $(date '+%F %T') start ===" >> "$LOG"

python3 _build/build.py >> "$LOG" 2>&1 || { echo "build failed" >> "$LOG"; exit 1; }

if ! git diff --quiet || [ -n "$(git status --porcelain)" ]; then
  git add -A >> "$LOG" 2>&1
  git commit -qm "daily publish $(date +%F)" >> "$LOG" 2>&1
  git push origin master:main >> "$LOG" 2>&1 || echo "git push failed" >> "$LOG"
fi

rm -rf "$STAGE"
mkdir -p "$STAGE"
rsync -a --exclude '.git' --exclude '_build' "$SITE"/ "$STAGE"/ >> "$LOG" 2>&1

export CLOUDFLARE_API_TOKEN=$(python3 -c "import json;print(json.load(open('$CF_STATE'))['api_token'])")
export CLOUDFLARE_ACCOUNT_ID=d0284d94dab8bb25b26cfccd47a91c6f
npx --yes wrangler@3 pages deploy "$STAGE" --project-name=nhpwr-pulse --branch=main --commit-dirty=true >> "$LOG" 2>&1

if [ "$(curl -s -o /dev/null -m 15 -w '%{http_code}' https://pulse.nhpwr.com/)" = "200" ]; then
  python3 _build/indexnow.py >> "$LOG" 2>&1
else
  echo "skip indexnow: pulse.nhpwr.com not reachable" >> "$LOG"
fi

echo "=== $(date '+%F %T') done ===" >> "$LOG"
