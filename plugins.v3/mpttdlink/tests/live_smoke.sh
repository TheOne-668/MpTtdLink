#!/bin/sh
# MpTtdLink 线上只读冒烟回归（不写任何数据、不触发下载/转存）。
#
# 用法：
#   1) 在 NAS 上（推荐）：sh live_smoke.sh
#      自动从容器内取 MP API_TOKEN，走 X-API-KEY 鉴权。
#   2) 在本机：MP_TOKEN=<登录 Bearer token> MP_BASE=http://<NAS-IP>:3000 sh live_smoke.sh
#      用于无 docker 的环境；token 可用以下方式获取（不要写入文件）：
#        curl -s -X POST "$MP_BASE/api/v1/login/access-token" \
#          -H 'Content-Type: application/x-www-form-urlencoded' \
#          --data-urlencode 'username=admin' --data-urlencode 'password=...'
#
# 令牌只在本脚本内部取用，不打印、不落盘。
set -e

MP_BASE="${MP_BASE:-http://127.0.0.1:3000}"
BASE="$MP_BASE/api/v1/plugin/MpTtdLink"

if [ -n "$MP_TOKEN" ]; then
  # 本机模式：使用登录 Bearer token
  AUTH_HDR="Authorization: Bearer $MP_TOKEN"
  MODE="local-bearer"
else
  # NAS 模式：从容器内取 API_TOKEN
  TOKEN=$(docker exec moviepilot-v3 python -c \
    'from app.runtime.settings import get_runtime_setting; print(get_runtime_setting("API_TOKEN"))' \
    2>/dev/null | tr -d '\r\n')
  if [ -z "$TOKEN" ]; then
    echo "FAIL: 取不到 API_TOKEN（若在本机运行，请改用 MP_TOKEN 模式，见脚本头部说明）"
    exit 1
  fi
  AUTH_HDR="X-API-KEY: $TOKEN"
  MODE="nas-apikey"
fi

echo "== 只读接口冒烟（$MODE）=="

pass=0; fail=0
check() {
  name="$1"; method="$2"; path="$3"; body="$4"; expect="$5"
  if [ "$method" = "GET" ]; then
    resp=$(curl -sS --max-time 60 -H "$AUTH_HDR" "$BASE$path" || echo "__CURL_FAIL__")
  else
    resp=$(curl -sS --max-time 60 -X POST -H "$AUTH_HDR" \
      -H "Content-Type: application/json" -d "$body" "$BASE$path" || echo "__CURL_FAIL__")
  fi
  if echo "$resp" | grep -q "$expect"; then
    echo "PASS  $name"
    pass=$((pass+1))
  else
    echo "FAIL  $name"
    echo "      响应前 200 字符: $(echo "$resp" | head -c 200)"
    fail=$((fail+1))
  fi
}

check "GET /status"            GET  "/status"        ""  '"success":true'
check "GET /progress"          GET  "/progress"      ""  '"success":true'
check "GET /gapfill"           GET  "/gapfill"       ""  '"success":true'
check "GET /ledger_status"     GET  "/ledger_status" ""  '"enabled"'
check "GET /snapshot"          GET  "/snapshot"      ""  '"success":true'
check "POST /logs"             POST "/logs"          '{"limit":5}' '"success":true'
check "POST /site_order"       POST "/site_order"    '{}'  '"success":true'
check "POST /ledger_check"     POST "/ledger_check"  '{"checks":[{"tmdb_id":750,"season":1,"episode":533}]}' '"success":true'
check "POST /show_seasons"     POST "/show_seasons"  '{"tmdb_id":750,"season":1}' '"success"'

echo ""
echo "== 关键字段抽查 =="
status=$(curl -sS --max-time 60 -H "$AUTH_HDR" "$BASE/status")
echo "$status" | python3 -c 'import json,sys; d=json.load(sys.stdin); print("enabled:",d.get("enabled"),"| token_configured:",d.get("token_configured"),"| linked:",d.get("linked_count"),"| ledger:",bool(d.get("ledger")))'
snap=$(curl -sS --max-time 90 -H "$AUTH_HDR" "$BASE/snapshot")
echo "$snap" | python3 -c 'import json,sys; d=json.load(sys.stdin); s=d.get("data") or {}; print("snapshot ok:",bool(s),"| generated_at:",(s or {}).get("generated_at"))'

echo ""
echo "== 结果 =="
echo "通过 $pass 项，失败 $fail 项"
[ "$fail" -eq 0 ] || exit 1
