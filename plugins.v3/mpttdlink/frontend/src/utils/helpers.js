// 共享纯函数 —— 最初反推自备份 v252，此后多版在此演进（2.4.21–2.4.38）。
// 原名保留；各组件 import 后使用。
const SEL_ON_STYLE = { "border": "1px solid rgba(var(--v-theme-primary), 0.85)", "font-weight": "700" };

// 连续数字合并成区间（输入须已排序；输出 [[start, end], ...]）。
// 不排序、不去重，各调用方保留自己的归一化逻辑。
function mergeRanges(nums) {
  const ranges = []
  if (!nums.length) return ranges
  let start = nums[0]
  let prev = nums[0]
  for (const n of nums.slice(1)) {
    if (n === prev + 1) prev = n
    else {
      ranges.push([start, prev])
      start = prev = n
    }
  }
  ranges.push([start, prev])
  return ranges
}

function fmtEpRanges(missing) {
  let nums;
  try {
    nums = [...new Set((missing || []).map((x) => Number(x)).filter((n) => Number.isFinite(n)))].sort((a, b) => a - b);
  } catch {
    return `缺 ${(missing || []).length} 集`;
  }
  if (!nums.length) return "不缺";
  const ranges = mergeRanges(nums);
  const parts = ranges.slice(0, 6).map(([a, b]) => a === b ? `第 ${a} 集` : `第 ${a}–${b} 集`);
  if (ranges.length > 6) parts.push("等");
  return `缺 ${nums.length} 集（${parts.join("、")}）`;
}
function countEps(epsStr) {
  const s = String(epsStr ?? "").trim();
  if (!s || s === "—") return 0;
  let total = 0;
  const re = /E(\d+)(?:\s*-\s*E?(\d+))?/g;
  let m;
  while ((m = re.exec(s)) !== null) {
    if (m[2] !== undefined) {
      total += Math.max(0, parseInt(m[2], 10) - parseInt(m[1], 10) + 1);
    } else {
      total += 1;
    }
  }
  return total;
}
function shortEps(epsVal, maxLen = 16) {
  const s = String(epsVal ?? "—").trim();
  if (s.length <= maxLen) return s;
  const parts = s.split("、").map((p) => p.trim()).filter(Boolean);
  if (parts.length > 2) {
    const first = parts[0];
    if (first.length <= maxLen - 4) {
      const n = countEps(s);
      return n > 0 ? `${first} 等共 ${n} 集` : `${first} 等`;
    }
  }
  return s.slice(0, maxLen - 1).replace(/[、, ]+$/, "") + "…";
}
function shortReason(msg) {
  let text = String(msg ?? "").trim();
  if (!text) return "";
  let cat = "";
  for (const [kw, short] of [["动态范围", "动态范围"], ["资源类型", "片源"], ["文件大小", "文件大小"], ["画质", "画质"], ["分辨率", "分辨率"]]) {
    if (text.includes(kw)) {
      cat = short;
      break;
    }
  }
  let comp = "";
  const m = text.match(/[（(]([^）)]*[>][^）)]*)[）)]/);
  if (m) {
    comp = m[1].split("（")[0].split("，")[0].trim();
    if (comp.includes(">") && (text.includes("保留现有版本") || text.includes("删除新文件"))) {
      const idx = comp.indexOf(">");
      comp = `${comp.slice(idx + 1).trim()}<${comp.slice(0, idx).trim()}`;
    }
  }
  if (!comp && text.includes("新文件更大")) comp = "新文件更大";
  if (!comp && text.includes("保留现有版本")) comp = "已有更好版本";
  if (comp) comp = comp.replace(/\s*(>=|<=|>|<)\s*/g, " $1 ").replace(/\s+/g, " ").trim();
  if (cat && comp) return `${cat} ${comp}`;
  if (comp) return comp;
  for (const p of ["保留现有版本，删除新文件：", "洗版成功：", "洗版覆盖：", "洗版：", "worth_paid：", "worth_free：", "gapfill："]) {
    if (text.startsWith(p)) {
      text = text.slice(p.length);
      break;
    }
  }
  text = text.replace(/\s*(>=|<=|>|<)\s*/g, " $1 ").replace(/\s+/g, " ").trim();
  const mCode = text.match(/^[a-z0-9_]+[（(](.+)[）)]$/);
  if (mCode && mCode[1].trim()) text = mCode[1].trim();
  const head = text.split(/[，：：(（]/)[0].trim();
  if (head && head.length <= 16) return head;
  return text.slice(0, 16) + (text.length > 16 ? "…" : "");
}
function fmtEpisodeList(epsBySeason) {
  const seasons = Object.keys(epsBySeason).map(Number).sort((a, b) => a - b);
  const out = [];
  for (const s of seasons) {
    const nums = [...new Set(epsBySeason[s])].sort((a, b) => a - b);
    if (!nums.length) continue;
    const ranges = mergeRanges(nums);
    const segs = ranges.map(([a, b]) => a === b ? `E${a}` : `E${a}-E${b}`);
    out.push(`S${String(s).padStart(2, "0")} ${segs.join("、")}`);
  }
  return out.join("；");
}
function parseRecTime(s) {
  if (s === null || s === void 0) return null;
  const txt = String(s).trim();
  if (!txt) return null;
  let ms = Date.parse(txt.replace(/Z$/i, "+00:00"));
  if (Number.isNaN(ms)) {
    const m = txt.match(/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?/);
    if (m) {
      ms = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]), Number(m[4]), Number(m[5]), Number(m[6] || 0)).getTime();
    } else {
      const m2 = txt.match(/^(\d{2})-(\d{2}) (\d{2}):(\d{2})/);
      if (m2) {
        const now = /* @__PURE__ */ new Date();
        ms = new Date(now.getFullYear(), Number(m2[1]) - 1, Number(m2[2]), Number(m2[3]), Number(m2[4])).getTime();
      } else {
        const m3 = txt.match(/^(\d{2}):(\d{2})/);
        if (m3) {
          const now = /* @__PURE__ */ new Date();
          ms = new Date(now.getFullYear(), now.getMonth(), now.getDate(), Number(m3[1]), Number(m3[2])).getTime();
        }
      }
    }
  }
  return Number.isNaN(ms) ? null : ms / 1e3;
}
function parseEpsIntoMap(epsStr, epsBySeason) {
  const s = String(epsStr ?? "").trim();
  if (!s) return false;
  const segments = s.split(/[;；]/);
  let matchedAny = false;
  let curSeason = null;
  for (const rawSeg of segments) {
    const seg = rawSeg.trim();
    if (!seg) continue;
    const sm = seg.match(/^S(\d{1,2})\s*(.*)$/i);
    let body = seg;
    if (sm) {
      curSeason = Number(sm[1]);
      body = sm[2].trim();
    }
    if (curSeason === null || !body) continue;
    // 支持 E1-E58、E143、E167、E170 等顿号/逗号分隔列表
    const tokens = body.split(/[、,，\s]+/).filter(Boolean);
    for (const tk of tokens) {
      const em = tk.match(/^E(\d{1,4})(?:-E?(\d{1,4}))?$/i);
      if (!em) continue;
      const a = Number(em[1]);
      const b = em[2] ? Number(em[2]) : a;
      if (b < a || b - a > 2000) continue;
      const arr = epsBySeason[curSeason] = epsBySeason[curSeason] || [];
      for (let e = a; e <= b; e++) arr.push(e);
      matchedAny = true;
    }
  }
  return matchedAny;
}
function isOrgPackMergeable(it) {
  if (!it || it.is_failed) return false;
  const st = String(it.status ?? "").trim();
  return ["已入库", "最新入库", "已洗版", "洗版入库", "已整理"].includes(st);
}
function groupPackRecords(items) {
  const clean = (items || []).filter((it) => it && typeof it === "object");
  // Pass 1（第 2 项）：把「转存待整理 / 已转存」与同剧后续整理结果联动
  const orgByTitle = new Map();
  for (const it of clean) {
    const t = String(it.title ?? "").trim();
    if (!t) continue;
    const st = String(it.status ?? "").trim();
    const isOrgDone = isOrgPackMergeable(it);
    const isOrgFail = Boolean(it.is_failed) && (st.includes("整理") || st.includes("失败"));
    if (isOrgDone || isOrgFail) {
      if (!orgByTitle.has(t)) orgByTitle.set(t, []);
      orgByTitle.get(t).push(it);
    }
  }
  const nowSec = Date.now() / 1e3;
  const absorbedTransferAtByKey = new Map();
  const afterCorrelate = [];
  for (const it of clean) {
    const st = String(it.status ?? "").trim();
    const isPendingTransfer = (st === "已转存" || st === "转存待整理") && !it.is_failed && !String(it.organize_at || "").trim();
    if (!isPendingTransfer) {
      afterCorrelate.push(it);
      continue;
    }
    const t = String(it.title ?? "").trim();
    const tTs = parseRecTime(it.transfer_at ?? it.at_raw ?? it.at);
    const cands = orgByTitle.get(t) || [];
    const matchedDone = [];
    const matchedFail = [];
    for (const c of cands) {
      const cTs = parseRecTime(c.organize_at ?? c.at_raw ?? c.at);
      if (tTs !== null && cTs !== null && cTs >= tTs - 60 && cTs <= tTs + 4 * 3600) {
        if (c.is_failed) matchedFail.push(c);
        else matchedDone.push(c);
      }
    }
    if (matchedDone.length) {
      const sameSrcDone = matchedDone.find((c) => String(c.source || "") === String(it.source || ""));
      if (sameSrcDone) {
        // 同渠道已有后续整理卡片，吸收该「转存待整理」并把转存时间透传给整理包
        const tk = `${t}||${String(it.source || "")}`;
        const prev = absorbedTransferAtByKey.get(tk);
        const rawT = String(it.transfer_at || it.at_raw || it.at || "");
        if (!prev || (tTs !== null && prev.ts !== null && tTs < prev.ts)) {
          absorbedTransferAtByKey.set(tk, { raw: rawT, ts: tTs });
        }
        continue;
      }
      // 整理记录在另一渠道（如 115/网盘整理/分享整理）：升级为整理记录的最终状态并继承缺失的集数/画质/体积/Emby 信息
      const latestOrg = matchedDone[0];
      const origEps = String(it.eps || "").trim();
      const inheritEps = (!origEps || origEps === "—" || origEps === "整包") && latestOrg.eps ? latestOrg.eps : it.eps;
      const orgSt = String(latestOrg.status || "已入库").trim();
      const isWashFinal = ["已洗版", "洗版入库"].includes(orgSt);
      afterCorrelate.push({
        ...it,
        eps: inheritEps,
        kind: it.kind || latestOrg.kind,
        resolution: it.resolution || latestOrg.resolution || "",
        quality: it.quality || latestOrg.quality || "",
        size: it.size || latestOrg.size || "",
        torrent_name: it.torrent_name || latestOrg.torrent_name || "",
        storage_stage: latestOrg.storage_stage || it.storage_stage || "",
        emby_at: it.emby_at || latestOrg.emby_at || "",
        emby_preexisting: Boolean(it.emby_preexisting || latestOrg.emby_preexisting),
        status: isWashFinal ? "已洗版" : "已入库",
        organize_at: String(latestOrg.organize_at || latestOrg.at_raw || latestOrg.at || ""),
        reason: isWashFinal ? String(latestOrg.reason || it.reason || "") : String(latestOrg.reason || "")
      });
      continue;
    }
    if (matchedFail.length) {
      const f = matchedFail[0];
      const fMsg = String(f.error_msg || f.reason || "整理异常").trim();
      afterCorrelate.push({
        ...it,
        status: "整理异常",
        is_failed: true,
        error_msg: fMsg,
        reason: fMsg
      });
      continue;
    }
    // 未匹配到整理日志但 Emby 已确认在库：直接升级为最终状态「已入库」
    if (String(it.emby_at || "").trim() || it.emby_preexisting) {
      afterCorrelate.push({
        ...it,
        status: "已入库"
      });
      continue;
    }
    if (tTs !== null && nowSec - tTs > 1800 && nowSec - tTs < 48 * 3600) {
      afterCorrelate.push({
        ...it,
        status: "整理超时",
        warn: String(it.warn || "").trim() || "转存超 30 分钟未整理"
      });
      continue;
    }
    if (tTs !== null && nowSec - tTs >= 48 * 3600) {
      afterCorrelate.push({
        ...it,
        _historical_transfer: true
      });
      continue;
    }
    afterCorrelate.push(it);
  }

  // Pass 2（第 4 项方案 A）：同剧名 + 同渠道 + 同分辨率 + 5 分钟批次窗内的入库/洗版记录合为 1 张包卡片
  const grouped = [];
  const packBuckets = new Map();
  for (const it of afterCorrelate) {
    const ts = parseRecTime(it.at_raw ?? it.at);
    if (isOrgPackMergeable(it)) {
      const pKey = `${String(it.title ?? "")}||${String(it.source ?? "")}||${String(it.resolution ?? "")}`;
      const list = packBuckets.get(pKey) || [];
      const hit = list.find((g) => {
        if (ts === null || g.ts === null) return String(it.at ?? "") === String(g.items[0].at ?? "");
        return Math.abs(ts - g.minTs) <= 300 || Math.abs(ts - g.maxTs) <= 300;
      });
      if (hit) {
        hit.items.push(it);
        if (ts !== null) {
          hit.minTs = hit.minTs === null ? ts : Math.min(hit.minTs, ts);
          hit.maxTs = hit.maxTs === null ? ts : Math.max(hit.maxTs, ts);
        }
        continue;
      }
      const ng = { isPack: true, key: pKey, items: [it], ts, minTs: ts, maxTs: ts };
      grouped.push(ng);
      list.push(ng);
      packBuckets.set(pKey, list);
      continue;
    }
    const key = JSON.stringify([
      String(it.title ?? ""),
      String(it.source ?? ""),
      String(it.status ?? ""),
      String(it.reason ?? ""),
      String(it.resolution ?? ""),
      String(it.quality ?? "")
    ]);
    const last = grouped[grouped.length - 1];
    if (last && !last.isPack && last.key === key) {
      const prevTs = last.ts;
      const prevAt = String(last.items[last.items.length - 1].at ?? "");
      if (ts === null || prevTs === null) {
        if (String(it.at ?? "") === prevAt) {
          last.items.push(it);
          if (ts !== null) last.ts = ts;
          continue;
        }
      } else if (Math.abs(ts - prevTs) <= 1800) {
        last.items.push(it);
        last.ts = ts;
        continue;
      }
    }
    grouped.push({ isPack: false, key, items: [it], ts, minTs: ts, maxTs: ts });
  }

  const out = [];
  for (const g of grouped) {
    if (g.items.length === 1) {
      const single = { ...g.items[0] };
      const tk = `${String(single.title ?? "").trim()}||${String(single.source ?? "")}`;
      const absT = absorbedTransferAtByKey.get(tk);
      if (absT && !String(single.transfer_at || "").trim()) single.transfer_at = absT.raw;
      out.push(single);
      continue;
    }
    // 优先选一条非洗版或最新记录作 base；若混合入库+洗版，以「已入库」为主状态并附「含洗版 N 集」
    const inItems = g.items.filter((it) => !["已洗版", "洗版入库"].includes(String(it.status ?? "").trim()));
    const washItems = g.items.filter((it) => ["已洗版", "洗版入库"].includes(String(it.status ?? "").trim()));
    const base = { ...(inItems[0] || g.items[0]) };
    const epsBySeason = {};
    let parsedAny = false;
    for (const it of g.items) {
      if (parseEpsIntoMap(it.eps, epsBySeason)) parsedAny = true;
    }
    if (parsedAny && Object.keys(epsBySeason).length) {
      base.eps = fmtEpisodeList(epsBySeason);
    } else if (new Set(g.items.map((it) => String(it.eps ?? ""))).size === 1) {
      base.eps = String(g.items[0].eps ?? "");
    } else {
      base.eps = [...new Set(g.items.map((it) => String(it.eps ?? "")).filter(Boolean))].join("、");
    }
    base.group_n = g.items.length;
    // 混合入库+洗版 / 多洗版原因：生成结构化明细供悬浮窗展示
    if (g.isPack && (washItems.length > 0 || inItems.length > 1)) {
      const inMap = {};
      const washMap = {};
      for (const it of inItems) parseEpsIntoMap(it.eps, inMap);
      for (const it of washItems) parseEpsIntoMap(it.eps, washMap);
      const inN = Object.values(inMap).reduce((a, b) => a + new Set(b).size, 0) || inItems.length;
      const washN = Object.values(washMap).reduce((a, b) => a + new Set(b).size, 0) || washItems.length;
      const washReasons = [...new Set(washItems.map((it) => String(it.reason || "").trim()
        .replace(/^(?:洗版覆盖|洗版成功|洗版入库)[：:]\s*/g, "")
        .replace(/文件大小优先\([^)]*新文件更大[^)]*\)/g, "文件大小 新文件更大")
        .trim()).filter(Boolean))];
      const washEpsTxt = fmtEpisodeList(washMap);
      const breakdown = [];
      if (inItems.length) breakdown.push({ label: "新入库", value: `共 ${inN} 集` });
      if (washItems.length) {
        const epPart = washEpsTxt ? `${washEpsTxt}（共 ${washN} 集` : `共 ${washN} 集（`;
        const reasonPart = washReasons.length ? `${washEpsTxt ? "；" : ""}${washReasons.slice(0, 2).join("；")}` : "";
        const val = washEpsTxt
          ? `${epPart}${reasonPart}）`
          : (reasonPart ? `共 ${washN} 集（${washReasons.slice(0, 2).join("；")}）` : `共 ${washN} 集`);
        breakdown.push({ label: "洗版覆盖", value: val });
      }
      if (breakdown.length) base.pack_breakdown = breakdown;
      if (inItems.length && washItems.length) {
        base.status = inItems[0].status || "已入库";
        base.pack_note = `含洗版 ${washN} 集`;
      } else if (!inItems.length && washItems.length > 1 && washReasons.length > 1) {
        base.reason = washReasons.slice(0, 2).join("；");
      }
    }
    // 继承组内已确认的 Emby 入库状态（避免合并包误显示「待入库」）
    if (!base.emby_at) {
      const withEmby = g.items.find((it) => String(it.emby_at || "").trim());
      if (withEmby) base.emby_at = withEmby.emby_at;
    }
    if (!base.emby_preexisting && g.items.some((it) => it.emby_preexisting)) {
      base.emby_preexisting = true;
    }
    // 保留最新的整理时间与最早的转存时间
    const tk = `${String(base.title ?? "").trim()}||${String(base.source ?? "")}`;
    const absT = absorbedTransferAtByKey.get(tk);
    if (absT && !String(base.transfer_at || "").trim()) base.transfer_at = absT.raw;
    if (!String(base.torrent_name || "").trim()) {
      const named = g.items.find((it) => String(it.torrent_name || "").trim());
      if (named) base.torrent_name = String(named.torrent_name).trim();
    }
    out.push(base);
  }
  return out;
}
function movieSets(shows) {
  const list = (shows || []).filter((s) => s.kind === 'movie')
  return {
    sids: new Set(list.map((s) => String(s.sid))),
    titles: new Set(list.map((s) => String(s.title)))
  }
}

