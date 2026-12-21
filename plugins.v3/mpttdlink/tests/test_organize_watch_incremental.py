# -*- coding: utf-8 -*-
"""整理监视增量拉取单测（v2.3.14）：假 transport，不触网、不碰真实 TTD。

覆盖：
- 首轮全量兜底 + 水位线持久化（plugindata organize_wm）
- 增量：只有新记录触发回写；无新记录不触发、不重复回写
- 同秒多记录 id 集去重（只认新增 id，不重复触发）
- 重启后水位线不断线（新实例共享 plugindata，不再误触发全量回写）
- 水位线缺失/损坏时全量兜底
- 页内乱序、混合时间格式（event_time 本地串 / created_at ISO）、无时间记录、记录删除
- 拉取失败不推进水位线（下轮重拉）
- 翻页触顶按页底推进（边界：顶之外的记录本轮看不到，由 1 小时轮询兜底）
- 间隔常量与循环引用
"""
import unittest
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

from _harness import load_plugin, new_plugin

mod = load_plugin()


def rec(rid, tmdb, season, ep, ts, source="115网盘", status="success",
        fname=None, created_at=None):
    return {
        "id": rid,
        "tmdb_id": tmdb,
        "season_num": season,
        "episode_num": ep,
        "status": status,
        "source": source,
        "file_name": fname or ("S%02dE%02d.mkv" % (season, ep)),
        "event_time": ts,
        "created_at": created_at if created_at is not None else ts,
    }


class FakeTTD:
    """假 TTD transport：按源/页返回整理记录；记下每次调用。"""

    def __init__(self, pages, seed_records=None, fail_sources=None):
        # pages: {source: {page_no: [rec, ...]}}
        self.pages = pages
        self.seed_records = seed_records or []
        self.fail_sources = set(fail_sources or [])
        self.calls = []  # (method, path)

    def request(self, method, path, *args, **kwargs):
        self.calls.append((method, path))
        if "candidates" in path:
            return True, 200, []
        if "organize-history" not in path:
            return False, 404, {}
        qs = parse_qs(urlparse(path).query)
        source = (qs.get("source") or [""])[0]
        if "keyword=" in path:
            return True, 200, {"source_data": {"records": list(self.seed_records)},
                               "total_pages": 1}
        if qs.get("status") == ["failed"]:
            return True, 200, {"source_data": {"records": []}, "total_pages": 1}
        if source in self.fail_sources:
            return False, 502, {}
        page = int((qs.get("page") or ["1"])[0])
        recs = (self.pages.get(source) or {}).get(page, [])
        total = max((self.pages.get(source) or {}).keys() or [1])
        return True, 200, {"source_data": {"records": list(recs)},
                           "total_pages": total}

    def organize_calls(self):
        return [p for (_m, p) in self.calls if "organize-history" in p and "keyword=" not in p
                and "status=failed" not in p]

    def keyword_calls(self):
        return [p for (_m, p) in self.calls if "organize-history" in p and "keyword=" in p]


def make_plugin(fake, links):
    plugin = new_plugin(mod)
    plugin._data["links"] = links
    plugin._ttd_request = fake.request
    subs = {}
    for sid, link in links.items():
        subs[int(sid)] = SimpleNamespace(
            type="电视剧", season=1, name=link["title"],
            media_source="themoviedb", media_id=link["tmdb_id"])
    plugin._get_subscribe = lambda sid, _s=subs: _s.get(sid)
    plugin.confirm_calls = []
    plugin._confirm_transferred = lambda *a, **k: plugin.confirm_calls.append(1) or {
        "written": 0, "skipped": 0}
    return plugin


LINKS = {
    "101": {"ttd_id": 9001, "tmdb_id": 1001, "title": "测试剧A"},
    "102": {"ttd_id": 9002, "tmdb_id": 1002, "title": "测试剧B"},
}


