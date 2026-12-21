# MP ↔ TgtoDrive 联动工具箱插件

单文件插件 `mp-ttd-toolbox.py`（id：`mp-ttd-link-toolbox`，版本 1.0.0）。
用途：MP 订阅缺集对账 → 在 TgtoDrive 补建缺失的媒体订阅 → 对缺集批量补搜候选资源。
**不自动转存**：候选资源请在 TTD 网页的订阅候选里人工确认后转存，或等 TTD 订阅按 interval 自动检查处理。

## 已核实的配置（2026-12-04，绿联 NAS 实查）

### 影视发现资源源（以 user.env 盘搜 PANSOU 配置为准）

| 来源 | 是否启用 |
| --- | --- |
| 115 网盘 | 启用（`ENV_PANSOU_ENABLE_115=1`） |
| 123 云盘 | 启用（`ENV_PANSOU_ENABLE_123=1`） |
| 光鸭 | 启用（`ENV_PANSOU_ENABLE_GUANGYA=1`） |
| 天翼云盘 | 未启用（`ENV_PANSOU_ENABLE_TIANYI=0`） |
| 夸克 | 未启用（`ENV_PANSOU_ENABLE_QUARK=0`） |
| 磁力 | 未启用（`ENV_PANSOU_ENABLE_MAGNET=0`） |

- 自定义频道插件开启（`ENV_PANSOU_ENABLE_CUSTOM_CHANNEL_PLUGIN=1`），
  频道列表（`ENV_PANSOU_CHANNELS`）：QukanMovie、gimy115、Lsp115、tuoxiede123、
  regeng123、tyysypzypd、tianyirigeng、Quark_Movies；插件源：lou1、wanou、erxiao。
- 插件搜索时**默认不传 `sources`**，让服务端按上面这套影视发现配置检索；
  如需限定来源，在插件 `sources_override` 里填逗号分隔的来源名。
- 转存目标：115 已配置（`media_transfer_targets`），123、光鸭未配置。
- 当前 TTD 媒体订阅 0 条、订阅规则 0 条、订阅条目 0 条（`media_discovery.db` 实查）。

### HDHive 积分阈值（已核实）

- `ENV_123_HDHIVE_MAX_POINTS=4`
- `HDHIVE_MAX_Points=4`
- `HDHIVE_MANUAL_MAX_Points=4`
- `ENV_GUANGYA_HDHIVE_MAX_POINTS=0`（光鸭侧为 0）
- 插件默认 `max_points=4`，新建订阅的 rules 里写 `max_points: 4`，
  搜索 preferences 里也带 `max_points: 4` 作提示；最终以 TTD 服务端规则为准，超阈值跳过。

### 搜索默认源行为：未确认

`POST /api/media/resources/search` 的公开接口说明只写“为选定电影或电视剧检索
指定来源的资源”，字段表由静态分析推导，**未写明不传 `sources` 时是否默认用
影视发现配置，也未写明必填性与默认值**。结论：未确认，需令牌到位后实测
（先 dry_run 看返回，再小批量验证候选是否覆盖 115/123/光鸭）。

另注意：`POST /api/media/subscriptions`（创建订阅）未收录进 OpenAPI 公开范围，
路由本身保留鉴权、可用，但同样需令牌到位后实测确认 Bearer 调用是否放行。

## 连通性实测（2026-12-04，绿联 NAS）

| 路径 | 结果 |
| --- | --- |
| 宿主机 → `http://127.0.0.1:12366/` | 302 跳 `/login`，TTD 正常 |
| TTD 容器内 → `http://127.0.0.1:12366/` | 302，正常 |
| MP 容器 → `http://192.168.31.107:12366` | **超时不通**（NAS 上 LAN IP 自访问被墙/不通） |
| MP 容器 → `http://100.81.109.17:12366`（Tailscale） | **超时不通** |
| MP 容器 → `http://127.0.0.1:12366` | 拒绝（预期：不在同一网络命名空间） |
| MP 容器 → `http://host.docker.internal:12366` | **302，通**（MP 侧插件访问 TTD 请用这个地址） |
| 宿主机/TTD 容器 → `http://127.0.0.1:3001/api/v1/subscribe/list` | 401 `token 校验不通过`（路由存在，需 MP Token） |
| 宿主机 → `http://192.168.31.107:3001` | 超时不通（同 LAN IP 问题） |

**结论**：本插件跑在 TTD 容器内（host 网络），TTD 地址默认
`http://127.0.0.1:12366`、MP 地址默认 `http://127.0.0.1:3001`，不要改成
LAN IP。将来 MP 侧的插件（跑在 MP 容器里）访问 TTD 要用
`http://host.docker.internal:12366`。

