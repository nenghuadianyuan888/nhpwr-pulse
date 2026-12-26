#!/bin/bash
# 脉冲电源站 pulse.nhpwr.com 每日增量发布（服务器端自动运行）
# - 重建站点（按日期自动追加问答/新闻，每天 +10）
# - 同步到 GitHub 仓库（源码与产物备份）
# - 部署到 Cloudflare Pages（生产托管）
# - IndexNow 推送 URL
# 由 _build/daily_loop.sh 每天 05:10 调用；带互斥锁，重复触发会直接退出。
set -u
export PATH=/opt/nodejs/22/bin:/home/user/.npm-global/bin:/usr/local/bin:/usr/bin:/bin
export GIT_SSH_COMMAND="ssh -i /home/user/.ssh/id_ed25519_nhpwr -o IdentitiesOnly=yes -o StrictHostKeyChecking=no"

SITE=/home/user/Doubao/chats/38462064262722306/pulse-site
CF_STATE=/home/user/Doubao/chats/38460144742976002/sitefarm/state/d1.json
LOG="$SITE/_build/publish.log"
STATUS="$SITE/_build/publish_status.txt"
LOCK=/tmp/pulse-publish.lock
STAGE=/tmp/pulse-deploy

cd "$SITE" || exit 1

# 互斥：已有发布在跑就不再重复
exec 9>"$LOCK"
if ! flock -n 9; then
  echo "=== $(date '+%F %T') skip: another publish is running ===" >> "$LOG"
  exit 0
fi

# 日志滚动：超过 5MB 归零
if [ -f "$LOG" ] && [ "$(stat -c %s "$LOG")" -gt 5242880 ]; then
  tail -n 500 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
fi

echo "=== $(date '+%F %T') start ===" >> "$LOG"

RC=0
python3 _build/build.py >> "$LOG" 2>&1 || { echo "build failed" >> "$LOG"; RC=1; }

if [ "$RC" = "0" ]; then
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
  # 优先用全局已安装的 wrangler（避免每次联网拉包失败）；没有才退回 npx
  WRANGLER=$(command -v wrangler || true)
  if [ -n "$WRANGLER" ]; then
    "$WRANGLER" pages deploy "$STAGE" --project-name=nhpwr-pulse --branch=main --commit-dirty=true >> "$LOG" 2>&1 || RC=2
  else
    npx --yes wrangler@3 pages deploy "$STAGE" --project-name=nhpwr-pulse --branch=main --commit-dirty=true >> "$LOG" 2>&1 || RC=2
  fi

  OK=0
  for i in 1 2 3 4 5 6; do
    if [ "$(curl -s -o /dev/null -m 20 -w '%{http_code}' https://pulse.nhpwr.com/)" = "200" ]; then OK=1; break; fi
    sleep 20
  done
  if [ "$OK" = "1" ]; then
    python3 _build/indexnow.py >> "$LOG" 2>&1 || RC=3
  else
    echo "skip indexnow: pulse.nhpwr.com not reachable (6 tries)" >> "$LOG"
    RC=4
  fi
fi

echo "=== $(date '+%F %T') done (rc=$RC) ===" >> "$LOG"
PREV_OK=$(grep '^last_ok=' "$STATUS" 2>/dev/null | cut -d= -f2)
[ "$RC" = "0" ] && PREV_OK=$(date +%F)
printf 'last_run=%s\nrc=%s\nlast_ok=%s\n' "$(date '+%F %T')" "$RC" "$PREV_OK" > "$STATUS"
exit $RC
