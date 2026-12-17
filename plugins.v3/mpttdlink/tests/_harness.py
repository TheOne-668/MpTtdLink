# -*- coding: utf-8 -*-
"""测试脚手架：在没有 MoviePilot 运行时的环境里加载插件模块。

插件对 app.* 的导入全部做了 try/except 降级，所以可以独立导入；
唯一硬依赖是 requests（仅用于 TTD/Emby 网络调用），测试里用桩替换，
保证单测不触网。
"""
import importlib.util
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN_PATH = os.path.join(ROOT, "__init__.py")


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
    plugin._data = {}
    plugin._enabled = True
    plugin._ttd_token = "test-token"
    plugin._ledger_enabled = True
    plugin._dedup_enabled = True
    return plugin
