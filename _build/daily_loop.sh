#!/bin/bash
# 每日自动发布守护进程（服务器端常驻）
# 逻辑：每 5 分钟检查一次；当天 05:10 之后若还没成功发布过，就执行一次发布。
# 好处：即使机器在 05:10 时关机/重启，开机后当天仍会补跑一次。
SITE=/home/user/Doubao/chats/38462064262722306/pulse-site
STATUS="$SITE/_build/publish_status.txt"
HEART="$SITE/_build/publish_heartbeat.txt"
LOG="$SITE/_build/publish.log"

echo "=== loop started $(date '+%F %T') ===" >> "$LOG"

while true; do
  date '+%F %T' > "$HEART"
  TODAY=$(date +%F)
  NOW=$(date +%H%M)
  DONE=$(grep -c "^last_run=$TODAY" "$STATUS" 2>/dev/null || echo 0)
  if [ "$NOW" -ge 0510 ] && [ "$DONE" = "0" ]; then
    bash "$SITE/_build/publish_cf.sh" >> "$LOG" 2>&1
  fi
  sleep 300
done
