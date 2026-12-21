# -*- coding: utf-8 -*-
"""MpTtdLink v2.6.36 治本重构阶段3（减负瘦身）回归。

- get_page 精简为占位卡片（Vue 为正式界面，MP 端点仍调用故保留）；
- get_form 字段表生成：44 字段 model/label/type/items 与精简前一致，
  默认模型 63 键不变；
- 死代码 _v2_verifier/_v2_notify_renderer/_v2_quiet_queue/
  _integrated_flush_all 已删；scoring/ 仍被 funnel/gateway/verifier/
  notify 引用，保留；
- _fix_record_labels/_annotate_share_origin 是无 claim 只读分支，
  保留（有 claim 记录由 _apply_claim_source_lock 末端还原）；
- 转存监视持锁收窄：单飞标记+落盘合并短锁，网络/发送锁外，
  并发第二轮跳过不排队、seen 去重不重复发送。
"""
import os
import threading
import unittest

from _harness import ROOT, load_plugin, new_plugin, package_version

MOD = load_plugin()
P = MOD.MpTtdLink


def _fields(form):
    out = []

    def walk(x):
        if isinstance(x, dict):
            props = x.get("props") or {}
            if "model" in props:
                out.append((x.get("component"), props.get("model"),
                            props.get("label"), props.get("type")))
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(form)
    return out


class Stage3SlimTest(unittest.TestCase):
    def test_version(self):
        # 版本断言与 package.v3.json 对碰，不硬编码（升版只改源头）。
        self.assertEqual(P.plugin_version, package_version())

    def test_get_page_minimal_placeholder(self):
        p = new_plugin(MOD)
        page = p.get_page()
        self.assertIsInstance(page, list)
        self.assertEqual(len(page), 1)
        self.assertIn("Vue", repr(page))
        self.assertEqual(p.get_render_mode(), ("vue", "dist/assets"))

    def test_get_form_fields_and_model_preserved(self):
        p = new_plugin(MOD)
        form, model = p.get_form()
        fields = _fields(form)
        self.assertEqual(len(fields), 44)
        models = [f[1] for f in fields]
        for key in ("enabled", "notify", "integrated_notify", "ttd_base",
                    "ttd_token", "emby_server", "allowed_providers",
                    "notify_ingest", "wash_exclude_iso"):
            self.assertIn(key, models)
        self.assertEqual(len(model), 63)
        self.assertIs(model["notify"], True)
        self.assertIs(model["integrated_notify"], True)
        self.assertEqual(model["allowed_providers"], "115,offline")

    def test_dead_code_removed_no_claim_branch_kept(self):
        for name in ("_v2_verifier", "_v2_notify_renderer",
                     "_v2_quiet_queue", "_integrated_flush_all"):
            self.assertFalse(hasattr(P, name), name)
        # 无 claim 只读分支与 claim 锁定层都保留
        self.assertTrue(hasattr(P, "_fix_record_labels"))
        self.assertTrue(hasattr(P, "_annotate_share_origin"))
        self.assertTrue(hasattr(P, "_apply_claim_source_lock"))
        # scoring/ 仍被引用，保留
        for rel in ("scoring/quality.py", "scoring/evaluator.py"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, rel)), rel)

    def test_transfer_watch_single_flight_skip(self):
        p = new_plugin(MOD)
        p._integrated_notify = True
        p._integrated_transfer_running = True
        res = p._integrated_transfer_watch_once(force=True)
        self.assertEqual(res.get("skipped"), "running")

    def test_transfer_watch_network_outside_lock(self):
        p = new_plugin(MOD)
        p._integrated_notify = True
        p._load_links = lambda: {}
        lock_states = []

        def fake_request(method, path, **kw):
            lock_states.append(p._integrated_transfer_lock.locked())
            return True, 200, []

        p._ttd_request = fake_request
        # 首次初始化水位线
        res = p._integrated_transfer_watch_once(force=True)
        self.assertTrue(res.get("initialized"))
        # 第二轮：网络请求时锁未被持有
        res = p._integrated_transfer_watch_once(force=True)
        self.assertEqual(res.get("sent"), 0)
        self.assertTrue(lock_states)
        self.assertNotIn(True, lock_states)
        self.assertFalse(p._integrated_transfer_running)


if __name__ == "__main__":
    unittest.main()
