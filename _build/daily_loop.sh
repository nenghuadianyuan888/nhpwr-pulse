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
  OKDAY=$(grep '^last_ok=' "$STATUS" 2>/dev/null | cut -d= -f2)
  if [ "$NOW" -ge 0510 ] && [ "$OKDAY" != "$TODAY" ]; then
    bash "$SITE/_build/publish_cf.sh" >> "$LOG" 2>&1
    RC=$?
    if [ "$RC" != "0" ]; then
      echo "=== $(date '+%F %T') publish failed rc=$RC, retry in 30min ===" >> "$LOG"
      sleep 1800
    fi
  fi
  sleep 300
done