## 导入步骤（需用户在网页操作）

1. 打开 TgtoDrive 网页 →「实用工具 → 我的插件」→「导入插件」。
2. 选择 `mp-ttd-toolbox.py`，勾选信任代码确认项，导入。
3. 打开插件卡片，填写设置并点「保存设置」：
   - **TgtoDrive OpenAPI Token**：在 TTD 网页「实用工具 → OpenAPI」创建访问令牌，
     完整令牌只显示一次，复制后填入（也可改用环境变量 `TGTO_OPENAPI_TOKEN`，
     或写入插件 data_dir 下的 `credentials.json`，见下）。
   - **MoviePilot API Token**：在 MP 设置里查看 API Token 后填入
     （或环境变量 `MP_API_TOKEN` / `credentials.json`）。
   - 其余保持默认即可：TTD 地址 `http://127.0.0.1:12366`、
     MP 地址 `http://127.0.0.1:3001`、转存目标 `115`、积分上限 `4`、
     `dry_run` 默认开启。
4. 先试运行：动作选「对账」，确认 `dry_run` 开启，点运行，核对返回的
   缺集清单与计划新建订阅数是否合理。
5. 再小批量验证：动作选「批量补搜」，`TMDB ID 列表`只填 1–2 个缺集剧的
   TMDB ID，`批量上限`填 5，`dry_run` 仍开启，运行核对计划；
   无误后关闭 `dry_run` 正式跑一次，到 TTD 网页「影视发现 → 自动订阅」
   核对订阅已创建、候选已出现。
6. 全量跑：清空 TMDB ID 列表（= 全部缺集），`批量上限`按需调大（默认 20，
   上限 100），关闭 `dry_run` 运行。

### credentials.json（可选，不用表单存令牌时）

插件 data_dir（`db/toolbox/plugins/mp-ttd-link-toolbox/` 下的数据目录）中新建
`credentials.json`：

```json
{"ttd_token": "TTD 的 OpenAPI Token", "mp_token": "MP 的 API Token"}
```

优先级：表单字段 ＞ 环境变量 ＞ `credentials.json`。
令牌绝不写进插件代码、日志或返回结果；`password` 字段在网页上只遮蔽显示，
保存值仍为服务器明文 JSON，管理员可读，请知悉。

## 定时计划（建议）

插件装好并验证通过后，在「我的插件」工具栏「定时执行」新增计划：

- 插件：MP-TTD 联动工具箱
- cron：`*/30 * * * *`（每 30 分钟，北京时间）
- 参数：复用插件已保存的设置（动作选「批量补搜」、dry_run 关闭后的设置）
- 同一插件同时只能有一个未完成任务；上一轮未跑完时本次触发自动跳过，不累积。

## 插件行为说明

- **对账（reconcile）**：只读不写。拉 MP 订阅 → 算缺集 → 拉 TTD 订阅比对 →
  汇报缺集清单与“计划新建”数，不创建订阅、不搜索。
- **批量补搜（backfill）**：对每部缺集剧，先在 TTD 创建缺失的订阅
  （`tmdb_id`、`media_type: tv`、`target_provider: 115`、
  `interval_minutes: 360`、rules 含 `max_points`），再按缺集逐集调
  `POST /api/media/resources/search`（带 `season`/`episode`，
  `sources` 默认不传）。只统计候选数，不转存。
- 缺集算法：只处理 MP 状态 `R`（订阅中）的剧集，
  缺集 = `{start_episode..total_episode} − set(note)`，`note` 为已入库集号数组；
  电影与无总集数的订阅跳过（会记在明细原因里）。
- 超时与重试：单次调用 20 秒超时，失败重试最多 3 次（间隔 2/5/10 秒），
  可覆盖 TTD 每天 03:30 重启造成的短暂离线。
- **503 处理**：POST 遇 `503 session_persistence_failed` 时不盲目重试，
  记为“结果未知”写入返回结果的 `unknown_503`，请先到 TTD 网页核对
  （订阅是否已创建 / 搜索是否已产生候选），确认未执行再补跑。
- 每次运行的台账（不含令牌）写入插件 data_dir 的 `last-run.json`。

## 阻塞项

- **OpenAPI 令牌数量为 0**（已核实）。没有令牌就无法调用需鉴权的 API，
  也无法通过 API 安装插件。令牌只能由用户在 TTD 网页创建，完整令牌只显示一次。
- MP API Token 也需用户提供（MP 设置里的 API Token）。
- 本任务未安装插件（无令牌，API 安装走不通）；待令牌到位后按上面步骤
  网页导入并验证。