// 'YYYY-MM-DD' -> 周日..周六（无效返回 ''；按日历日期算，与时区无关）
function weekdayZh(dateStr) {
  const m = String(dateStr || "").trim().match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return "";
  const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  if (Number.isNaN(d.getTime())) return "";
  return ["周日", "周一", "周二", "周三", "周四", "周五", "周六"][d.getDay()];
}
// 目标日期相对今天所在的周（周一起）：0=本周，1=下周，2=下下周及以后，负数=过去；无效返回 null
function weekOffset(dateStr, todayStr) {
  const m1 = String(dateStr || "").trim().match(/^(\d{4})-(\d{2})-(\d{2})$/);
  const m2 = String(todayStr || "").trim().match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m1 || !m2) return null;
  const a = new Date(Number(m1[1]), Number(m1[2]) - 1, Number(m1[3]));
  const b = new Date(Number(m2[1]), Number(m2[2]) - 1, Number(m2[3]));
  if (Number.isNaN(a.getTime()) || Number.isNaN(b.getTime())) return null;
  const mondayOf = (d) => {
    const t = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    t.setDate(t.getDate() - ((t.getDay() + 6) % 7));
    return t.getTime();
  };
  return Math.round((mondayOf(a) - mondayOf(b)) / (7 * 864e5));
}
function todayCst() {
  return cstDateOffset(0)
}
// 2.4.38：Intl formatter 提为模块级单例（构造是毫秒级，批量调用时可观）。
const CST_DATE_FMT = new Intl.DateTimeFormat("en-CA", {
  timeZone: "Asia/Shanghai",
  year: "numeric",
  month: "2-digit",
  day: "2-digit"
});
const CST_HM_FMT = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Shanghai",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false
});
function cstDateOffset(daysOffset = 0) {
  return CST_DATE_FMT.format(new Date(Date.now() + daysOffset * 864e5));
}
function isRecFailedCommon(r, stText) {
  // Phase 2C 定稿：主动删除、下载失败（中途主动删种）、超时切源均不算红色系统失败，
  // 不计入顶部失败数字、不标红告警。
  const st = String(stText || "").trim();
  const rs = String((r && r.reason) || "").trim();
  if (st === "下载失败" || st === "主动删除" || st === "超时切源" || rs.includes("主动删除") || rs.includes("超时切源")) {
    return false;
  }
  if (r && r.is_failed) return true;
  return ["失败", "异常", "错误", "告警"].some((k) => st.includes(k));
}
// 从种子标题/备注提取画质标记（2.4.36，用户定稿）：高码类标记（HQ / 高码率 / 高码 /
// EDR / 60fps / HFR / 高帧率，2.4.37 与 MP 规则 HQ 六种标记对齐）任意一个出现，
// 统一只显示一个 HQ 标签；10bit 与动态范围单独显示。动态范围认杜比视界 P7/P5/P8、
// HDR10+、HDR10、HDR Vivid、普通 HDR、HLG（2.4.64 补普通 HDR，此前只认 HDR10+
// 导致标题含 HDR 也不显示）。
// 显示顺序：HQ、10bit、动态范围。
// 提取范围覆盖标题 + 备注：记录 torrent_name 含备注括号；TTD 候选 source_title /
// source_msg + 技术/规格标签；MP 候选 title（带 site_name 才认，避免把剧名当种子名）；
// 后端 high_bitrate 标记优先。中文词不用 \b（对中文失效）；英文词加边界防误伤
// （QHstudio 不含独立 HQ、160fps 不是 60fps、“高清”不含“高码”不误判）。
function bitrateTags(r) {
  const parts = [r.torrent_name, r.src_file, r.source_title, r.source_msg, r.quality,
    r.resource_effect, r.resource_specification, r.video_range, r.dyn_text];
  if (r.site_name !== undefined || r.pack_key !== undefined) parts.push(r.title);
  if (Array.isArray(r.technical_tags)) parts.push(r.technical_tags.join(" "));
  if (Array.isArray(r.resource_spec_tags)) parts.push(r.resource_spec_tags.join(" "));
  const text = parts.filter(Boolean).join(" ");
  const out = [];
  const high = r.high_bitrate === true
    || /高码|高帧率/.test(text)
    || /(^|[^0-9])60\s*fps([^a-z0-9]|$)/i.test(text)
    || /60\s*帧/.test(text)
    || /(^|[^a-z0-9])(hq|edr|hfr)([^a-z0-9]|$)/i.test(text);
  if (high) out.push("HQ");
  if (/\b10\s*bit\b/i.test(text)) out.push("10bit");
  let dyn = "";
  const dvM = text.match(/(?:dovi|dolby[ .]?vision|杜比视界|(?<![a-z0-9])dv(?![a-z0-9]))\s*(?:p\s*([578])|profile\s*([578]))?/i);
  if (dvM || r.dolby_vision === true || /(^|[^a-z0-9])dv([^a-z0-9]|$)/i.test(text)) {
    const profile = dvM && (dvM[1] || dvM[2]);
    dyn = profile ? `杜比视界 P${profile}` : "杜比视界";
  } else if (/\bHDR10\+/i.test(text)) dyn = "HDR10+";
  else if (/\bHDR10\b/i.test(text)) dyn = "HDR10";
  else if (/\bHDR[\s-]?Vivid\b/i.test(text)) dyn = "HDR Vivid";
  else if (/\bHDR\b/i.test(text)) dyn = "HDR";
  else if (/\bHLG\b/i.test(text)) dyn = "HLG";
  else if (Number(r.dyn_tier) >= 6) dyn = "杜比视界";
  else if (Number(r.dyn_tier) === 5) dyn = "HDR10+";
  else if (Number(r.dyn_tier) === 4) dyn = "HDR Vivid";
  else if (Number(r.dyn_tier) === 3) dyn = "HDR10";
  else if (Number(r.dyn_tier) === 2) dyn = "HDR";
  if (dyn) out.push(dyn);
  return out;
}
function qualityWithTags(r) {
  let q = [r.resolution, r.quality].filter(Boolean).join(" ").trim();
  // Phase 2C 定稿：杜比视界绝不同时堆叠 HDR10+/HDR10/HDR 标签（如 "HDR10+ · 杜比视界" → "杜比视界"）。
  const hasDv = /(dovi|dolby[ .]?vision|杜比视界|\bDV\b)/i.test(q) || bitrateTags(r).some((t) => t.startsWith("杜比视界"));
  if (hasDv && q) {
    q = q.replace(/\bHDR(?:10\+?|[\s-]?Vivid)?\b/gi, "").replace(/\s*·\s*·\s*/g, " · ").replace(/^\s*·\s*|\s*·\s*$/g, "").replace(/\s{2,}/g, " ").trim();
  }
  const tags = bitrateTags(r).filter((tag) => {
    if (hasDv && /^HDR/i.test(tag)) return false;
    if (!q) return true;
    if (q.toLowerCase().includes(tag.toLowerCase())) return false;
    // quality 已带 DV/HDR10+ 等等价标签时不重复拼动态范围。
    if (tag.startsWith("杜比视界") && /(dovi|dolby|杜比视界|\bDV\b)/i.test(q)) return false;
    if (tag === "HDR" && /\bHDR/i.test(q)) return false;
    if (tag === "HDR10" && /\bHDR10/i.test(q)) return false;
    return true;
  });
  return tags.length ? (q ? q + " · " + tags.join(" · ") : tags.join(" · ")) : q;
}
function computeQualPts(r) {
  const q = qualityWithTags(r);
  const sz = String(r.size || "").trim();
  if (r.channel === "cloud") {
    const pts = r.points;
    if (pts !== null && pts !== void 0) {
      const ptsS = Number(pts) === 0 ? "0 分" : `${pts} 分`;
      const txt = [q, sz, ptsS].filter(Boolean).join(" · ") || "—";
      return { q, pts: ptsS, isPaid: Number(pts) > 0, text: txt };
    }
    const txt = [q, sz].filter(Boolean).join(" · ") || "—";
    return { q, pts: null, isPaid: false, text: txt };
  }
  const txt = [q, sz].filter(Boolean).join(" · ") || String(r.downloader || "") || "—";
  return { q, pts: null, isPaid: false, text: txt };
}
// 2.4.21：画质紧凑显示默认不显示 WEB-DL（用户 2026-12-11 定）。
// quality 字段实际写法有 WEB-DL / WEBDL / WEB DL / WEB（独立词）等变体；WEBRip 不动
// （\b 边界保证 WEBRip 里的 WEB 不会被误去）；动态范围标签（DoVi P5 / HDR10+ 等）保留。
// 2.4.25：从 RecordsCard.vue 移到共享 helper，供 ShowDetail、GapfillCard 复用（同一规则）。
// 只用于紧凑显示；悬浮窗/详情处用未过滤原值。
function stripWebDl(text) {
  let s = String(text || "");
  s = s.replace(/\bWEB[\s-]?DL\b/gi, "");
  s = s.replace(/\bWEB\b/gi, "");
  s = s.replace(/\s*·\s*·\s*/g, " · ").replace(/^\s*·\s*|\s*·\s*$/g, "").replace(/\s{2,}/g, " ").trim();
  return s;
}
// 2.4.28：纠错——2.4.27 把渠道（大类）颜色也改白了，用户纠正“渠道颜色不要变，只改来源”。catColor 恢复 2.4.26 原值（按渠道分支）；subColor 只改来源（非 Re0 白 0.65、Re0 金色）。2.4.29：用户 06:50 纠正 Re0 就是金色（2.4.28 的深橙已撤回）、主动订阅改蓝色 var(--mpt-blue)。
// 2.4.38：记录画质格 + 悬浮窗行统一入口（原 RecordsCard 与 ShowDetail 各一份逐字重复）。
// 格子过滤 WEB-DL（2.4.21 用户定）；悬浮窗完整含 WEB-DL（2.4.22 用户定）。
// 悬浮窗行：画质 / 体积 / 积分（仅云盘且 points 非空；0 分按 is_unlocked 区分
// “已解锁”与“免费”，>0 分为“付费”；MP-PT 无积分行）。
function qualAndTip(r) {
  const base = computeQualPts(r);
  const qual = { ...base, q: stripWebDl(base.q), text: stripWebDl(base.text) };
  const tip = [{ label: "画质", value: base.q || "—", tone: "value" }];
  const sz = String(r.size || "").trim();
  if (sz) tip.push({ label: "体积", value: sz, tone: "value" });
  if (r.channel === "cloud" && r.points !== null && r.points !== undefined) {
    const pts = Number(r.points);
    const note = pts > 0 ? "付费" : (r.is_unlocked ? "已解锁" : "免费");
    const ptsS = pts === 0 ? "0 分" : `${r.points} 分`;
    tip.push({ label: "积分", value: `${ptsS}（${note}）`, tone: pts > 0 ? "gold" : "value" });
  }
  return { qual, tip };
}
function sourceColors(cat, sub) {
  const c = String(cat || "").trim();
  const s = String(sub || "").trim();
  const WHITE = "rgba(255, 255, 255, 0.65)";
  const RE0 = "var(--mpt-gold)";
  let catColor;
  if (c === "主动订阅") catColor = "var(--mpt-blue)";
  else if (c === "MP-PT" || c === "MP") catColor = "var(--mpt-purple-2)";
  else if (c.includes("频道监控")) catColor = "var(--mpt-blue-2)";
  else if (c === "115") catColor = "var(--mpt-blue)";
  else catColor = "var(--mpt-text-3)";
  if (c.includes("Re0")) catColor = RE0;
  return {
    catColor,
    subColor: s.includes("Re0") ? RE0 : WHITE,
  };
}
function latestAirDate(b) {
  let maxAired = Number(b.max_aired || 0);
  const airDates = b.air_dates || {};
  let latest = String(b.latest_air_date || "").trim();
  if (!latest && maxAired > 0) latest = String(airDates[String(maxAired)] || "").trim();
  if (!latest && Object.keys(airDates).length) {
    const todayStr = todayCst();
    const dated = Object.entries(airDates).filter(([k, v]) => /^\d+$/.test(k) && String(v || "").trim() && String(v).trim() <= todayStr).map(([k, v]) => [Number(k), String(v).trim()]);
    if (dated.length) {
      dated.sort((a, b2) => a[0] - b2[0]);
      const [ep, d] = dated[dated.length - 1];
      latest = d;
      if (!maxAired) maxAired = ep;
    }
  }
  return [maxAired, latest];
}
function nextAirDate(b) {
  const airDates = b.air_dates || {};
  const unairedList = (b.unaired_list || []).map((x) => Number(x)).filter((n) => Number.isFinite(n));
  let nxtEp = Number(b.next_ep || 0);
  let nxtD = String(b.next_air_date || "").trim();
  if ((!nxtEp || !nxtD) && Object.keys(airDates).length) {
    for (const epU of [...unairedList].sort((a, b2) => a - b2)) {
      const uDate = String(airDates[String(epU)] || "").trim();
      if (uDate) {
        nxtEp = epU;
        nxtD = uDate;
        break;
      }
    }
  }
  return [nxtEp, nxtD];
}
function inferStageFromRec(rec) {
  if (!rec || typeof rec !== "object") return "";
  const explicit = String(rec.storage_stage || "").trim();
  const src = `${rec.source || ""} ${rec.source_cat || ""} ${rec.source_sub || ""}`;
  // 2.6.18：后端旧阶段 LOCAL 与来源矛盾时以来源为准（主动订阅/115 不标本地）
  if (explicit === "LOCAL" && (src.includes("115") || src.includes("网盘") || src.includes("主动订阅") || src.includes("频道监控") || rec.is_ttd_history)) return "CD2_115";
  if (explicit) return explicit;
  if (src.includes("分享整理") || /strm/i.test(src) || String(rec.organize_method || "") === "115/分享整理") return "SHARE_STRM";
  // 2.6.18：来源优先于渠道，115/主动订阅不得因 channel=pt 标本地
  if (src.includes("115") || src.includes("网盘") || src.includes("主动订阅") || src.includes("频道监控") || rec.is_ttd_history) return "CD2_115";
  if (rec.channel === "pt" || src.includes("MP-PT") || src.includes("MP 整理")) return "LOCAL";
  return "";
}
function normStatusText(statusText, rec = null) {
  const s = String(statusText ?? "").trim();
  if (s.toLowerCase() === "unrecognized") return "未识别";
  const reason = String((rec && rec.reason) || "").trim();
  // 1) 主动删种与超时切源直白展示，不标红误导
  if (s === "下载失败" && reason.includes("主动删除")) return "主动删除";
  if (reason.includes("超时切源")) return "超时切源";
  // 2) 下载中细分：带洗版/提升理由直接展示「洗版下载中」，磁力离线展示「离线下载中」
  if (s === "下载中") {
    if (/洗版|提升|更优|规则组/.test(reason)) return "洗版下载中";
    if (rec && String(rec.source || "").toLowerCase().includes("offline")) return "离线下载中";
    return "下载中";
  }
  // 3) 转存与整理中间态清晰分层（超过 48h 的历史转存项显示中性「已转存」）
  if (s === "已转存") return (rec && rec._historical_transfer) ? "已转存" : "转存待整理";
  if (s === "VERIFY_WARN" || s === "入库告警") return "入库告警";
  if (s === "ORGANIZED" || s === "待验真" || s === "待Emby验真") return "待 Emby 验真";
  // 4) 已入库 / 已洗版统一附加 5 阶段存储位置后缀（·本地 / ·115 / ·STRM / STRM 冲突）
  const stg = inferStageFromRec(rec);
  const stgSuffix = stg === "STRM_CONFLICT" ? "·双源" : stg === "SHARE_STRM" ? "·STRM" : stg === "CD2_115" ? "·115" : stg === "LOCAL" ? "·本地" : "";
  if (s === "已整理" && rec && !rec.emby_at && !rec.emby_preexisting) return "待 Emby 验真";
  if (s === "洗版入库" || s === "已洗版") return "已洗版" + stgSuffix;
  if (s === "已整理" || s === "已入库" || s === "最新入库") return (s === "最新入库" ? "最新入库" : "已入库") + stgSuffix;
  return s || "—";
}
function statusBadgeStyle(statusText, isFailed = false) {
  const st = normStatusText(statusText);
  if (st === "洗版下载中") return ["var(--mpt-purple-2)", true];
  if (st === "下载中" || st === "离线下载中" || st === "转存待整理" || st === "已转存" || st === "超时切源") {
    return ["var(--mpt-blue-2)", false];
  }
  if (st === "主动删除" || st === "下载失败" || st === "已下载" || st === "已转存") {
    return ["var(--mpt-text-3)", false];
  }
  if (st === "待 Emby 验真" || st === "入库告警" || st === "整理超时") {
    return ["var(--mpt-gold)", st === "入库告警" || st === "整理超时"];
  }
  if (isFailed || ["失败", "异常", "错误"].some((k) => st.includes(k))) return ["var(--mpt-red)", true];
  if (st.startsWith("已入库") || st.startsWith("最新入库")) return ["var(--mpt-green)", true];
  if (st.startsWith("已洗版") || st.startsWith("洗版入库")) return ["var(--mpt-purple)", true];
  if (st === "已删除") return ["var(--mpt-gold)", false];
  return ["var(--mpt-text-3)", false];
}
function splitSource(source, sourceCat, sourceSub) {
  const cat = String(sourceCat ?? "").trim();
  const sub = String(sourceSub ?? "").trim();
  const src = String(source ?? "").trim();
  // 2.6.19 详细来源兜底：source_cat 非空但 source_sub 为空时，
  // 仍解析 source 括号/最初来源串里的渠道（观影/SeedHub/Re0 等），
  // 不再直接返回吞掉详细来源。
  if (cat && sub) return { cat, sub };
  if (cat && !sub) {
    const m = src.match(/[（(]([^）)]+)[）)]/) || src.match(/^(?:主动订阅|频道监控|手动链接)\s*·\s*(.+)$/) || src.match(/^(?:MP-PT|115监控|115频道监控)\/(.+)$/);
    return { cat, sub: m && m[1] ? m[1].trim() : sub };
  }
  if (src.startsWith("MP-PT/")) return { cat: "MP-PT", sub: src.slice(6).trim() || sub };
  if (src.startsWith("115监控/") || src.startsWith("115频道监控/")) return { cat: "115频道监控", sub: src.split("/").slice(1).join("/").trim() || sub };
  const dotM = src.match(/^(主动订阅|频道监控|手动链接)\s*·\s*(.+)$/);
  if (dotM) return { cat: dotM[1] === "频道监控" ? "115频道监控" : dotM[1], sub: dotM[2].trim() || sub };
  if (src.includes("主动订阅")) {
    const m = src.match(/[（(]([^）)]+)[）)]/);
    return { cat: "主动订阅", sub: m && m[1] ? m[1].trim() : sub };
  }
  if (src === "115 频道监控" || src === "115频道监控") return { cat: "115频道监控", sub };
  if (src === "115 网盘整理") return { cat: "115", sub: "网盘整理" };
  if (src === "115 分享整理") return { cat: "115", sub: "分享整理" };
  if (src === "MP 整理") return { cat: "MP", sub: "整理" };
  if (src.includes("MP-PT")) return { cat: "MP-PT", sub };
  return { cat: src || "—", sub };
}
function normRecEps(rec, movieSids, movieTitles) {
  const raw = String(rec.eps ?? "—").trim();
  const rsid = String(rec.sid ?? "");
  const rtitle = String(rec.title ?? "").trim();
  // Phase 2C 定稿：电影绝不显示「共 1 集 S01E07」等剧集格式，统一只显示「电影」。
  if (rec.kind === "movie" || (rsid && movieSids.has(rsid)) || (rtitle && movieTitles.has(rtitle))) {
    return "电影";
  }
  if (raw === "整片/整季" || raw === "整片/分享") {
    return raw === "整片/分享" ? "电影" : "整季";
  }
  return raw;
}
// 2.4.30：集数悬浮详情带总集数。完整集数串 +（共 N 集），count>0 才拼后缀；
// “电影”/“整季”/“—”时 countEps 为 0，原样返回。
function epsTitleWithCount(rec, movieSids, movieTitles) {
  const full = normRecEps(rec, movieSids, movieTitles);
  const n = countEps(full);
  return n > 0 ? `${full}（共 ${n} 集）` : full;
}
function fmtRecTime(atRaw, atFallback = "") {
  const raw = String(atRaw ?? "").trim();
  if (/T|\+|Z$/.test(raw)) {
    const d = new Date(raw);
    if (!Number.isNaN(d.getTime())) {
      const mm = String(d.getMonth() + 1).padStart(2, "0");
      const dd = String(d.getDate()).padStart(2, "0");
      const hh = String(d.getHours()).padStart(2, "0");
      const mi = String(d.getMinutes()).padStart(2, "0");
      return `${mm}-${dd} ${hh}:${mi}`;
    }
  }
  const m = raw.match(/^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})/);
  if (m) return `${m[2]}-${m[3]} ${m[4]}:${m[5]}`;
  return atFallback || "—";
}

