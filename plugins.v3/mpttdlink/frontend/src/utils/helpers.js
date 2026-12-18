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
function groupPackRecords(items) {
  const grouped = [];
  for (const it of items) {
    if (!it || typeof it !== "object") continue;
    const key = [
      String(it.title ?? ""),
      String(it.source ?? ""),
      String(it.status ?? ""),
      String(it.reason ?? ""),
      String(it.resolution ?? ""),
      String(it.quality ?? "")
    ];
    const ts = parseRecTime(it.at_raw ?? it.at);
    const last = grouped[grouped.length - 1];
    if (last && JSON.stringify(last.key) === JSON.stringify(key)) {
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
      grouped.push({ key, items: [it], ts });
    } else {
      grouped.push({ key, items: [it], ts });
    }
  }
  const out = [];
  for (const g of grouped) {
    if (g.items.length === 1) {
      out.push(g.items[0]);
      continue;
    }
    const base = { ...g.items[0] };
    const epsBySeason = {};
    let ok = true;
    for (const it of g.items) {
      const m = String(it.eps ?? "").trim().match(/^S(\d{1,2})E(\d{1,4})(?:-E(\d{1,4}))?$/i);
      if (!m) {
        ok = false;
        break;
      }
      const s = Number(m[1]);
      const a = Number(m[2]);
      const b = m[3] ? Number(m[3]) : a;
      const arr = epsBySeason[s] = epsBySeason[s] || [];
      for (let e = a; e <= b; e++) arr.push(e);
    }
    if (ok && Object.keys(epsBySeason).length) {
      base.eps = fmtEpisodeList(epsBySeason);
    } else if (new Set(g.items.map((it) => String(it.eps ?? ""))).size === 1) {
      base.eps = String(g.items[0].eps ?? "");
    } else {
      base.eps = g.items.map((it) => String(it.eps ?? "")).join("、");
    }
    base.group_n = g.items.length;
    // 2.4.40：分组代表行悬浮用本组自己的文件名/资源名；首条为空时取组内
    // 第一个非空值，绝不借用其他剧的记录。
    if (!String(base.torrent_name || '').trim()) {
      const named = g.items.find((it) => String(it.torrent_name || '').trim());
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
  // 2.4.42：下载失败（中途主动删除，多为不想要的）不算失败——不进失败
  // 计数、不标红、不被顶到最新记录（用户 2026-12-12 15:51 定）。
  if (String(stText || "").trim() === "下载失败") return false;
  if (r && r.is_failed) return true;
  return ["失败", "异常", "错误"].some((k) => String(stText || "").includes(k));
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
  const q = [r.resolution, r.quality].filter(Boolean).join(" ").trim();
  const tags = bitrateTags(r).filter((tag) => {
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
function normStatusText(statusText) {
  const s = String(statusText ?? "").trim();
  // 2.4.35：后端 unrecognized 显示中文“未识别”（用户 2026-12-12 指示）；颜色仍走默认 muted。
  if (s.toLowerCase() === "unrecognized") return "未识别";
  // 2.5.18（哥哥定）：洗版行状态显示「已洗版」紫色（后端内部状态仍
  // 洗版入库，计数/筛选口径不变，只改显示文案）。
  if (s === "洗版入库") return "已洗版";
  return s === "已整理" ? "已入库" : s || "—";
}
function statusBadgeStyle(statusText, isFailed = false) {
  const st = normStatusText(statusText);
  // 2.4.42：下载失败（主动删除）暗色低调，用现有次要色、不走红色警告色；
  // 下载中/已下载同为中间态次要色（与旧版已下载默认色一致）。卡片与表格
  // 共用本函数，两处一致。须排在“失败”红字判定之前。
  if (st === "下载失败" || st === "下载中" || st === "已下载") return ["var(--mpt-text-3)", false];
  if (isFailed || ["失败", "异常", "错误"].some((k) => st.includes(k))) return ["var(--mpt-red)", true];
  if (st === "已入库") return ["var(--mpt-green)", true];
  // 2.4.32：最新入库用入库绿；洗版入库与已洗版都用洗版紫。
  if (st === "最新入库") return ["var(--mpt-green)", true];
  if (st === "洗版入库") return ["var(--mpt-purple)", true];
  if (st === "已洗版") return ["var(--mpt-purple)", true];
  if (st === "已转存") return ["var(--mpt-blue)", false];
  if (st === "已删除") return ["var(--mpt-gold)", false];
  return ["var(--mpt-text-3)", false];
}
function splitSource(source, sourceCat, sourceSub) {
  const cat = String(sourceCat ?? "").trim();
  const sub = String(sourceSub ?? "").trim();
  if (cat) return { cat, sub };
  const src = String(source ?? "").trim();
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
  if (raw === "整片/整季" || raw === "整片/分享") {
    const rsid = String(rec.sid ?? "");
    const rtitle = String(rec.title ?? "").trim();
    if (rsid && movieSids.has(rsid) || rtitle && movieTitles.has(rtitle)) return "电影";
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
  const isPt = r.channel === "pt";
  const failed = !!r.is_failed || /失败/.test(String(r.status || ""));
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
  if (!src && !prev) return "";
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
    return rows.join("\n");
  }
  if (st === "已删除") {
    const rows = [];
    if (src) rows.push(line("删除版本", src, r.origin_at_raw));
    if (prev) rows.push(line("保留版本", prev, r.prev_origin_at_raw));
    return rows.join("\n");
  }
  return src ? line("最初来源", src, r.origin_at_raw) : "";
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
      warn: String(r.warn || "").trim(),
      is_failed: isRecFailedCommon(r, stText),
      error_msg: String(r.error_msg || "").trim(),
      reason: String(r.reason || "").trim(),
      channel: "pt"
    };
  }
  const stText = String(r.status || "已转存");
  const src = String(r.source || "主动订阅（Re0）");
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
    warn: String(r.warn || "").trim(),
    is_failed: isRecFailedCommon(r, stText),
    error_msg: String(r.error_msg || "").trim(),
    reason: String(r.reason || "").trim(),
    channel: "cloud"
  };
}
const posterStateMap = { R: "进行中", S: "已暂停", P: "待定", N: "未开始" };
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