class OrganizeWatchIncrementalTest(unittest.TestCase):
    def test_first_round_full_and_persists_watermark(self):
        r1 = rec(1, 1001, 1, 1, "2026-12-09 10:00:00")
        r2 = rec(2, 1001, 1, 2, "2026-12-09 10:05:00")
        r3 = rec(3, 1002, 1, 1, "2026-12-09 09:00:00")
        r4 = rec(4, 9999, 1, 1, "2026-12-09 10:06:00")  # 未联动剧：只推进全局水位线
        pages = {"115网盘": {1: [r4, r2, r1, r3]}, "115网盘分享": {1: []}}
        fake = FakeTTD(pages, seed_records=[r1, r2, r3, r4])
        plugin = make_plugin(fake, LINKS)
        res = plugin._organize_watch_once()
        self.assertTrue(res["changed"])
        self.assertEqual(1, len(plugin.confirm_calls))
        wm = plugin._data.get("organize_wm")
        self.assertIsNotNone(wm)
        # 全局水位线取全部扫到记录的最大时间（含未联动剧）；本地串按 CST 转 UTC
        self.assertEqual("2026-12-09T02:06:00+00:00", wm["global"]["ts"])
        self.assertEqual(["4"], wm["global"]["ids"])
        self.assertEqual("2026-12-09T02:05:00+00:00", wm["subs"]["101"]["ts"])
        self.assertEqual("2026-12-09T01:00:00+00:00", wm["subs"]["102"]["ts"])
        # 首轮新订阅要补基线，允许 keyword 调用；稳态第二轮必须为 0
        fake.calls.clear()
        plugin.confirm_calls.clear()
        res2 = plugin._organize_watch_once()
        self.assertFalse(res2["changed"])
        self.assertEqual(0, len(plugin.confirm_calls))
        self.assertEqual(0, len(fake.keyword_calls()))
        # 稳态每轮 B 侧只有 2 次全局 GET（每源 1 页），旧版是订阅数×2 源 = 4 次
        self.assertEqual(2, len(fake.organize_calls()))

    def test_incremental_new_record_only(self):
        base = [rec(1, 1001, 1, 1, "2026-12-09 10:00:00"),
                rec(2, 1001, 1, 2, "2026-12-09 10:05:00")]
        fake = FakeTTD({"115网盘": {1: list(base)}, "115网盘分享": {1: []}},
                       seed_records=list(base))
        plugin = make_plugin(fake, LINKS)
        self.assertTrue(plugin._organize_watch_once()["changed"])
        plugin.confirm_calls.clear()
        # 新增一集（倒序排最前）
        new = rec(5, 1001, 1, 3, "2026-12-09 10:10:00")
        fake.pages["115网盘"][1] = [new] + list(base)
        fake.seed_records = [new] + list(base)
        res = plugin._organize_watch_once()
        self.assertTrue(res["changed"])
        self.assertEqual(1, len(plugin.confirm_calls))
        wm = plugin._data["organize_wm"]
        self.assertEqual("2026-12-09T02:10:00+00:00", wm["global"]["ts"])
        self.assertEqual("2026-12-09T02:10:00+00:00", wm["subs"]["101"]["ts"])
        # 102 尚无整理记录：第二轮补拉不到记录时以全局水位线为基线
        self.assertEqual("2026-12-09T02:05:00+00:00", wm["subs"]["102"]["ts"])
        # 再跑一轮无变化：不触发
        plugin.confirm_calls.clear()
        self.assertFalse(plugin._organize_watch_once()["changed"])
        self.assertEqual(0, len(plugin.confirm_calls))

    def test_same_second_ids_no_double_trigger(self):
        a = rec(41, 1001, 1, 4, "2026-12-09 10:20:00")
        b = rec(42, 1001, 1, 5, "2026-12-09 10:20:00")
        c = rec(51, 1002, 1, 1, "2026-12-09 10:20:00")
        fake = FakeTTD({"115网盘": {1: [a, b, c]}, "115网盘分享": {1: []}},
                       seed_records=[a, b, c])
        plugin = make_plugin(fake, LINKS)
        self.assertTrue(plugin._organize_watch_once()["changed"])
        wm = plugin._data["organize_wm"]
        self.assertEqual("2026-12-09T02:20:00+00:00", wm["global"]["ts"])
        self.assertEqual(["41", "42", "51"], wm["global"]["ids"])
        # 同一秒新增一条：只认新增 id，不重复触发旧记录
        d = rec(43, 1001, 1, 6, "2026-12-09 10:20:00")
        fake.pages["115网盘"][1] = [a, b, c, d]
        fake.seed_records = [a, b, c, d]
        plugin.confirm_calls.clear()
        self.assertTrue(plugin._organize_watch_once()["changed"])
        self.assertEqual(1, len(plugin.confirm_calls))
        self.assertEqual(["41", "42", "43", "51"], plugin._data["organize_wm"]["global"]["ids"])
        # 再跑一轮：全是已知 id，不触发
        plugin.confirm_calls.clear()
        self.assertFalse(plugin._organize_watch_once()["changed"])
        self.assertEqual(0, len(plugin.confirm_calls))

    def test_restart_watermark_survives(self):
        base = [rec(1, 1001, 1, 1, "2026-12-09 10:00:00")]
        fake = FakeTTD({"115网盘": {1: list(base)}, "115网盘分享": {1: []}},
                       seed_records=list(base))
        p1 = make_plugin(fake, LINKS)
        self.assertTrue(p1._organize_watch_once()["changed"])
        # 模拟重启：新实例、内存水位线清空，plugindata（_data）共享
        p2 = make_plugin(fake, LINKS)
        p2._data = p1._data
        p2._ttd_request = fake.request
        p2.confirm_calls = []
        p2._confirm_transferred = lambda *a, **k: p2.confirm_calls.append(1) or {
            "written": 0, "skipped": 0}
        res = p2._organize_watch_once()
        self.assertFalse(res["changed"])  # 旧版重启后会误触发一轮全量回写
        self.assertEqual(0, len(p2.confirm_calls))
        # 重启后新记录仍能触发
        new = rec(2, 1001, 1, 2, "2026-12-09 10:30:00")
        fake.pages["115网盘"][1] = [new] + list(base)
        self.assertTrue(p2._organize_watch_once()["changed"])
        self.assertEqual(1, len(p2.confirm_calls))

    def test_missing_or_corrupt_watermark_falls_back_to_full(self):
        base = [rec(1, 1001, 1, 1, "2026-12-09 10:00:00")]
        fake = FakeTTD({"115网盘": {1: list(base)}, "115网盘分享": {1: []}},
                       seed_records=list(base))
        plugin = make_plugin(fake, LINKS)
        # 损坏的水位线：按无水位线处理，首轮全量兜底
        plugin._data["organize_wm"] = {"global": {"ts": "不是时间", "ids": []},
                                        "subs": {"101": {"ts": "xxx", "ids": []}}}
        res = plugin._organize_watch_once()
        self.assertTrue(res["changed"])
        self.assertEqual(1, len(plugin.confirm_calls))
        wm = plugin._data["organize_wm"]
        self.assertEqual("2026-12-09T02:00:00+00:00", wm["global"]["ts"])

    def test_out_of_order_and_old_record_no_trigger(self):
        # 页内乱序：新记录排在旧记录之后，仍要被发现
        old = rec(1, 1001, 1, 1, "2026-12-09 10:00:00")
        new = rec(2, 1001, 1, 2, "2026-12-09 10:05:00")
        fake = FakeTTD({"115网盘": {1: [old, new]}, "115网盘分享": {1: []}},
                       seed_records=[old, new])
        plugin = make_plugin(fake, LINKS)
        self.assertTrue(plugin._organize_watch_once()["changed"])
        plugin.confirm_calls.clear()
        # 晚到的旧记录（时间 <= 水位线）：不触发（与旧版 newest 语义一致，靠 1 小时轮询兜底）
        late_old = rec(9, 1001, 1, 3, "2026-12-09 10:02:00")
        fake.pages["115网盘"][1] = [new, late_old, old]
        self.assertFalse(plugin._organize_watch_once()["changed"])
        self.assertEqual(0, len(plugin.confirm_calls))

    def test_mixed_timestamp_formats(self):
        # created_at ISO（UTC）与 event_time 本地串混用：10:00+00:00 = 18:00 CST，比 10:05 更晚
        a = rec(1, 1001, 1, 1, "2026-12-09 10:05:00")
        b = rec(2, 1001, 1, 2, "", created_at="2026-12-09T10:00:00+00:00")
        fake = FakeTTD({"115网盘": {1: [b, a]}, "115网盘分享": {1: []}},
                       seed_records=[a, b])
        plugin = make_plugin(fake, LINKS)
        self.assertTrue(plugin._organize_watch_once()["changed"])
        wm = plugin._data["organize_wm"]
        self.assertEqual("2026-12-09T10:00:00+00:00", wm["global"]["ts"])
        self.assertEqual("2026-12-09T10:00:00+00:00", wm["subs"]["101"]["ts"])

    def test_dateless_record_and_deleted_record(self):
        a = rec(1, 1001, 1, 1, "2026-12-09 10:00:00")
        no_ts = rec(2, 1001, 1, 2, "", created_at="")
        fake = FakeTTD({"115网盘": {1: [a, no_ts]}, "115网盘分享": {1: []}},
                       seed_records=[a, no_ts])
        plugin = make_plugin(fake, LINKS)
        self.assertTrue(plugin._organize_watch_once()["changed"])
        # 无时间记录不推进水位线
        self.assertEqual("2026-12-09T02:00:00+00:00", plugin._data["organize_wm"]["subs"]["101"]["ts"])
        plugin.confirm_calls.clear()
        # 记录被删（从历史里消失）：不触发、不回退水位线
        fake.pages["115网盘"][1] = [no_ts]
        fake.seed_records = [no_ts]
        self.assertFalse(plugin._organize_watch_once()["changed"])
        self.assertEqual(0, len(plugin.confirm_calls))
        self.assertEqual("2026-12-09T02:00:00+00:00", plugin._data["organize_wm"]["subs"]["101"]["ts"])

    def test_request_failure_does_not_advance_watermark(self):
        a = rec(1, 1001, 1, 1, "2026-12-09 10:00:00")
        fake = FakeTTD({"115网盘": {1: [a]}, "115网盘分享": {1: []}}, seed_records=[a])
        plugin = make_plugin(fake, LINKS)
        self.assertTrue(plugin._organize_watch_once()["changed"])
        wm_before = dict(plugin._data["organize_wm"]["global"])
        # 分享源 502：新记录仍触发本轮回写（幂等），但水位线不推进
        new = rec(2, 1001, 1, 2, "2026-12-09 10:30:00")
        fake.pages["115网盘"][1] = [new, a]
        fake.fail_sources = {"115网盘分享"}
        plugin.confirm_calls.clear()
        self.assertTrue(plugin._organize_watch_once()["changed"])
        self.assertEqual(1, len(plugin.confirm_calls))
        self.assertEqual(wm_before, plugin._data["organize_wm"]["global"])
        # 恢复后：该记录第 2 轮已触发过回写、按订阅水位线也已从实见记录推进，
        # 故不再重复触发；但全局水位线现在扫完，应推进到 10:30（失败只多一次重扫，
        # 不多一次回写——回写幂等，且按订阅水位线是触发的门）
        fake.fail_sources = set()
        plugin.confirm_calls.clear()
        self.assertFalse(plugin._organize_watch_once()["changed"])
        self.assertEqual(0, len(plugin.confirm_calls))
        self.assertEqual("2026-12-09T02:30:00+00:00", plugin._data["organize_wm"]["global"]["ts"])

    def test_cap_advances_to_floor(self):
        # 每页 100 条、触顶 2 页：直接测 _ttd_organize_recent
        def mkpage(start_hour, start_min, base_ep):
            out = []
            mins = start_hour * 60 + start_min
            for i in range(100):
                t = mins - i
                out.append(rec(1000 + base_ep + i, 1001, 1, base_ep + i,
                               "2026-12-09 %02d:%02d:00" % (t // 60, t % 60)))
            return out

        p1 = mkpage(12, 0, 1)    # 12:00..10:21
        p2 = mkpage(10, 20, 101)  # 10:20..08:41
        p3 = mkpage(8, 40, 201)   # 08:40..07:01（顶之外，旧水位线 09:00 之前的是 07:01..08:40…本例取 09:00 为旧线）
        # 旧水位线 2026-12-09 07:00，p3 的 07:01..08:40 全部新于旧线但顶之外
        fake = FakeTTD({"115网盘": {1: p1, 2: p2, 3: p3}, "115网盘分享": {1: []}},
                       seed_records=[])
        plugin = make_plugin(fake, LINKS)
        old_max = mod.ORGANIZE_WATCH_MAX_PAGES
        mod.ORGANIZE_WATCH_MAX_PAGES = 2
        try:
            since = mod.MpTtdLink._parse_time("2026-12-09 07:00:00")
            out = plugin._ttd_organize_recent(since, set())
        finally:
            mod.ORGANIZE_WATCH_MAX_PAGES = old_max
        self.assertFalse(out["complete"])
        self.assertTrue(out["capped"])
        self.assertEqual(200, len(out["records"]))  # 只扫到前两页
        self.assertEqual(3, out["pages"])  # 网盘 2 页 + 分享 1 空页
        # 页底推进：取最后扫到页（p2）的最旧时间 08:41 CST = 00:41 UTC
        self.assertEqual("2026-12-09T00:41:00+00:00", out["global_dt"].isoformat())
        # p3 的记录（07:01..08:40）本轮看不到：其最大时间 08:40 < 页底水位线 08:41，
        # 下轮不再触发——边界行为，靠 1 小时轮询（按订阅全量拉）兜底
        self.assertTrue(all(mod.MpTtdLink._parse_time(r["event_time"]) < out["global_dt"]
                            for r in p3))

    def test_interval_constant_and_loop_use(self):
        from _harness import PLUGIN_PATH
        self.assertEqual(30, mod.ORGANIZE_WATCH_INTERVAL)
        with open(PLUGIN_PATH, encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("stop.wait(ORGANIZE_WATCH_INTERVAL)", src)
        self.assertNotIn("stop.wait(300)", src)
        # 2.6.36 阶段3：后台任务 cycle 表随旧 JSON get_page 删除，
        # 周期口径以 ORGANIZE_WATCH_INTERVAL 常量与循环使用为准。
        self.assertIn("ORGANIZE_WATCH_INTERVAL = 30", src)


if __name__ == "__main__":
    unittest.main()