// 2.4.26（F-S7）：上海日期/时间统一入口（原 RecordsCard isTodayRec 与 AppPage fmtBgTime 各写一份 Intl）。
// 入参为 Date；fmtRecTime 的本地时区口径不动。
function fmtCstDate(d) {
  return CST_DATE_FMT.format(d);
}
function fmtCstHm(d) {
  return CST_HM_FMT.format(d);
}
// 2.4.26（F-S1）：MP/TTD 搜索跳转统一入口（原 ShowDetail 与 GapfillCard 各写一份）。
// MP：/#/resource?keyword=..&type=..；TTD：作品详情页深链 md_work_id/md_work_type/md_work_title。
// 2.5.16：TTD/Emby 深链 host 派生。ttd_base 是 MP 容器内地址
// （172.19.0.1/127.0.0.1/localhost），浏览器打不开；旧版写死局域网 IP，
// 脱敏推 GitHub 时被误改成 127.0.0.1，商店版装回线上后深链全跳回环被拒。
// 治本：内网/回环 host 换成浏览器当前 window.location.hostname——用局域网
// 开 MP 就跳局域网、用 Tailscale 开就跳 Tailscale（同机不同端口），不写死
// 任何内网 IP。hostname 为空（非浏览器环境）时保持原样。显式配置的真实
// host（如 emby_public_host 填的地址）不在改写名单内，不覆盖用户配置。
const INNER_HOSTS = new Set(["172.19.0.1", "127.0.0.1", "localhost", "host.docker.internal"]);
function browserHostname(explicit) {
  if (explicit !== undefined) return String(explicit || "").trim();
  try {
    return (typeof window !== "undefined" && window.location && window.location.hostname) || "";
  } catch { return ""; }
}
function rewriteInnerHost(url, hostname) {
  const raw = String(url || "");
  if (!raw) return raw;
  const host = browserHostname(hostname);
  if (!host) return raw;
  try {
    const u = new URL(raw);
    if (!INNER_HOSTS.has(u.hostname.toLowerCase())) return raw;
    u.hostname = host;
    return u.toString();
  } catch {
    return raw.replace(/^(https?:\/\/)(172\.19\.0\.1|127\.0\.0\.1|localhost|host\.docker\.internal)(?=[:/?#]|$)/i, `$1${host}`);
  }
}
function mpSearchUrl(title, isMovie, origin) {
  const kw = String(title || "").trim();
  if (!kw) return "";
  const base = String(origin || "");
  return `${base}/#/resource?keyword=${encodeURIComponent(kw)}&type=${isMovie ? "movie" : "tv"}`;
}
function ttdSearchUrl({ title = "", tmdbId = "", isMovie = false, ttdBase = "", hostname } = {}) {
  let base = String(ttdBase || "").replace(/\/$/, "");
  if (!base) return "";
  base = rewriteInnerHost(base, hostname).replace(/\/$/, "");
  const tmdb = String(tmdbId || "").trim();
  if (!tmdb) return base + "/";
  const q = new URLSearchParams({
    md_work_id: tmdb,
    md_work_type: isMovie ? "movie" : "tv"
  });
  const kw = String(title || "").trim();
  if (kw) q.set("md_work_title", kw);
  return `${base}/?${q.toString()}`;
}
// 2.4.26（F-S2/F-S9）：转存/下载记录归一化统一入口（原 RecordsCard 与 ShowDetail 各写一份近 90 行）。
// 以 RecordsCard 版为准：预拆 source_cat/sub；ShowDetail 的三个 fallback 参数（title/sid/poster）
// 由 fallbacks 传入，RecordsCard 传 posterByTitle（按剧名查 sid/poster）。只做归一化，不改口径。

// 2.4.88 时间悬浮明细（老板 13:39）：MP-PT 下载提交/下载完成/整理完成/Emby 入库；
// TTD 转存/整理/Emby 入库。未入库显示待入库（失败未入库、洗版换版旧登记显示已在库）；
// 耗时为提交（或转存/整理）到 Emby 入库，未入库为已等待时长。
function fmtFullTime(raw) {
  const txt = String(raw || "").trim();
  if (!txt) return "";
  const m = txt.match(/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?/);
  if (m && !/[+Z]/.test(txt.slice(10))) return `${m[2]}-${m[3]} ${m[4]}:${m[5]}:${m[6] || "00"}`;
  const d = new Date(txt);
  if (Number.isNaN(d.getTime())) return txt;
  const pad = (n) => String(n).padStart(2, "0");
  return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}
function fmtDuration(sec) {
  if (sec === null || sec === undefined || Number.isNaN(sec) || sec < 0) return "";
  const m = Math.floor(sec / 60);
  if (m < 1) return "不到 1 分钟";
  if (m < 60) return `${m} 分钟`;
  const h = Math.floor(m / 60);
  if (h < 24) return m % 60 ? `${h} 小时 ${m % 60} 分钟` : `${h} 小时`;
  const d = Math.floor(h / 24);
  return h % 24 ? `${d} 天 ${h % 24} 小时` : `${d} 天`;
}
function recTimeTip(r) {
  const rows = [];
  // Phase 2C 5 阶段「前世今生」悬浮信息：最初来源 + 当前存储位置 + 全阶段时间戳 + 理由
  if (r.origin_source) {
    const origAt = fmtRecTime(String(r.origin_at_raw || ""), "");
    rows.push({ label: "最初来源", value: origAt && origAt !== "—" ? `${r.origin_source} · ${origAt}` : r.origin_source });
  } else if (r.source) {
    rows.push({ label: "最初来源", value: r.source_sub ? `${r.source_cat || r.source} / ${r.source_sub}` : String(r.source) });
  }
  const stgMap = { LOCAL: "本地盘", CD2_115: "115 网盘挂载", SHARE_STRM: "分享 STRM", STRM_CONFLICT: "实文件 + 分享 STRM（双源并存）" };
  const effStg = inferStageFromRec(r);
  if (effStg && stgMap[effStg]) {
    rows.push({ label: "当前位置", value: stgMap[effStg] });
  }
  const hasPackBreakdown = Array.isArray(r.pack_breakdown) && r.pack_breakdown.length > 0;
  const rawReason = String(r.decision_reason || r.reason || "").trim();
  if (rawReason && !(hasPackBreakdown && rawReason === "源文件已清理")) {
    rows.push({ label: "决策/理由", value: rawReason });
  }
  if (hasPackBreakdown) {
    for (const pb of r.pack_breakdown) {
      if (pb && pb.label && pb.value) rows.push({ label: pb.label, value: pb.value });
    }
  }
  const isPt = r.channel === "pt";
  const failed = !!r.is_failed || (/失败/.test(String(r.status || "")) && !String(r.reason || "").includes("主动删除"));
  let startRaw = "";
  if (isPt) {
    startRaw = r.submit_at || r.at_raw || "";
    if (startRaw) rows.push({ label: "下载提交", value: fmtFullTime(startRaw) });
    if (r.download_done_at) rows.push({ label: "下载完成", value: fmtFullTime(r.download_done_at) });
    else if (!failed && String(r.status || "") === "下载中") rows.push({ label: "下载完成", value: "下载中", tone: "warn" });
    if (r.organize_at) rows.push({ label: failed ? "整理失败" : "整理完成", value: fmtFullTime(r.organize_at) });
    else if (!failed) rows.push({ label: "整理完成", value: "待整理", tone: "warn" });
  } else {
    if (r.transfer_at) rows.push({ label: "转存", value: fmtFullTime(r.transfer_at) });
    if (r.organize_at) rows.push({ label: failed ? "整理失败" : "整理", value: fmtFullTime(r.organize_at) });
    else if (r.transfer_at && !failed) rows.push({ label: "整理", value: "待整理", tone: "warn" });
    startRaw = r.transfer_at || r.organize_at || r.at_raw || "";
  }
  if (r.emby_at) rows.push({ label: "Emby 入库", value: fmtFullTime(r.emby_at) });
  else if (r.emby_preexisting) rows.push({ label: "Emby 入库", value: "已在库（旧版登记）" });
  else rows.push({ label: "Emby 入库", value: failed ? "未入库" : "待入库", tone: "warn" });
  const t0 = parseRecTime(startRaw);
  if (t0) {
    if (r.emby_at) {
      const dur = fmtDuration((parseRecTime(r.emby_at) || 0) - t0);
      if (dur) rows.push({ label: "总耗时", value: dur });
    } else if (!failed && !r.emby_preexisting) {
      const dur = fmtDuration(Date.now() / 1e3 - t0);
      if (dur) rows.push({ label: "已等待", value: dur, tone: "warn" });
    }
  }
  return rows;
}
// 2.5.18（哥哥定）：分享整理来源悬停文案「最初来源：MP-PT/观众 · 12-11 10:14」；
// 无最初来源标注返回空串（不挂 tooltip、不编造）。
function originTip(r) {
  const src = String((r && r.origin_source) || "").trim();
  const prev = String((r && r.prev_origin_source) || "").trim();
  const org = String((r && r.organize_method) || "").trim();
  // 2.6.19 整理方式只作悬停次要信息：来源列只显示最初来源，
  // 悬停补「整理方式：115/分享整理」；无最初来源证据也挂悬停说明。
  if (!src && !prev) return org ? `整理方式：${org}` : "";
  const line = (label, s2, atRaw) => {
    const at = fmtRecTime(String(atRaw || ""), "");
    return at && at !== "—" ? `${label}：${s2} · ${at}` : `${label}：${s2}`;
  };
  const st = String((r && r.status) || "").trim();
  // 2.5.18（哥哥定）：洗版行两段（洗版版本/被洗版版本）、删除行两段
  // （保留版本/删除版本），来源列始终 115/分享整理不变。
  if (st === "洗版入库" || st === "已洗版") {
    const rows = [];
    if (src) rows.push(line("洗版版本", src, r.origin_at_raw));
    if (prev) rows.push(line("被洗版本", prev, r.prev_origin_at_raw));
    if (org) rows.push(`整理方式：${org}`);
    return rows.join("\n");
  }
  if (st === "已删除") {
    const rows = [];
    if (src) rows.push(line("删除版本", src, r.origin_at_raw));
    if (prev) rows.push(line("保留版本", prev, r.prev_origin_at_raw));
    if (org) rows.push(`整理方式：${org}`);
    return rows.join("\n");
  }
  const rows2 = [];
  if (src) rows2.push(line("最初来源", src, r.origin_at_raw));
  if (org) rows2.push(`整理方式：${org}`);
  // 2.6.19 多阶段合并行悬停显示演进链（MP下载→115整理→分享）
  const chain = Array.isArray(r.stage_chain) ? r.stage_chain : [];
  for (const c of chain) {
    if (c && c.stage) rows2.push(line(String(c.stage), String(c.source || ""), c.at_raw));
  }
  return rows2.join("\n");
}
function normalizeRecord(r, channel, fallbacks = {}) {
  const fb = fallbacks || {};
  const ref = fb.posterByTitle ? (fb.posterByTitle.get(String(r.title || fb.title || "")) || {}) : {};
  const t = String(r.title || fb.title || "");
  const atRaw = String(r.at_raw || "");
  const sid = r.sid !== null && r.sid !== undefined ? r.sid : (fb.sid !== null && fb.sid !== undefined ? fb.sid : ref.sid);
  const poster = String(r.poster || fb.poster || ref.poster || "").trim();
  if (channel === "pt") {
    const stText = String(r.status || "已下载");
    const rawSrc = String(r.source || "").trim();
    const src = rawSrc.includes("整理") ? rawSrc : "MP-PT";
    const parts = splitSource(src, r.source_cat, r.source_sub);
    return {
      id: String(r.id || "").trim(),
      title: t,
      sid,
      poster,
      eps: String(r.eps || "—"),
      at: fmtRecTime(atRaw, String(r.at || "")),
      at_raw: atRaw,
      source: src,
      source_cat: parts.cat,
      source_sub: parts.sub,
      downloader: String(r.downloader || ""),
      resolution: String(r.resolution || ""),
      quality: String(r.quality || ""),
      size: String(r.size || ""),
      torrent_name: String(r.torrent_name || ""),
      points: null,
      submit_at: String(r.submit_at || ""),
      download_done_at: String(r.download_done_at || ""),
      organize_at: String(r.organize_at || ""),
      emby_at: String(r.emby_at || ""),
      emby_preexisting: !!r.emby_preexisting,
      status: stText,
      status_dim: !!r.status_dim,
      storage_stage: String(r.storage_stage || "").trim(),
      decision_reason: String(r.decision_reason || "").trim(),
      origin_source: String(r.origin_source || "").trim(),
      organize_method: String(r.organize_method || "").trim(),
      stage_chain: Array.isArray(r.stage_chain) ? r.stage_chain : [],
      stage_hidden_default: !!r.stage_hidden_default,
      final_status: String(r.final_status || "").trim(),
      final_storage_stage: String(r.final_storage_stage || "").trim(),
      origin_at_raw: String(r.origin_at_raw || ""),
      warn: String(r.warn || "").trim(),
      is_failed: isRecFailedCommon(r, stText),
      error_msg: String(r.error_msg || "").trim(),
      reason: String(r.reason || "").trim(),
      channel: "pt"
    };
  }
  const stText = String(r.status || "已转存");
  const src = String(r.source || "主动订阅");
  const parts = splitSource(src, r.source_cat, r.source_sub);
  return {
    id: String(r.id || "").trim(),
    title: t,
    sid,
    poster,
    eps: String(r.eps || "—"),
    at: fmtRecTime(atRaw, String(r.at || "")),
    at_raw: atRaw,
    source: src,
    source_cat: parts.cat,
    source_sub: parts.sub,
    // 2.5.18：分享整理最初来源（后端标注），来源列仍写 115/分享整理，
    // 悬停来源字体 tooltip 显示最初来源与时间。
    origin_source: String(r.origin_source || "").trim(),
      organize_method: String(r.organize_method || "").trim(),
      stage_chain: Array.isArray(r.stage_chain) ? r.stage_chain : [],
      stage_hidden_default: !!r.stage_hidden_default,
      final_status: String(r.final_status || "").trim(),
      final_storage_stage: String(r.final_storage_stage || "").trim(),
    origin_at_raw: String(r.origin_at_raw || ""),
    prev_origin_source: String(r.prev_origin_source || "").trim(),
    prev_origin_at_raw: String(r.prev_origin_at_raw || ""),
    resolution: String(r.resolution || ""),
    quality: String(r.quality || ""),
    size: String(r.size || ""),
    // 2.4.40：云盘记录保留自己的文件名/资源名，剧名悬浮与 MP-PT 同口径
    // （完整名称优先）；旧版归一化把该字段丢掉，悬浮只剩体积。
    torrent_name: String(r.torrent_name || "").trim(),
    points: r.points,
    transfer_at: String(r.transfer_at || ""),
    organize_at: String(r.organize_at || ""),
    emby_at: String(r.emby_at || ""),
    emby_preexisting: !!r.emby_preexisting,
    is_unlocked: !!r.is_unlocked,
    status: stText,
    status_dim: !!r.status_dim,
    storage_stage: String(r.storage_stage || "").trim(),
    decision_reason: String(r.decision_reason || "").trim(),
    warn: String(r.warn || "").trim(),
    is_failed: isRecFailedCommon(r, stText),
    error_msg: String(r.error_msg || "").trim(),
    reason: String(r.reason || "").trim(),
    channel: "cloud"
  };
}
const posterStateMap = { R: "在追(R)", S: "已暂停(S)", P: "待入库(P)", N: "初始化(N)" };
// 2.4.26（F-S4）：海报右上角角标统一入口（原 PosterWall 与 ShowDetail 各写一份，且“已暂停”文字色
// 一处 '#e2e8f0'、一处 'var(--mpt-text-2)'；统一用 PosterWall 的 '#e2e8f0'，深色徽标底上两主题都可读）。
// 自然周徽标（catText）只在墙上有，不在这里；返回 [文案，背景，文字色] 或 null（无角标）。
// 2.5.4（老板 2026-12-14 09:50）海报墙专用口径（posterWall=true，详情页不传、保持原样）：
// 只有今日新播集本身还没入库（todayMissN>0）才显示文字「缺 N 集」（N=今日播出未入库集数）；
// 其他缺集不再显示文字，由 PosterWall 在右上角叠黄色小点。已完结但缺集时状态角标照常
// 显示「已完结」再叠黄点；暂停/待定/未开始同理（黄点在 PosterWall 叠加）。
function posterTopBadge({ state = "", isMovie = false, missN = 0, unairedN = 0, posterWall = false, todayMissN = 0 } = {}) {
  const s = String(state || "");
  if (s === "S") return ["已暂停", "rgba(51, 65, 85, 0.86)", "#e2e8f0"];
  if (s === "P") return ["待定", "rgba(58, 110, 165, 0.78)", "#dbeafe"];
  if (s === "N") return ["未开始", "rgba(71, 85, 105, 0.75)", "#cbd5e1"];
  if (isMovie) return null;
  if (posterWall) {
    if (Number(todayMissN) > 0) return [`缺 ${Number(todayMissN)} 集`, "rgba(217, 119, 6, 0.90)", "#fffbeb"];
    if (Number(unairedN) > 0) return null;
    return ["已完结", "rgba(71, 85, 105, 0.86)", "#e2e8f0"];
  }
  if (Number(missN) > 0) return [`缺 ${Number(missN)} 集`, "rgba(217, 119, 6, 0.90)", "#fffbeb"];
  if (Number(unairedN) > 0) return null;
  return ["已完结", "rgba(71, 85, 105, 0.86)", "#e2e8f0"];
}

export { SEL_ON_STYLE, fmtEpRanges, mergeRanges, countEps, shortEps, shortReason, parseRecTime, groupPackRecords, movieSets, weekdayZh, weekOffset, todayCst, cstDateOffset, qualityWithTags, computeQualPts, stripWebDl, qualAndTip, sourceColors, latestAirDate, nextAirDate, normStatusText, statusBadgeStyle, splitSource, normRecEps, epsTitleWithCount, fmtRecTime, fmtCstDate, fmtCstHm, mpSearchUrl, ttdSearchUrl, rewriteInnerHost, normalizeRecord, originTip, recTimeTip, posterStateMap, posterTopBadge };
