# -*- coding: utf-8 -*-
"""测试脚手架：在没有 MoviePilot 运行时的环境里加载插件模块。

插件对 app.* 的导入全部做了 try/except 降级，所以可以独立导入；
唯一硬依赖是 requests（仅用于 TTD/Emby 网络调用），测试里用桩替换，
保证单测不触网。
"""
import importlib.util
import json
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN_PATH = os.path.join(ROOT, "__init__.py")


def package_path():
    """package.v3.json 位置：源码库在插件根，GitHub 仓库在仓库根
    （plugins.v3/mpttdlink 的上两级），两种布局都认。"""
    for cand in (os.path.join(ROOT, "package.v3.json"),
                 os.path.join(ROOT, "..", "..", "package.v3.json")):
        if os.path.exists(cand):
            return cand
    return os.path.join(ROOT, "package.v3.json")


def package_version():
    """package.v3.json 声明版本：版本断言一律与它对碰，不再硬编码，
    升版时只改 __init__.py + package.v3.json 两处。"""
    with open(package_path(), encoding="utf-8") as fh:
        return json.load(fh)["MpTtdLink"]["version"]


def _install_requests_stub():
    if "requests" in sys.modules:
        return
    stub = types.ModuleType("requests")

    def _blocked(*args, **kwargs):
        raise RuntimeError("测试环境禁止真实网络调用")

    stub.request = _blocked
    stub.get = _blocked
    stub.post = _blocked
    stub.put = _blocked
    stub.delete = _blocked
    stub.Session = object
    stub.exceptions = types.SimpleNamespace(
        Timeout=TimeoutError,
        ConnectionError=ConnectionError,
        RequestException=Exception,
        HTTPError=Exception,
    )
    sys.modules["requests"] = stub


def load_plugin(path=None):
    """加载插件模块（默认工作区副本）。"""
    _install_requests_stub()
    path = path or PLUGIN_PATH
    name = "mpttdlink_under_test"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def new_plugin(module=None):
    """新建一个带内存 plugindata 的插件实例。"""
    module = module or load_plugin()
    plugin = module.MpTtdLink()
    # 镜像 init_plugin 的缓存重置做测试隔离：增量快照/分类缓存原为类级
    # 共享，跨测试复用会让后续快照走增量复用、绕过被测路径。
    plugin._snap_incr_cache = {}
    plugin._snap_cache_stats = {}
    with module.MpTtdLink._category_lock:
        module.MpTtdLink._category_cache.clear()
        module.MpTtdLink._category_warned.clear()
    plugin._data = {}
    plugin._enabled = True
    plugin._ttd_token = "test-token"
    plugin._ledger_enabled = True
    plugin._dedup_enabled = True
    return plugin
