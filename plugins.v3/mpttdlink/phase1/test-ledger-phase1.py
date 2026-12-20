#!/usr/bin/env python3
"""Phase 1 regression tests (standalone; module has guarded imports).
Covers the v1.3.1 fixes: target-scoped in_emby counting in _ledger_build_show
(vs _ledger_apply_emby counting all rows of the show)."""
import sys, threading
sys.path.insert(0, "/home/hatch/workspace/ttd-phase1")
import importlib.util

spec = importlib.util.spec_from_file_location("mpttdlink", "/home/hatch/workspace/ttd-phase1/__init__.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
P = mod.MpTtdLink
ok = 0
fail = 0

def check(name, cond):
    global ok, fail
    if cond:
        ok += 1
        print("PASS", name)
    else:
        fail += 1
        print("FAIL", name)

check("version 1.3.1", P.plugin_version == "1.3.1")
check("parse 1/7", P._ledger_parse_full_days("1/7") == 7)
check("parse 1/3", P._ledger_parse_full_days("1/3") == 3)
check("parse invalid->7", P._ledger_parse_full_days("bogus") == 7)
check("key", P._ledger_key(223911, 1, 152) == "223911:1:152")
row = P._ledger_row(223911, 1, 152)
check("row defaults", row["source"] == "unknown" and row["transferred"] is False
      and row["dolby_atmos"] is None and row["size"] is None and row["in_emby"] is False)
check("classify hdhive", P._ledger_classify_transferred({"cand_source": "hdhive"}) == "ttd_re0")
check("classify re0 url", P._ledger_classify_transferred(
    {"cand_source": "x", "resource_url": "https://re0.me/abc"}) == "ttd_re0")
check("classify 115", P._ledger_classify_transferred({"cand_source": "115"}) == "ttd_115")
check("classify other -> ttd_115 (default)", P._ledger_classify_transferred({"cand_source": "other"}) == "ttd_115")

# Fix 1 premise: _ledger_apply_emby counts ALL rows of the show (incl. out-of-range),
# while the build summary must count only target-range rows.
inst = P()
inst._ledger_lock = threading.Lock()
inst._ledger_enabled = True
inst._dedup_enabled = True
led = P._ledger_new()
led["rows"] = {}
# in-range rows 152-155, out-of-range rows 1-2 (transferred packs)
for ep in (1, 2, 152, 153, 154, 155):
    r = P._ledger_row(223911, 1, ep)
    led["rows"][P._ledger_key(223911, 1, ep)] = r
query = {"status": "ok", "episodes": [1, 2, 152, 153], "series_id": "72109", "server_id": "sid-x"}
applied = P._ledger_apply_emby(led, 223911, 1, query, "2026-12-06T10:00:00")
check("apply counts all rows (4)", applied.get("in_emby") == 4)
target = list(range(152, 156))
scoped = sum(1 for ep in target
             if (led["rows"].get(P._ledger_key(223911, 1, ep)) or {}).get("in_emby"))
check("target-scoped count is 2 (not 4)", scoped == 2)
check("out-of-range row flagged in_emby", led["rows"]["223911:1:1"]["in_emby"] is True)
check("missing in-range row not in_emby", led["rows"]["223911:1:154"]["in_emby"] is False)

# Fast channel on the seeded ledger (via instance _data store)
inst._data = {}
inst.save_data(mod.LEDGER_KEY, led)
res = inst._ledger_check_episode(223911, 1, 152)
check("check in_emby -> has True", res.get("has") is True and res.get("reason") in ("emby", "emby_stale"))
res = inst._ledger_check_episode(223911, 1, 154)
check("check no evidence -> has None", res.get("has") is None and res.get("need_live_check") is True)
led["rows"]["223911:1:154"]["transferred"] = True
inst.save_data(mod.LEDGER_KEY, led)
res = inst._ledger_check_episode(223911, 1, 154)
check("check transferred+!in_emby -> has True", res.get("has") is True and res.get("reason") == "transferred")
inst._dedup_enabled = False
res = inst._ledger_check_episode(223911, 1, 152)
check("check dedup off -> has None", res.get("has") is None and res.get("reason") == "dedup_disabled")

print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
