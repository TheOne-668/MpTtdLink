# MP-TTD 联动工具箱（TTD 侧）

与仓库根目录的 MoviePilot 插件 **MpTtdLink** 配对的 TgtoDrive（TTD）工具箱插件。只装 MP 侧会缺一半：TTD 媒体订阅的定时到期检查、缺集对账、Re0 按缺集解锁都在这一侧。

当前版本 **2.3.7**，纯 Python 标准库，无第三方依赖。许可证 GPL-3.0（见仓库根目录 `LICENSE`）。

## 功能（7 个动作）

| 动作 | 说明 | 建议定时（cron，需自己建） |
|---|---|---|
| `reconcile` 对账 | MP 订阅缺集与 TTD 媒体订阅比对，只汇报不改数据；结果页含今日积分、洗版统计、最近转存、定时计划 | `15,45 * * * *` |
| `run_due` 到期检查 | 调 TTD `POST /api/media/subscriptions/run-due`，补 TTD 本身没有的媒体订阅定时调度 | `*/30 * * * *` |
| `re0_gate` Re0 解锁 | 拉 Re0 频道公开页，按缺集判断链（MP 账本 + note + 自记已转存）决定是否解锁；**会真实解锁并转存**，单条积分上限跟随 TTD 阈值、每日总上限 100 分 | `2-59/5 * * * *` |
| `backfill` 补搜 | 给缺失的剧在 TTD 建订阅并逐集搜候选，不自动扣分转存 | 手动 |
| `deeplink_guard` 深链自检 | 检查并重新应用对 TTD 前端 `media_discovery.js` 的深链注入（让 MP 侧能用 URL 直达 TTD 作品详情）；锚点不唯一时不改 | 可选，`13 * * * *` |
| `sync_guard` 副本自检 | 检查插件顶层 / metadata / 执行快照副本是否一致，只报不改 | 手动 |
| `sync_config` 同步配置 | 从 MP 的 MpTtdLink 只读拉取地址、资源类型与令牌到私有凭据，显示同步时间与连通状态 | 每次动作前自动 |

## 安装

1. 在 TgtoDrive 工具箱中导入本目录的 `plugin.py` + `plugin.json`（插件 id `mp-ttd-link-toolbox`），启用插件。
2. 配置只在 MP 的 MpTtdLink 插件页填写，TTD 工具箱只读同步：
   - 首次引导需把 MoviePilot API Token 放入插件 `data_dir/credentials.json` 私有文件（或环境变量 `MP_API_TOKEN`），工具箱据此拉取 MP 配置；TTD 地址/令牌、资源类型由 MP 同步，表单与定时计划里的地址/令牌参数会被忽略。
   - 未同步时工具箱会提示去 MP 配置页填写；已同步可运行 `sync_config` 查看同步时间与连通状态。
   - **令牌不要写进定时计划参数，也不要提交到任何仓库。**
3. 按上表在 TTD 工具箱「定时执行」里逐条建计划，每条计划用独立参数（`action=...`）；修改表单不影响已建的定时任务。不需要的动作（如 `deeplink_guard`、`re0_gate`）不建计划即可，`re0_gate` 还可在表单里关掉 `re0_gate_enabled`。
4. 与 MP 侧 MpTtdLink 配对使用：Re0 判断链会调 MpTtdLink 的 `/ledger_check`，请保持两侧都为较新版本。

## 默认值说明

- 新订阅目标网盘默认 `115`（`target_provider` 可改）；Re0 转存目标同为 115。
- 单条最高积分默认 10 分（`max_points`，0–10），每日总上限 100 分；Re0 解锁阈值实际跟随 TTD 侧「REO 频道积分阈值」实时读取。
- Re0 频道默认公开频道 `oneonefivewpfx`，可用环境变量 `RE0_CHANNEL` 改成自己的频道名。

## 侵入性与边界（安装前请知悉）

- `deeplink_guard` 会修改 TTD 前端文件 `/app/static/media_discovery.js`（注入深链补丁）。不想要就不要给它建定时计划；TTD 升级覆盖前端后补丁会失效，需重新运行自检。
- Re0 汇总通知复用 TTD `user.env` 里的 Telegram Bot 配置（`ENV_TG_BOT_TOKEN` / `ENV_TG_ADMIN_USER_ID`）与网页代理 `ENV_WEB_PROXY` 发送；插件只读不写，令牌不输出到日志或结果。
- 本插件依赖 TTD 非公开接口（订阅创建、`run-due` 等），TTD 大版本升级后可能失效，届时需跟进适配。
- 对账、补搜不自动转存、不自动扣分；只有 `re0_gate` 会在确实缺集时真实解锁转存（免费或阈值内），积分未知时跳过不解锁。

## 开发

冒烟测试在 `tests/`，标准库 unittest 直接跑：

```bash
python3 -m unittest discover -s ttd-toolbox/tests -v
```

`plugin.json` 由 `plugin.py` 内的 `PLUGIN_MANIFEST` 生成，两者必须一致（测试会校验）；改 manifest 后请同步重新生成 `plugin.json` 并升版本号。
