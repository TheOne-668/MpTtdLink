#!/bin/bash
# 调用 MpTtdLink 插件 API（刷新快照 + 状态），token 只读入变量、不打印。
set -u
TOKEN=$(docker exec TgtoDrive python3 -c 'import json;print(json.load(open("/app/db/toolbox/plugins/mp-ttd-link-toolbox/data/credentials.json"))["mp_token"])')
[ -n "$TOKEN" ] || { echo "NO MP TOKEN"; exit 1; }
BASE=http://127.0.0.1:3001
echo "== refresh_snapshot =="
curl -s -m 30 -X POST "$BASE/api/v1/plugin/MpTtdLink/refresh_snapshot?token=$TOKEN" \
  -H 'Content-Type: application/json' -d '{}' -w "\nHTTP %{http_code}\n"
echo "== status =="
curl -s -m 30 "$BASE/api/v1/plugin/MpTtdLink/status?token=$TOKEN" -w "\nHTTP %{http_code}\n" \
  | head -c 1500; echo
