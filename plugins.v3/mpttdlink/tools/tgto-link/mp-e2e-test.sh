#!/bin/bash
# MpTtdLink v1.2.2 端到端测试：新建测试订阅《切尔诺贝利》(TMDB 87108) ->
# 验证插件事件自动联动 -> 删除测试订阅并验证清理干净。
# mp_token 只从 TTD 容器内 credentials.json 读入 shell 变量，脚本全程不打印 token。
set -u
MP=http://127.0.0.1:3001
TOKEN=$(docker exec TgtoDrive python3 -c 'import json;print(json.load(open("/app/db/toolbox/plugins/mp-ttd-link-toolbox/data/credentials.json"))["mp_token"])')
[ -n "$TOKEN" ] || { echo "NO MP TOKEN"; exit 1; }

echo "== 1. API 连通性 =="
curl -s -m 20 "$MP/api/v1/subscribe/list?token=$TOKEN" -o /tmp/e2e-list.json -w "list HTTP %{http_code}, bytes %{size_download}\n"
python3 -c "import json; d=json.load(open('/tmp/e2e-list.json')); print('MP subs before:', len(d) if isinstance(d,list) else d)"

echo "== 2. 新建测试订阅 =="
curl -s -m 60 -X POST "$MP/api/v1/subscribe/?token=$TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"name":"切尔诺贝利","type":"电视剧","media_source":"themoviedb","media_id":"87108","season":1}' \
  -o /tmp/e2e-create.json -w "create HTTP %{http_code}\n"
cat /tmp/e2e-create.json; echo
SID=$(python3 -c "import json; d=json.load(open('/tmp/e2e-create.json')); print((d.get('data') or {}).get('id') or '')")
echo "SID=$SID"
[ -n "$SID" ] || { echo "CREATE FAILED, stop"; exit 1; }

echo "== 3. 等 30 秒，等插件事件联动 =="
sleep 30
docker logs moviepilot-v3 --since 2026-12-05T18:35:00Z 2>&1 | grep -i "mpttdlink" | grep -i "87108\|切尔诺贝利\|订阅 $SID" | head -10
docker exec moviepilot-postgresql-1 psql -U moviepilot -d moviepilot -t -A \
  -c "SELECT value FROM plugindata WHERE plugin_id='MpTtdLink' AND key='links';" \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print('links:', len(d), 'test:', d.get('$SID'))"
docker exec TgtoDrive python3 -c "import sqlite3; c=sqlite3.connect('/app/db/media_discovery.db'); print('ttd87108:', c.execute('select id,title,media_type,enabled,last_checked_at from media_subscriptions where tmdb_id=87108').fetchall()); print('total:', c.execute('select count(*) from media_subscriptions').fetchone())"

echo "== 4. 删除测试订阅 =="
curl -s -m 60 -X DELETE "$MP/api/v1/subscribe/$SID?token=$TOKEN" \
  -o /tmp/e2e-delete.json -w "delete HTTP %{http_code}\n"
cat /tmp/e2e-delete.json; echo
sleep 15
docker exec moviepilot-postgresql-1 psql -U moviepilot -d moviepilot -t -A \
  -c "SELECT count(*) FROM subscribe; SELECT value FROM plugindata WHERE plugin_id='MpTtdLink' AND key='links';" \
  | python3 -c "import sys,json; lines=sys.stdin.read().strip().splitlines(); print('MP subs after:', lines[0]); d=json.loads(lines[1]); print('links:', len(d), 'test still there:', '$SID' in d)"
docker exec TgtoDrive python3 -c "import sqlite3; c=sqlite3.connect('/app/db/media_discovery.db'); print('ttd87108 after:', c.execute('select id from media_subscriptions where tmdb_id=87108').fetchall()); print('total:', c.execute('select count(*) from media_subscriptions').fetchone())"
echo "== DONE =="
