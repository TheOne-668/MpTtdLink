import { importShared } from './__federation_fn_import-JrT3xvdd.js';

// API 层 —— 反推自备份 v252（AppPage.vue_vue_type_style_index_0_lang-v252.js:3-52）。
// 行为与备份一致：createApi(client, pluginId)，base 为 `plugin/${pluginId}`。
// client 由联邦宿主注入（MoviePilot 的 axios 实例）；本文件不引入任何 HTTP 库。
function unwrap(raw) {
  const r = raw;
  if (r && typeof r.success === "boolean") {
    return r;
  }
  if (r && r.data && typeof r.data.success === "boolean") {
    return r.data;
  }
  return { success: false, message: "响应格式异常", data: void 0 };
}
function createApi(client, pluginId) {
  const base = `plugin/${pluginId}`;
  // 默认 60 秒超时；快照构建后端实测 90–190 秒，调用方须传更长的 timeoutMs。
  const DEFAULT_TIMEOUT_MS = 60000;
  function withTimeout(promise, ms) {
    let timer = null;
    const timeout = new Promise((_, reject) => {
      timer = setTimeout(() => reject(new Error("请求超时，请重试")), ms);
    });
    return Promise.race([promise, timeout]).finally(() => {
      if (timer) clearTimeout(timer);
    });
  }
  async function call(method, path, body, opts, retried) {
    const timeoutMs = Number(opts && opts.timeoutMs) || DEFAULT_TIMEOUT_MS;
    let raw;
    try {
      raw = method === "get" ? await withTimeout(client.get(`${base}${path}`), timeoutMs) : await withTimeout(client.post(`${base}${path}`, body ?? {}), timeoutMs);
    } catch (e) {
      // 只对幂等 GET 重试一次；/snapshot 触发后端全量构建，重试会重复建快照，故不重试。
      const status = Number(e && e.response && e.response.status) || 0;
      if (method === "get" && !retried && path !== "/snapshot" && (!status || status >= 500)) {
        return call(method, path, body, opts, true);
      }
      const detail = e && e.response && e.response.data && (e.response.data.message || e.response.data.detail);
      throw detail ? new Error(String(detail)) : e;
    }
    const env = unwrap(raw);
    if (!env.success) {
      throw new Error(env.message || "操作失败");
    }
    return env.data;
  }
  return {
    get: (path, opts) => call("get", path, void 0, opts),
    post: (path, body, opts) => call("post", path, body, opts)
  };
}

// 共享纯函数 —— 最初反推自备份 v252，此后多版在此演进（2.4.21–2.4.38）。
// 原名保留；各组件 import 后使用。
const SEL_ON_STYLE = { "border": "1px solid rgba(var(--v-theme-primary), 0.85)", "font-weight": "700" };

// 连续数字合并成区间（输入须已排序；输出 [[start, end], ...]）。
// 不排序、不去重，各调用方保留自己的归一化逻辑。
function mergeRanges(nums) {
  const ranges = [];
  if (!nums.length) return ranges
  let start = nums[0];
  let prev = nums[0];
  for (const n of nums.slice(1)) {
    if (n === prev + 1) prev = n;
    else {
      ranges.push([start, prev]);
      start = prev = n;
    }
  }
  ranges.push([start, prev]);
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
  const list = (shows || []).filter((s) => s.kind === 'movie');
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

const _export_sfc = (sfc, props) => {
  const target = sfc.__vccOpts || sfc;
  for (const [key, val] of props) {
    target[key] = val;
  }
  return target;
};

const {toDisplayString:_toDisplayString$7,createElementVNode:_createElementVNode$7,createTextVNode:_createTextVNode$7,resolveComponent:_resolveComponent$7,withCtx:_withCtx$7,openBlock:_openBlock$9,createBlock:_createBlock$8,createCommentVNode:_createCommentVNode$7,normalizeStyle:_normalizeStyle$6,createElementBlock:_createElementBlock$7,renderList:_renderList$6,Fragment:_Fragment$6,normalizeClass:_normalizeClass$6} = await importShared('vue');


const _hoisted_1$7 = { class: "d-flex align-center justify-space-between ga-1" };
const _hoisted_2$7 = {
  class: "text-caption",
  style: {"color":"var(--mpt-text-3)","font-weight":"500"}
};
const _hoisted_3$7 = { class: "mt-1" };
const _hoisted_4$7 = { style: {"margin-top":"auto","padding-top":"8px"} };
const _hoisted_5$7 = {
  key: 0,
  class: "kpi-bar mb-2"
};
const _hoisted_6$7 = {
  class: "text-caption",
  style: {"line-height":"1.45","color":"var(--mpt-text-3)"}
};

const {computed: computed$6} = await importShared('vue');



const _sfc_main$a = {
  __name: 'KpiBox',
  props: {
  label: {},
  value: {},
  sub: {},
  accent: {},
  valColor: {},
  pct: {},
  muted: { type: Boolean },
  badge: {}
},
  setup(__props) {

const props = __props;

const valueParts = computed$6(() => {
  const parts = String(props.value || '').match(/[0-9][0-9./%]*|[^\d\s]+|\s+/g) || [String(props.value || '')];
  return parts.map((part) => ({
    text: part,
    isNum: !/^\s+$/.test(part) && /^[0-9][0-9./%]*$/.test(part)
  }))
});

return (_ctx, _cache) => {
  const _component_v_chip = _resolveComponent$7("v-chip");

  return (_openBlock$9(), _createElementBlock$7("div", {
    class: _normalizeClass$6(['kpi-box', { 'kpi-box-muted': __props.muted }])
  }, [
    _createElementVNode$7("div", _hoisted_1$7, [
      _createElementVNode$7("div", _hoisted_2$7, _toDisplayString$7(__props.label), 1),
      (__props.badge)
        ? (_openBlock$9(), _createBlock$8(_component_v_chip, {
            key: 0,
            size: "x-small",
            variant: "outlined"
          }, {
            default: _withCtx$7(() => [
              _createTextVNode$7(_toDisplayString$7(__props.badge), 1)
            ]),
            _: 1
          }))
        : (_openBlock$9(), _createElementBlock$7("span", {
            key: 1,
            class: "kpi-dot",
            style: _normalizeStyle$6({ background: __props.accent })
          }, null, 4))
    ]),
    _createElementVNode$7("div", _hoisted_3$7, [
      (_openBlock$9(true), _createElementBlock$7(_Fragment$6, null, _renderList$6(valueParts.value, (part, i) => {
        return (_openBlock$9(), _createElementBlock$7("span", {
          key: i,
          class: _normalizeClass$6(part.isNum ? 'kpi-num font-weight-bold text-no-wrap' : ''),
          style: _normalizeStyle$6(part.isNum ? (__props.muted ? 'opacity: 0.78;' : `color: ${__props.valColor || 'var(--mpt-text-1)'};`) : 'font-size: 12px; opacity: 0.85; color: var(--mpt-text-1);')
        }, _toDisplayString$7(part.text), 7))
      }), 128))
    ]),
    _createElementVNode$7("div", _hoisted_4$7, [
      (__props.pct !== null && __props.pct !== undefined)
        ? (_openBlock$9(), _createElementBlock$7("div", _hoisted_5$7, [
            _createElementVNode$7("div", {
              class: "kpi-bar-fill",
              style: _normalizeStyle$6({ width: `${__props.pct}%`, background: __props.accent || (Number(__props.pct) >= 100 ? 'var(--mpt-green)' : 'rgb(var(--v-theme-primary))') })
            }, null, 4)
          ]))
        : _createCommentVNode$7("", true),
      _createElementVNode$7("div", _hoisted_6$7, _toDisplayString$7(__props.sub), 1)
    ])
  ], 2))
}
}

};
const KpiBox = /*#__PURE__*/_export_sfc(_sfc_main$a, [['__scopeId',"data-v-86a4241b"]]);

const {toDisplayString:_toDisplayString$6,createTextVNode:_createTextVNode$6,resolveComponent:_resolveComponent$6,withCtx:_withCtx$6,createVNode:_createVNode$6,createElementVNode:_createElementVNode$6,normalizeStyle:_normalizeStyle$5,openBlock:_openBlock$8,createElementBlock:_createElementBlock$6,createCommentVNode:_createCommentVNode$6} = await importShared('vue');


const _hoisted_1$6 = { class: "status-tile" };
const _hoisted_2$6 = { class: "d-flex align-center justify-space-between ga-1" };
const _hoisted_3$6 = { class: "d-flex align-center ga-1" };
const _hoisted_4$6 = { style: {"font-size":"12px","color":"var(--mpt-text-3)","font-weight":"500"} };
const _hoisted_5$6 = ["title"];
const _hoisted_6$6 = ["title"];
const _hoisted_7$6 = ["innerHTML"];
const _hoisted_8$6 = { key: 1 };


const _sfc_main$9 = {
  __name: 'StatusTile',
  props: {
  icon: {},
  label: {},
  value: {},
  sub: {},
  accent: {},
  subTitle: {},
  valColor: {},
  subHtml: {}
},
  setup(__props) {



return (_ctx, _cache) => {
  const _component_v_icon = _resolveComponent$6("v-icon");

  return (_openBlock$8(), _createElementBlock$6("div", _hoisted_1$6, [
    _createElementVNode$6("div", _hoisted_2$6, [
      _createElementVNode$6("div", _hoisted_3$6, [
        _createVNode$6(_component_v_icon, {
          size: "15",
          style: {"color":"var(--mpt-text-3)"}
        }, {
          default: _withCtx$6(() => [
            _createTextVNode$6(_toDisplayString$6(__props.icon), 1)
          ]),
          _: 1
        }),
        _createElementVNode$6("span", _hoisted_4$6, _toDisplayString$6(__props.label), 1)
      ]),
      _createElementVNode$6("span", {
        class: "status-dot",
        style: _normalizeStyle$5({ background: __props.accent })
      }, null, 4)
    ]),
    _createElementVNode$6("div", {
      title: __props.value,
      style: _normalizeStyle$5(`font-size: 20px; font-weight: 700; color: ${__props.valColor}; margin-top: 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-variant-numeric: tabular-nums;`)
    }, _toDisplayString$6(__props.value), 13, _hoisted_5$6),
    _createElementVNode$6("div", {
      title: __props.subTitle || __props.sub,
      class: "text-caption mt-1",
      style: {"color":"var(--mpt-text-3)","white-space":"nowrap","overflow":"hidden","text-overflow":"ellipsis"}
    }, [
      (__props.subHtml)
        ? (_openBlock$8(), _createElementBlock$6("span", {
            key: 0,
            innerHTML: __props.subHtml
          }, null, 8, _hoisted_7$6))
        : (_openBlock$8(), _createElementBlock$6("span", _hoisted_8$6, _toDisplayString$6(__props.sub), 1))
    ], 8, _hoisted_6$6)
  ]))
}
}

};
const StatusTile = /*#__PURE__*/_export_sfc(_sfc_main$9, [['__scopeId',"data-v-de397f8c"]]);

const {createTextVNode:_createTextVNode$5,resolveComponent:_resolveComponent$5,withCtx:_withCtx$5,createVNode:_createVNode$5,createElementVNode:_createElementVNode$5,renderList:_renderList$5,Fragment:_Fragment$5,openBlock:_openBlock$7,createElementBlock:_createElementBlock$5,toDisplayString:_toDisplayString$5,normalizeClass:_normalizeClass$5,vModelText:_vModelText,withDirectives:_withDirectives,createCommentVNode:_createCommentVNode$5,normalizeStyle:_normalizeStyle$4,unref:_unref$3,createBlock:_createBlock$7} = await importShared('vue');


const _hoisted_1$5 = { class: "poster-toolbar" };
const _hoisted_2$5 = {
  class: "poster-filters",
  role: "group",
  "aria-label": "订阅筛选"
};
const _hoisted_3$5 = ["aria-pressed", "onClick"];
const _hoisted_4$5 = { class: "poster-filter-count" };
const _hoisted_5$5 = { class: "poster-search" };
const _hoisted_6$5 = {
  key: 0,
  class: "poster-stats"
};
const _hoisted_7$5 = { class: "stat-today" };
const _hoisted_8$5 = { class: "stat-miss" };
const _hoisted_9$5 = { class: "poster-group-head" };
const _hoisted_10$5 = { class: "poster-group-title" };
const _hoisted_11$4 = { class: "poster-group-count" };
const _hoisted_12$4 = { class: "poster-group-note" };
const _hoisted_13$4 = { class: "poster-grid" };
const _hoisted_14$4 = {
  key: 2,
  class: "text-center text-medium-emphasis py-6"
};
const _hoisted_15$4 = {
  key: 3,
  class: "text-center text-medium-emphasis py-6"
};
const _hoisted_16$4 = {
  class: "fold-summary",
  style: {"font-size":"13.5px","color":"var(--mpt-text-2c)"}
};
const _hoisted_17$4 = { style: {"width":"100%","overflow":"auto","border-top":"1px solid rgba(128,128,128,0.14)"} };
const _hoisted_18$4 = {
  class: "font-weight-medium text-no-wrap",
  style: {"width":"26%","padding":"0 12px","overflow":"hidden","text-overflow":"ellipsis"}
};
const _hoisted_19$4 = {
  class: "text-center text-no-wrap",
  style: {"width":"12%","padding":"0 12px"}
};
const _hoisted_20$4 = {
  class: "text-center text-no-wrap",
  style: {"width":"12%","padding":"0 12px"}
};
const _hoisted_21$4 = {
  class: "text-start text-medium-emphasis",
  style: {"width":"34%","padding":"0 12px"}
};
const _hoisted_22$4 = {
  class: "text-center text-no-wrap",
  style: {"width":"16%","padding":"0 12px"}
};
const _hoisted_23$4 = {
  key: 2,
  class: "text-medium-emphasis"
};

const {computed: computed$5,defineComponent: defineComponent$3,h: h$3,ref: ref$7} = await importShared('vue');


const _sfc_main$8 = {
  __name: 'PosterWall',
  props: {
  snapshot: {},
  api: {},
  onShow: { type: Function },
  onNotice: { type: Function },
  onRefresh: { type: Function }
},
  setup(__props) {

const props = __props;

const stateMap = posterStateMap;
const query = ref$7('');
const filter = ref$7('all');

function isTodayShow(s, today) {
  return String(s.kind || '') !== 'movie' && String(s.state || 'R') === 'R' &&
    (latestAirDate(s)[1] === today || nextAirDate(s)[1] === today)
}
// 2.4.99 已完结口径：与分组「暂停·完结」里的已完结追齐一致——剧集、
// 非暂停/待定/未开始、无缺集、无待播、无下集、已播大于 0（同右上
// 已完结角标与下方已完结行判定）；电影/已暂停/缺集未补齐不算。
function isFinishedShow(s) {
  const st = String(s.state || 'R');
  return String(s.kind || '') !== 'movie' && st !== 'S' && st !== 'P' && st !== 'N' &&
    Number(s.missing_eps || 0) === 0 && Number(s.unaired_eps || 0) === 0 &&
    Number(s.max_aired || 0) > 0 && Number(nextAirDate(s)[0] || 0) === 0
}
// 2.4.93 分组口径（见文件头）：四组互斥、全覆盖，不漏任何一部。
function groupKeyOf(s, today) {
  const st = String(s.state || 'R');
  if (isTodayShow(s, today)) return 'today'
  const isMovie = String(s.kind || '') === 'movie';
  const missN = Number(s.missing_eps || 0);
  const unairedN = Number(s.unaired_eps || 0);
  const nextEp = Number(nextAirDate(s)[0] || 0);
  if (!isMovie && st === 'R' && (unairedN > 0 || nextEp > 0)) return 'week'
  if (!isMovie && missN > 0) return 'missing'
  return 'paused'
}

const posterShows = computed$5(() => {
  const today = todayCst();
  // 排序保持定稿：① 今日播出排最前面；② 同组内按下一集播出日期升序（无下集/无日期排最后）。
  const nextD = (s) => String(nextAirDate(s)[1] || '').trim() || '9999-99-99';
  return [...props.snapshot.shows || []].sort((a, b) => {
    const aToday = isTodayShow(a, today) ? 0 : 1;
    const bToday = isTodayShow(b, today) ? 0 : 1;
    if (aToday !== bToday) return aToday - bToday
    const da = nextD(a);
    const db = nextD(b);
    if (da !== db) return da < db ? -1 : 1
    return 0
  })
});
const unlinked = computed$5(() => props.snapshot.unlinked || []);
const wallMiss = computed$5(() => posterShows.value.reduce((s, b) => s + Number(b.missing_eps || 0), 0));
const todayCount = computed$5(() => {
  const today = todayCst();
  return posterShows.value.filter((s) => groupKeyOf(s, today) === 'today').length
});
// 本周待播集数：集号大于最新已播、播出日在今天至本周日（自然周，周一起）之间的集数。
const weekPendingEps = computed$5(() => {
  const today = todayCst();
  const m = today.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return 0
  const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  const sunday = new Date(d);
  sunday.setDate(d.getDate() + (7 - ((d.getDay() + 6) % 7) - 1));
  const pad = (n) => String(n).padStart(2, '0');
  const sundayStr = `${sunday.getFullYear()}-${pad(sunday.getMonth() + 1)}-${pad(sunday.getDate())}`;
  let n = 0;
  for (const s of posterShows.value) {
    if (String(s.kind || '') === 'movie') continue
    const maxAired = Number(s.max_aired || 0);
    for (const [ep, date] of Object.entries(s.air_dates || {})) {
      const ds = String(date || '').trim();
      if (Number(ep) > maxAired && ds >= today && ds <= sundayStr) n += 1;
    }
  }
  return n
});
const filterDefs = computed$5(() => {
  const today = todayCst();
  const all = posterShows.value;
  return [
    { key: 'all', label: '全部', count: all.length },
    { key: 'today', label: '今日', count: all.filter((s) => groupKeyOf(s, today) === 'today').length },
    { key: 'missing', label: '缺集', count: all.filter((s) => Number(s.missing_eps || 0) > 0).length },
    { key: 'movie', label: '电影', count: all.filter((s) => String(s.kind || '') === 'movie').length },
    { key: 'tv', label: '剧集', count: all.filter((s) => String(s.kind || '') !== 'movie').length },
    { key: 'paused', label: '暂停', count: all.filter((s) => String(s.state || '') === 'S').length },
    { key: 'finished', label: '已完结', count: all.filter((s) => isFinishedShow(s)).length }
  ]
});
const filteredShows = computed$5(() => {
  const today = todayCst();
  const q = query.value.toLowerCase();
  return posterShows.value.filter((s) => {
    if (q && !String(s.title || '').toLowerCase().includes(q)) return false
    switch (filter.value) {
      case 'today': return groupKeyOf(s, today) === 'today'
      case 'missing': return Number(s.missing_eps || 0) > 0
      case 'movie': return String(s.kind || '') === 'movie'
      case 'tv': return String(s.kind || '') !== 'movie'
      case 'paused': return String(s.state || '') === 'S'
      case 'finished': return isFinishedShow(s)
      default: return true
    }
  })
});
const groups = computed$5(() => {
  const today = todayCst();
  const defs = [
    { key: 'today', title: '今日更新', color: '#38bdf8', note: '' },
    { key: 'week', title: '本周更新', color: '#a78bfa', note: '按下一集播出日排' },
    { key: 'missing', title: '已播缺集', color: '#fb923c', note: '播完还没补齐' },
    { key: 'paused', title: '暂停 · 完结', color: '#94a3b8', note: '' } // 2.4.96（老板 01:12）：删分组头标注文案，降饱和效果本身保留
  ];
  return defs
    .map((d) => ({ ...d, items: filteredShows.value.filter((s) => groupKeyOf(s, today) === d.key) }))
    .filter((g) => g.items.length)
    .map((g) => (g.key === 'today' ? { ...g, note: `今天追这 ${g.items.length} 部` } : g))
});
const posterBusy = ref$7({});
const unlinkedOpen = ref$7(false);
function onUnlinkedToggle(e) {
  unlinkedOpen.value = e.target.open;
}
async function onSearch(sid) {
  if (posterBusy.value[sid]) return
  posterBusy.value[sid] = true;
  try {
    const r = await props.api.post('/search_missing', {
      subscribe_id: sid
    });
    props.onNotice(`已开始一次性搜索（订阅 ${r.subscribe_id}），完成后发通知`, true);
  } catch (e) {
    props.onNotice(e instanceof Error ? e.message : '搜索失败', false);
  } finally {
    posterBusy.value[sid] = false;
  }
}
async function onLink(sid) {
  if (posterBusy.value[sid]) return
  posterBusy.value[sid] = true;
  try {
    await props.api.post('/link_disabled', { subscribe_id: sid });
    props.onNotice(`订阅 ${sid} 已联动（启用），正在刷新快照`, true);
    props.onRefresh();
  } catch (e) {
    props.onNotice(e instanceof Error ? e.message : '联动失败', false);
  } finally {
    posterBusy.value[sid] = false;
  }
}

const PosterItem = defineComponent$3({
  props: {
    show: { type: Object, required: true },
    onShow: { type: Function, required: true }
  },
  setup(props2) {
    return () => {
      const b = props2.show;
      const haveN = Number(b.have_eps || 0);
      const rangeN = Number(b.range_eps || 0);
      const missN = Number(b.missing_eps || 0);
      const unairedN = Number(b.unaired_eps || 0);
      const title = String(b.title || '');
      const poster = String(b.poster || '').trim();
      const sid = b.sid;
      const [nextEp, nextAirD] = nextAirDate(b);
      const [latestEp, latestAirD] = latestAirDate(b);
      const today = todayCst();
      const isMovie = String(b.kind || '') === 'movie';
      const movieUnobtained = isMovie && !b.movie_obtained;
      const st = String(b.state || 'R');
      const isPaused = st === 'S';
      const isToday = !isMovie && st === 'R' && (latestAirD === today || nextAirD === today);
      const seasonN = Number(b.season || 1);
      const multiSeason = Number(b.seasons_total || 0) > 1;
      const seasonPrefix = multiSeason ? `S${String(seasonN).padStart(2, '0')}` : '';
      const airDates = b.air_dates || {};
      if (nextEp > 0 && nextAirD) {
        let e = nextEp + 1;
        while (String(airDates[String(e)] || '').trim() === nextAirD) {
          e += 1;
        }
      }
      const whenText = (dateStr) => {
        if (!dateStr) return '待定'
        if (dateStr === today) return '今天'
        const off = weekOffset(dateStr, today);
        if (off === 0) return weekdayZh(dateStr)
        if (off === 1) return '下' + weekdayZh(dateStr)
        return dateStr.length >= 10 ? dateStr.slice(5) : dateStr
      };
      const badges = [];
      const wOff = nextEp > 0 && nextAirD ? weekOffset(nextAirD, today) : null;
      let nextWeekday = '';
      if (wOff === 0) nextWeekday = weekdayZh(nextAirD);
      else if (wOff === 1) nextWeekday = '下' + weekdayZh(nextAirD);
      if (isMovie) {
        badges.push(h$3('div', { class: 'poster-badge-movie' }, '电影'));
      } else if (isToday) {
        badges.push(h$3('div', { class: 'poster-badge-today' }, '今日'));
      } else if (nextWeekday) {
        badges.push(
          h$3(
            'div',
            {
              style: 'position: absolute; top: 6px; left: 6px; padding: 2px 7px; border-radius: 999px; font-size: 11px; font-weight: 600; line-height: 1.35; background: rgba(37, 99, 235, 0.88); backdrop-filter: blur(6px); color: #eff6ff; z-index: 3; pointer-events: none;'
            },
            nextWeekday
          )
        );
      }
      // 2.5.4（老板 2026-12-14 09:50）：今日新播集还没入库才显示文字「缺 N 集」
      // （N=今日播出且不在 have_list 的集数）；其他情况当前季有缺集只在右上角
      // 叠黄色小点（有状态角标叠在其右上角、无则单独在右上角）。电影不加。
      const haveSet = new Set((b.have_list || []).map((x) => Number(x)));
      const todayMissN = isMovie ? 0 : Object.entries(airDates).filter(
        ([ep, date]) => String(date || '').trim().slice(0, 10) === today && !haveSet.has(Number(ep))
      ).length;
      const showTodayMissText = !isMovie && st !== 'S' && st !== 'P' && st !== 'N' && todayMissN > 0;
      const topR = posterTopBadge({ state: st, isMovie, missN, unairedN, posterWall: true, todayMissN: showTodayMissText ? todayMissN : 0 });
      if (topR) {
        badges.push(
          h$3(
            'div',
            {
              style: `position: absolute; top: 6px; right: 6px; padding: 2px 7px; border-radius: 999px; font-size: 11px; font-weight: 600; line-height: 1.35; background: ${topR[1]}; backdrop-filter: blur(6px); color: ${topR[2]}; z-index: 3; pointer-events: none;`
            },
            topR[0]
          )
        );
      }
      if (!isMovie && missN > 0 && !showTodayMissText) {
        badges.push(
          h$3('div', {
            class: 'poster-badge-miss-dot',
            title: `缺 ${missN} 集`,
            style: `position: absolute; top: ${topR ? 1 : 6}px; right: ${topR ? 1 : 6}px; width: 10px; height: 10px; border-radius: 50%; background: #facc15; border: 1.5px solid rgba(15, 23, 42, 0.85); box-shadow: 0 1px 4px rgba(0, 0, 0, 0.45); z-index: 4; pointer-events: none;`
          })
        );
      }
      if (movieUnobtained) {
        badges.push(h$3('div', { class: 'poster-badge-unobtained', title: '尚未入库' }, '未入库'));
      }
      const haveNums = (b.have_list || []).map((x) => Number(x)).filter((n) => Number.isFinite(n));
      const maxHave = haveNums.length ? Math.max(...haveNums) : 0;
      const totalN = Number(b.total || 0);
      const maxAired = Number(b.max_aired || 0) || totalN;
      if (!isMovie && maxHave > 0) {
        badges.push(
          h$3(
            'div',
            {
              title: `媒体库最新一集：${seasonPrefix}E${maxHave}`,
              style: 'position: absolute; bottom: 10px; left: 6px; padding: 2px 5px; border-radius: 5px; font-size: 11px; font-weight: 600; line-height: 1.3; background: rgba(15, 23, 42, 0.76); backdrop-filter: blur(4px); color: rgba(248, 250, 252, 0.92); z-index: 3;'
            },
            `库 ${seasonPrefix}E${maxHave}`
          )
        );
      } else if (!isMovie && totalN > 0) {
        badges.push(
          h$3(
            'div',
            {
              title: '媒体库暂无已入库集数',
              class: 'poster-badge-unobtained'
            },
            '未入库'
          )
        );
      }
      if (!isMovie && maxAired > maxHave) {
        badges.push(
          h$3(
            'div',
            {
              title: `TMDB 最新已播：E${maxAired}`,
              style: 'position: absolute; bottom: 10px; right: 6px; padding: 2px 5px; border-radius: 5px; font-size: 11px; font-weight: 600; line-height: 1.3; background: rgba(15, 23, 42, 0.76); backdrop-filter: blur(4px); color: #FBBF24; z-index: 3;'
            },
            `新 E${maxAired}`
          )
        );
      }
      let pct = 0;
      if (isMovie) pct = b.movie_obtained ? 100 : 0;
      else if (rangeN > 0) pct = Math.min(100, Math.max(0, (haveN / rangeN) * 100));
      else if (maxAired > 0 && missN === 0) pct = 100;
      const barColor = isPaused ? '#94a3b8' : missN > 0 || movieUnobtained ? '#f59e0b' : '#22c55e';
      const progress = h$3('div', { class: 'poster-progress' }, [
        h$3('div', {
          class: 'poster-progress-fill',
          style: `width: ${pct > 0 && pct < 6 ? 6 : pct}%; background: ${barColor};`
        })
      ]);
      const releaseDate = isMovie ? String(b.release_date || '').trim().slice(0, 10) : '';
      const go = () => {
        if (sid !== null && sid !== undefined) props2.onShow(sid);
      };
      const thumbInner = poster ? h$3('img', {
        src: poster,
        loading: 'lazy',
        decoding: 'async',
        alt: '',
        onError: (e) => { e.target.style.display = 'none'; },
        style: `width: 100%; height: 100%; object-fit: cover; display: block;${isPaused ? ' filter: saturate(0.32) brightness(0.86);' : ''}`
      }) : h$3(
        'div',
        { class: 'd-flex align-center justify-center text-h4 font-weight-bold text-medium-emphasis', style: `width: 100%; height: 100%;${isPaused ? ' filter: saturate(0.32);' : ''}` },
        title.slice(0, 1) || '?'
      );
      // 2.4.95 去重复：库/新/缺只在海报角标，下方不再重复；下集行与评分行分开，
      // 最下行完整显示不截断。今日播与「今日」角标重复，下集行只写下集时间。
      // 2.4.98：下方不标已入库/未入库（只留未入库角标），电影只留上映日期、
      // 无日期整行不显示不占位；已暂停/待定/未开始剧集补状态行凑齐三行。
      let nextText;
      if (isMovie) nextText = releaseDate ? `上映 ${releaseDate}` : '';
      else if (isPaused) nextText = '已暂停';
      else if (st === 'P') nextText = '待定';
      else if (st === 'N') nextText = '未开始';
      // 2.5.15（老板 2026-12-17 15:32 截图）：下集行带集号——有季数（多季，
      // 同库角标 seasonPrefix 口径）「下集·S01E01 下周一」，无季数
      // 「下集·E01 下周一」；集号补零到两位（E108 不截断）。集数未知仍
      // 「下集 待定」，电影/已完结/暂停等不受影响。
      else if (nextEp > 0) nextText = `下集·${seasonPrefix}E${String(nextEp).padStart(2, '0')} ${whenText(nextAirD)}`;
      else if (unairedN > 0) nextText = '下集 待定';
      else nextText = '已完结';
      const metaParts = [];
      if (Number(b.rating) > 0) metaParts.push(`★ ${Number(b.rating).toFixed(1)}`);
      if (b.year && !releaseDate) metaParts.push(String(b.year));
      if ((b.genres || []).length) metaParts.push(String(b.genres[0]));
      const line2Text = nextText;
      const line3Text = metaParts.join(' · ');
      return h$3(
        'div',
        { class: `poster-card-item${isToday ? ' is-today' : ''}${isPaused ? ' is-paused' : ''}` },
        [
          h$3(
            'div',
            {
              class: 'poster-thumb',
              style: sid !== null && sid !== undefined ? 'cursor: pointer;' : '',
              onClick: go
            },
            [
              thumbInner,
              h$3('div', { class: 'poster-fade' }),
              ...badges,
              progress
            ]
          ),
          h$3(
            'div',
            { style: 'padding: 8px 2px 2px; display: flex; flex-direction: column; gap: 3px; min-width: 0;' },
            [
              h$3(
                'div',
                {
                  title,
                  class: 'text-body-2 font-weight-bold poster-title'
                },
                title
              ),
              ...(line2Text ? [h$3('div', { class: 'poster-line2', title: line2Text }, line2Text)] : []),
              ...(line3Text ? [h$3('div', { class: 'poster-line3', title: line3Text }, line3Text)] : [])
            ]
          )
        ]
      )
    }
  }
});

return (_ctx, _cache) => {
  const _component_v_icon = _resolveComponent$5("v-icon");
  const _component_v_card_title = _resolveComponent$5("v-card-title");
  const _component_v_spacer = _resolveComponent$5("v-spacer");
  const _component_v_btn = _resolveComponent$5("v-btn");
  const _component_v_table = _resolveComponent$5("v-table");
  const _component_v_card_text = _resolveComponent$5("v-card-text");
  const _component_v_card = _resolveComponent$5("v-card");

  return (_openBlock$7(), _createBlock$7(_component_v_card, { class: "mb-4 plugin-card" }, {
    default: _withCtx$5(() => [
      _createVNode$5(_component_v_card_title, { class: "poster-head" }, {
        default: _withCtx$5(() => [
          _createVNode$5(_component_v_icon, {
            size: "18",
            class: "mr-2 card-title-icon"
          }, {
            default: _withCtx$5(() => [...(_cache[2] || (_cache[2] = [
              _createTextVNode$5("mdi-television-play", -1)
            ]))]),
            _: 1
          }),
          _cache[4] || (_cache[4] = _createElementVNode$5("span", { class: "card-title-text" }, "订阅中心", -1)),
          _createElementVNode$5("div", _hoisted_1$5, [
            _createElementVNode$5("div", _hoisted_2$5, [
              (_openBlock$7(true), _createElementBlock$5(_Fragment$5, null, _renderList$5(filterDefs.value, (f) => {
                return (_openBlock$7(), _createElementBlock$5("button", {
                  key: f.key,
                  type: "button",
                  class: _normalizeClass$5(["poster-filter-chip", { active: filter.value === f.key }]),
                  "aria-pressed": filter.value === f.key,
                  onClick: $event => (filter.value = f.key)
                }, [
                  _createTextVNode$5(_toDisplayString$5(f.label) + " ", 1),
                  _createElementVNode$5("span", _hoisted_4$5, _toDisplayString$5(f.count), 1)
                ], 10, _hoisted_3$5))
              }), 128))
            ]),
            _createElementVNode$5("label", _hoisted_5$5, [
              _createVNode$5(_component_v_icon, { size: "16" }, {
                default: _withCtx$5(() => [...(_cache[3] || (_cache[3] = [
                  _createTextVNode$5("mdi-magnify", -1)
                ]))]),
                _: 1
              }),
              _withDirectives(_createElementVNode$5("input", {
                "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((query).value = $event)),
                type: "search",
                placeholder: "搜索剧名",
                "aria-label": "搜索剧名"
              }, null, 512), [
                [
                  _vModelText,
                  query.value,
                  void 0,
                  { trim: true }
                ]
              ])
            ])
          ])
        ]),
        _: 1
      }),
      _createVNode$5(_component_v_card_text, null, {
        default: _withCtx$5(() => [
          (posterShows.value.length)
            ? (_openBlock$7(), _createElementBlock$5("div", _hoisted_6$5, [
                _createElementVNode$5("span", null, [
                  _cache[5] || (_cache[5] = _createTextVNode$5("共 ", -1)),
                  _createElementVNode$5("b", null, _toDisplayString$5(posterShows.value.length), 1),
                  _cache[6] || (_cache[6] = _createTextVNode$5(" 部", -1))
                ]),
                _createElementVNode$5("span", null, [
                  _cache[7] || (_cache[7] = _createTextVNode$5("今日更新 ", -1)),
                  _createElementVNode$5("b", _hoisted_7$5, _toDisplayString$5(todayCount.value), 1),
                  _cache[8] || (_cache[8] = _createTextVNode$5(" 部", -1))
                ]),
                _createElementVNode$5("span", null, [
                  _cache[9] || (_cache[9] = _createTextVNode$5("已播缺 ", -1)),
                  _createElementVNode$5("b", _hoisted_8$5, _toDisplayString$5(wallMiss.value), 1),
                  _cache[10] || (_cache[10] = _createTextVNode$5(" 集", -1))
                ]),
                _createElementVNode$5("span", null, [
                  _cache[11] || (_cache[11] = _createTextVNode$5("本周待播 ", -1)),
                  _createElementVNode$5("b", null, _toDisplayString$5(weekPendingEps.value), 1),
                  _cache[12] || (_cache[12] = _createTextVNode$5(" 集", -1))
                ])
              ]))
            : _createCommentVNode$5("", true),
          (groups.value.length)
            ? (_openBlock$7(true), _createElementBlock$5(_Fragment$5, { key: 1 }, _renderList$5(groups.value, (g) => {
                return (_openBlock$7(), _createElementBlock$5("section", {
                  key: g.key,
                  class: "poster-group"
                }, [
                  _createElementVNode$5("div", _hoisted_9$5, [
                    _createElementVNode$5("span", {
                      class: "poster-group-bar",
                      style: _normalizeStyle$4({ background: g.color })
                    }, null, 4),
                    _createElementVNode$5("span", _hoisted_10$5, _toDisplayString$5(g.title), 1),
                    _createElementVNode$5("span", _hoisted_11$4, _toDisplayString$5(g.items.length) + " 部", 1),
                    _createVNode$5(_component_v_spacer),
                    _createElementVNode$5("span", _hoisted_12$4, _toDisplayString$5(g.note), 1)
                  ]),
                  _createElementVNode$5("div", _hoisted_13$4, [
                    (_openBlock$7(true), _createElementBlock$5(_Fragment$5, null, _renderList$5(g.items, (b) => {
                      return (_openBlock$7(), _createBlock$7(_unref$3(PosterItem), {
                        key: b.sid,
                        show: b,
                        "on-show": __props.onShow
                      }, null, 8, ["show", "on-show"]))
                    }), 128))
                  ])
                ]))
              }), 128))
            : (posterShows.value.length)
              ? (_openBlock$7(), _createElementBlock$5("div", _hoisted_14$4, [
                  _cache[13] || (_cache[13] = _createTextVNode$5(" 暂无符合条件的订阅。 ", -1)),
                  _createElementVNode$5("button", {
                    type: "button",
                    class: "poster-clear",
                    onClick: _cache[1] || (_cache[1] = $event => {query.value = ''; filter.value = 'all';})
                  }, "清除筛选")
                ]))
              : (_openBlock$7(), _createElementBlock$5("div", _hoisted_15$4, "暂无订阅，请先在 MoviePilot 里添加订阅，再回来查看海报墙。")),
          (unlinked.value.length)
            ? (_openBlock$7(), _createElementBlock$5("details", {
                key: 4,
                class: "fold-box",
                style: {"margin-top":"12px"},
                onToggle: onUnlinkedToggle
              }, [
                _createElementVNode$5("summary", _hoisted_16$4, _toDisplayString$5((unlinkedOpen.value ? ' ▾ 收起未联动 / 未监控清单（' : ' ▸ 展开未联动 / 未监控清单（') + unlinked.value.length + ' 部：电影、待定或未关联剧集） '), 1),
                _createElementVNode$5("div", _hoisted_17$4, [
                  _createVNode$5(_component_v_table, {
                    hover: "",
                    density: "compact",
                    class: "unlinked-table",
                    style: {"width":"100%","table-layout":"fixed"}
                  }, {
                    default: _withCtx$5(() => [
                      _cache[16] || (_cache[16] = _createElementVNode$5("thead", null, [
                        _createElementVNode$5("tr", null, [
                          _createElementVNode$5("th", {
                            class: "text-start text-no-wrap",
                            style: {"width":"26%","padding":"0 12px"}
                          }, "剧名"),
                          _createElementVNode$5("th", {
                            class: "text-center text-no-wrap",
                            style: {"width":"12%","padding":"0 12px"}
                          }, "状态"),
                          _createElementVNode$5("th", {
                            class: "text-center text-no-wrap",
                            style: {"width":"12%","padding":"0 12px"}
                          }, "缺集"),
                          _createElementVNode$5("th", {
                            class: "text-start text-no-wrap",
                            style: {"width":"34%","padding":"0 12px"}
                          }, "原因"),
                          _createElementVNode$5("th", {
                            class: "text-center text-no-wrap",
                            style: {"width":"16%","padding":"0 12px"}
                          }, "操作")
                        ])
                      ], -1)),
                      _createElementVNode$5("tbody", null, [
                        (_openBlock$7(true), _createElementBlock$5(_Fragment$5, null, _renderList$5(unlinked.value, (u) => {
                          return (_openBlock$7(), _createElementBlock$5("tr", {
                            key: u.sid
                          }, [
                            _createElementVNode$5("td", _hoisted_18$4, "《" + _toDisplayString$5(u.title || u.sid) + "》", 1),
                            _createElementVNode$5("td", _hoisted_19$4, _toDisplayString$5(_unref$3(stateMap)[u.state] || u.state || '—'), 1),
                            _createElementVNode$5("td", _hoisted_20$4, _toDisplayString$5(u.kind === 'movie' ? '—' : (u.missing_eps !== null && u.missing_eps !== undefined ? String(u.missing_eps) : '—')), 1),
                            _createElementVNode$5("td", _hoisted_21$4, _toDisplayString$5(u.reason || '未联动'), 1),
                            _createElementVNode$5("td", _hoisted_22$4, [
                              (u.suggestion === 'link' || u.suggestion === 'link_disabled')
                                ? (_openBlock$7(), _createBlock$7(_component_v_btn, {
                                    key: 0,
                                    size: "small",
                                    color: "primary",
                                    loading: posterBusy.value[u.sid],
                                    disabled: posterBusy.value[u.sid],
                                    onClick: $event => (onLink(u.sid))
                                  }, {
                                    default: _withCtx$5(() => [...(_cache[14] || (_cache[14] = [
                                      _createTextVNode$5("立即联动", -1)
                                    ]))]),
                                    _: 1
                                  }, 8, ["loading", "disabled", "onClick"]))
                                : (u.suggestion === 'search')
                                  ? (_openBlock$7(), _createBlock$7(_component_v_btn, {
                                      key: 1,
                                      size: "small",
                                      color: "primary",
                                      loading: posterBusy.value[u.sid],
                                      disabled: posterBusy.value[u.sid],
                                      onClick: $event => (onSearch(u.sid))
                                    }, {
                                      default: _withCtx$5(() => [...(_cache[15] || (_cache[15] = [
                                        _createTextVNode$5("一次性搜索", -1)
                                      ]))]),
                                      _: 1
                                    }, 8, ["loading", "disabled", "onClick"]))
                                  : (_openBlock$7(), _createElementBlock$5("span", _hoisted_23$4, "暂不处理"))
                            ])
                          ]))
                        }), 128))
                      ])
                    ]),
                    _: 1
                  })
                ])
              ], 32))
            : _createCommentVNode$5("", true)
        ]),
        _: 1
      })
    ]),
    _: 1
  }))
}
}

};

const {createTextVNode:_createTextVNode$4,resolveComponent:_resolveComponent$4,withCtx:_withCtx$4,createVNode:_createVNode$4,createElementVNode:_createElementVNode$4,toDisplayString:_toDisplayString$4,renderList:_renderList$4,Fragment:_Fragment$4,openBlock:_openBlock$6,createElementBlock:_createElementBlock$4,createBlock:_createBlock$6,unref:_unref$2,createCommentVNode:_createCommentVNode$4,withModifiers:_withModifiers$2,normalizeStyle:_normalizeStyle$3,normalizeClass:_normalizeClass$4,withKeys:_withKeys$1} = await importShared('vue');


const _hoisted_1$4 = {
  class: "d-flex flex-wrap align-center justify-space-between ga-2 mb-3 pb-2",
  style: {"border-bottom":"1px solid var(--mpt-w-005)"}
};
const _hoisted_2$4 = { class: "d-flex flex-wrap align-center ga-2" };
const _hoisted_3$4 = { class: "d-flex align-center justify-space-between mb-2 px-1" };
const _hoisted_4$4 = { class: "d-flex align-center ga-1" };
const _hoisted_5$4 = { class: "d-flex align-center justify-space-between mb-2 px-1" };
const _hoisted_6$4 = { class: "d-flex align-center ga-1" };
const _hoisted_7$4 = { class: "d-flex align-center flex-wrap" };
const _hoisted_8$4 = { style: {"color":"var(--mpt-gold)"} };
const _hoisted_9$4 = { style: {"color":"var(--mpt-text-0)","font-weight":"400"} };
const _hoisted_10$4 = {
  class: "d-flex flex-wrap align-center",
  style: {"width":"100%","padding":"8px 14px 4px","gap":"10px"}
};
const _hoisted_11$3 = {
  key: 0,
  class: "d-flex align-center",
  style: {"width":"100%","padding":"0 14px 10px","gap":"10px"}
};
const _hoisted_12$3 = {
  class: "d-flex flex-wrap align-center",
  style: {"flex":"1 1 auto","min-width":"0","gap":"10px"}
};
const _hoisted_13$3 = { style: {"width":"100%","padding":"4px 0 8px"} };
const _hoisted_14$3 = { style: {"width":"100%","max-height":"680px","overflow":"auto","padding":"0 8px"} };
const _hoisted_15$3 = {
  class: "text-center text-no-wrap",
  style: {"width":"10%","padding":"0 8px"}
};
const _hoisted_16$3 = { style: {"padding":"4px 2px","min-width":"240px"} };
const _hoisted_17$3 = { style: {"color":"var(--mpt-text-3)","flex-shrink":"0"} };
const _hoisted_18$3 = ["title"];
const _hoisted_19$3 = {
  class: "text-center text-no-wrap font-weight-medium",
  style: {"width":"13%","padding":"0 8px"}
};
const _hoisted_20$3 = { style: {"padding":"4px 2px","font-size":"13px","line-height":"1.7","white-space":"pre-line"} };
const _hoisted_21$3 = ["title"];
const _hoisted_22$3 = {
  class: "text-center text-no-wrap",
  style: {"width":"18%","padding":"0 22px"}
};
const _hoisted_23$3 = { key: 0 };
const _hoisted_24$3 = { style: {"padding":"4px 2px","min-width":"240px"} };
const _hoisted_25$3 = { style: {"color":"var(--mpt-text-3)","flex-shrink":"0"} };
const _hoisted_26$3 = { style: {"display":"inline-block","transform":"translateX(12px)"} };
const _hoisted_27$3 = { style: {"padding":"4px 2px","min-width":"240px","font-size":"13px","line-height":"1.7","white-space":"normal","word-break":"break-word"} };
const _hoisted_28$3 = ["title"];
const _hoisted_29$3 = {
  key: 0,
  style: { color: 'var(--mpt-gold)', fontWeight: '600' }
};
const _hoisted_30$3 = { key: 0 };
const _hoisted_31$3 = { class: "rec-reason-short" };
const _hoisted_32$3 = { class: "rec-reason-full" };

const {computed: computed$4,defineComponent: defineComponent$2,h: h$2,ref: ref$6,nextTick,resolveComponent: resolveComponent$1,watch: watch$2} = await importShared('vue');


const _sfc_main$7 = {
  __name: 'RecordsCard',
  props: {
  snapshot: {},
  onShow: { type: Function }
},
  setup(__props) {

const props = __props;

const posterByTitle = computed$4(() => {
  const m = new Map();
  for (const s of props.snapshot.shows || []) {
    if (s.title) m.set(String(s.title), { sid: s.sid, poster: s.poster });
  }
  return m
});
const movieSids = computed$4(() => movieSets(props.snapshot.shows).sids);
const movieTitles = computed$4(() => movieSets(props.snapshot.shows).titles);
// 2.4.26（F-S2/F-S9）：记录归一化已抽 helpers.js normalizeRecord（以本文件版为准，含 source_cat/sub 预拆）；
// 此处只传 posterByTitle 回退（ShowDetail 传 title/sid/poster 回退，共用同一入口）。
function normCloudRec(r) {
  return normalizeRecord(r, 'cloud', { posterByTitle: posterByTitle.value })
}
function normPtRec(r) {
  return normalizeRecord(r, 'pt', { posterByTitle: posterByTitle.value })
}
const cloudItems = computed$4(
  () => (props.snapshot.recent_transfers || []).filter((x) => x && typeof x === 'object').map(normCloudRec).sort((a, b) => (parseRecTime(b.at_raw || b.at) || 0) - (parseRecTime(a.at_raw || a.at) || 0))
);
const ptItems = computed$4(
  () => (props.snapshot.recent_downloads || []).filter((x) => x && typeof x === 'object').map(normPtRec).sort((a, b) => (parseRecTime(b.at_raw || b.at) || 0) - (parseRecTime(a.at_raw || a.at) || 0))
);
const merged = computed$4(
  () => groupPackRecords(
    [...cloudItems.value, ...ptItems.value].sort((a, b) => (parseRecTime(b.at_raw || b.at) || 0) - (parseRecTime(a.at_raw || a.at) || 0))
  )
);
// 2.5.17：后端 api_snapshot 将 recent_transfers/recent_downloads 各截最近 200 条，
// 并下发 recent_*_total（存储总数）；标题计数改读 total，缺失/非法回退已下发列表长度，
// 避免截断后计数掉到 ≤200。total 小于已下发长度时以已下发为准（防不一致）。
function recentTotal(total, delivered) {
  const n = Number(total);
  return Number.isFinite(n) && n >= 0 ? Math.max(n, delivered) : delivered
}
const cloudTotal = computed$4(() => recentTotal(props.snapshot.recent_transfers_total, cloudItems.value.length));
const ptTotal = computed$4(() => recentTotal(props.snapshot.recent_downloads_total, ptItems.value.length));
// merged 是 groupPackRecords 分组后条数，截断外记录的分组结果前端无从得知；
// 「共 N 条」= 已下发分组数 + 截断外原始条数：未截断时与原 merged.length 完全一致，
// 截断时仅多算截断外本会被分组合并的条数，量级恢复。
const mergedTotal = computed$4(
  () => merged.value.length + (cloudTotal.value - cloudItems.value.length) + (ptTotal.value - ptItems.value.length)
);
const preview = computed$4(() => {
  // 与转存记录「全部」一致：默认不显示 115网盘整理/分享整理、过滤数据
  const base = merged.value.filter((x) => String(x.source_cat || '') !== '115' && String(x.status || '') !== '过滤');
  const head = base.slice(0, 20);
  if (!head.some((x) => x.is_failed)) {
    const firstFail = base.slice(20).find((x) => x.is_failed);
    // 2.5.26（哥哥定）：一列 10 个、双列共 20 个封顶；失败条占末位，
    // 不再追加第 21 条把右列撑长、左下留大缺口。
    if (firstFail) head.splice(19, 1, firstFail);
  }
  return head
});
// 2.5.26（哥哥定）：双列固定一列 10 个（共 20 个），不再按实测高度
// 分列偏离 10/10；不足 20 条时左右按条数对半均衡，右列为空时模板隐藏。
const splitIdx = computed$4(() => Math.min(10, Math.ceil(preview.value.length / 2)));
const leftItems = computed$4(() => preview.value.slice(0, splitIdx.value));
const rightItems = computed$4(() => preview.value.slice(splitIdx.value));
const hint = computed$4(
  () => `115 网盘 ${cloudTotal.value} 条 · MP 下载 ${ptTotal.value} 条`
);
const topChips = computed$4(() => {
  const t = props.snapshot.totals;
  const trToday = Number(t.transferred_today_eps || 0);
  const orgToday = Number(t.today_cloud_organize_count ?? t.organized_today_eps ?? 0);
  const scanned = Number(t.today_monitor_scanned || 0);
  const filteredN = Number(t.today_monitor_filtered || 0);
  const todayPt = Number(t.today_pt_count || 0);
  const deliveredFail = cloudItems.value.filter((x) => x.is_failed).length + ptItems.value.filter((x) => x.is_failed).length;
  const backendFail = Number(t.cloud_failed_count) + Number(t.pt_failed_count);
  const failTotal = (cloudTotal.value > cloudItems.value.length || ptTotal.value > ptItems.value.length) && Number.isFinite(backendFail)
    ? Math.max(backendFail, deliveredFail) : deliveredFail;
  const chips = [
    { text: `今日 MP-PT ${todayPt} 条`, preset: 'pt_today' },
    { text: filteredN ? `今日频道监控 ${scanned} 条(过滤 ${filteredN})` : `今日频道监控 ${scanned} 条`, preset: 'monitor_today' },
    { text: `今日网盘转存 ${trToday} 集`, preset: 'transfer_today' },
    { text: `今日 115 整理 ${orgToday} 条`, preset: 'organize_today' }
  ];
  if (failTotal > 0) chips.push({ text: `失败 ${failTotal} 条`, preset: 'failed' });
  return chips
});
const statusOptions = [
  { label: '全部', value: 'all' },
  { label: '已入库', value: '入库' },
  { label: '已下载', value: '已下载' },
  { label: '失败', value: '失败' },
  { label: '已删除', value: '已删除' },
  { label: '洗版', value: '洗版' }
];
const channelOptions = [
  { label: '全部', value: 'all' },
  { label: 'MP-PT', value: 'MP-PT' },
  { label: '115频道监控', value: '115频道监控' },
  { label: '主动订阅', value: '主动订阅' },
  { label: '115网盘', value: '115网盘' }
];
// 显示分类：后端 source_cat=115（网盘整理/分享整理）归到「115网盘」渠道
function dispCat(r) {
  return String(r.source_cat || '') === '115' ? '115网盘' : String(r.source_cat || '')
}
const channelSubOptions = computed$4(() => {
  const cat = filterChannel.value;
  if (cat === 'all') return []
  const subs = new Set();
  for (const r of merged.value) {
    if (dispCat(r) === cat && r.source_sub) {
      if (cat === '主动订阅' && Number(r.points) > 0) subs.add('扣积分');
      subs.add(String(r.source_sub));
    }
  }
  // 按 MP 站点管理顺序排，只用快照 site_order（2.4.26 F-M4：AppPage 不传 api，/site_order 实时拉取
  // 永远走不到，已删 onMounted 拉取）；不在列表的放最后、字母序兜底
  const order = (props.snapshot && props.snapshot.site_order) || [];
  const rank = new Map(order.map((n, i) => [String(n), i]));
  // 115网盘渠道：网盘整理在前、分享整理在后（不跟字母序）
  if (cat === '115网盘') {
    rank.set('网盘整理', 0);
    rank.set('分享整理', 1);
  }
  const sorted = [...subs].sort((a, b) => {
    const ra = rank.has(a) ? rank.get(a) : 1e9;
    const rb = rank.has(b) ? rank.get(b) : 1e9;
    return ra !== rb ? ra - rb : a.localeCompare(b)
  });
  return [{ label: '全部', value: 'all' }, ...sorted.map((s) => ({ label: s, value: s }))]
});
function setChannel(v) {
  filterChannel.value = v;
  filterChannelSub.value = 'all';
}
// 2.4.26（U-M4）：总表横条键盘可达——Enter/空格切换展开；guard 只放行直接落在横条本身的按键，
// 内层按钮（查看全部等）上的按键不冒泡触发，避免一次按键既点按钮又折叠。点击行为不变（仍整条可点）。
function onRecSummaryKeydown(e) {
  if (e.target !== e.currentTarget) return
  if (e.key === 'Enter' || e.key === ' ') {
    e.preventDefault();
    showFullTable.value = !showFullTable.value;
  }
}
function isTodayRec(r) {
  const raw = String(r.at_raw || '').trim();
  if (!raw) return false
  const todayStr = todayCst();
  if (/T|\+|Z$/.test(raw)) {
    const d = new Date(raw);
    if (Number.isNaN(d.getTime())) return false
    return fmtCstDate(d) === todayStr
  }
  return raw.slice(0, 10) === todayStr
}
const showFullTable = ref$6(false);
const showAllRows = ref$6(false);
const allLimit = ref$6(200);
const filteredLimit = ref$6(120); // 2.4.87：筛选结果超过 120 条可加载更多
const recBoxRef = ref$6(null);
const filterStatus = ref$6('all');
const filterChannel = ref$6('all');
const filterChannelSub = ref$6('all');
const filterPoints = ref$6('all');
const filterToday = ref$6(false);
const chipPreset = ref$6('');
const keyword = ref$6('');
const keywordInput = ref$6('');
function applyKeyword() {
  keyword.value = String(keywordInput.value || '').trim().slice(0, 40);
}
function clearKeyword() {
  keywordInput.value = '';
  keyword.value = '';
}
function resetFilter() {
  showAllRows.value = false;
  filterStatus.value = 'all';
  filterChannel.value = 'all';
  filterChannelSub.value = 'all';
  filterPoints.value = 'all';
  filterToday.value = false;
  chipPreset.value = '';
  keyword.value = '';
  keywordInput.value = '';
}
function applyChipFilter(preset) {
  resetFilter();      showFullTable.value = true;
  if (preset === 'failed') {
    filterStatus.value = '失败';
  } else if (preset === 'pt_today') {
    filterChannel.value = 'MP-PT';
    filterToday.value = true;
  } else if (preset === 'monitor_today') {
    filterChannel.value = '115频道监控';
    filterToday.value = true;
  } else if (preset === 'organize_today') {
    chipPreset.value = 'cloud_org';
    filterChannel.value = '115网盘';
    filterToday.value = true;
  } else if (preset === 'transfer_today') {
    chipPreset.value = 'cloud_transfer';
    filterToday.value = true;
  }
  // 自动滚到转存记录表格（等展开渲染完）
  nextTick(() => {
    nextTick(() => {
      try {
        const el = recBoxRef.value;
        if (el && typeof el.scrollIntoView === 'function') {
          el.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      } catch (e) {}
    });
  });
}
const isFiltered = computed$4(
  () => filterStatus.value !== 'all' || filterChannel.value !== 'all' || filterChannelSub.value !== 'all' || filterPoints.value !== 'all' || filterToday.value || !!chipPreset.value || !!keyword.value
);
const filtered = computed$4(() => {
  const st = filterStatus.value;
  const ch = filterChannel.value;
  const chSub = filterChannelSub.value;
  const ptsF = filterPoints.value;
  const todayOnly = filterToday.value;
  const kw = keyword.value.toLowerCase();
  return merged.value.filter((r) => {
    const s = String(r.status || '');
    if (st === '入库') {
      // 2.4.32：最新入库（115/分享整理版已入库）与已洗版（洗版且已入库）都算入库。
      if (!['已入库', '已整理', '洗版入库', '最新入库', '已洗版'].includes(s)) return false
    } else if (st === '已下载') {
      // 2.4.42：下载中与已下载同属下载阶段，一并筛出；下载失败（主动删除）
      // 低调处理，只在“全部”里出现，不进失败筛选与失败计数。
      if (!['已下载', '下载中'].includes(s)) return false
    } else if (st === '失败') {
      if (!r.is_failed) return false
    } else if (st === '已删除') {
      if (s !== '已删除') return false
    } else if (st === '洗版') {
      // 2.4.32：洗版同时认“洗版入库”（分享整理）与“已洗版”（MP-PT/网盘整理）。
      if (!['洗版入库', '已洗版'].includes(s)) return false
    }
    if (ch !== 'all') {
      if (dispCat(r) !== ch) return false
      if (ch === '主动订阅' && chSub === '扣积分') {
        if (!(Number(r.points) > 0)) return false
      } else if (chSub !== 'all' && String(r.source_sub || '') !== chSub) return false
    } else if (st === 'all' && !showAllRows.value) {
      // 仅状态与渠道都为「全部」且未点「查看全部」时隐藏 115网盘整理/分享整理与过滤数据；点了「查看全部」就是全口径，不再隐藏；
      // 明确筛某状态（如失败）时不过滤渠道，避免 chip 数字与列表对不上
      if (dispCat(r) === '115网盘') return false
      // 默认不显示过滤数据
      if (String(r.status || '') === '过滤') return false
    }
    if (todayOnly && !isTodayRec(r)) return false
    if (chipPreset.value === 'cloud_org') {
      if (r.channel !== 'cloud') return false
      // 2.4.32：加进“最新入库”与“已洗版”。
      if (!['已入库', '洗版入库', '已删除', '最新入库', '已洗版'].includes(s)) return false
    } else if (chipPreset.value === 'cloud_transfer') {
      if (r.channel !== 'cloud') return false
      if (s !== '已转存') return false
    }
    if (ptsF === 'paid') {
      const p = r.points;
      if (p === null || p === undefined || Number(p) <= 0) return false
    }
    if (kw) {
      const hay = ['title', 'reason', 'error_msg', 'eps', 'source'].map((k) => String(r[k] || '')).join(' ').toLowerCase();
      if (!hay.includes(kw)) return false
    }
    return true
  })
});
// 2.4.87：近 7 日 = 今天往前 6 天（原 -7 实际含 8 天）；
const recentRows = computed$4(() => {
  const cutoffStr = cstDateOffset(-6);
  const d7 = filtered.value.filter((r) => String(r.at_raw || '').slice(0, 10) >= cutoffStr);
  return { rows: (d7.length ? d7 : filtered.value.slice(0, 80)).slice(0, 200),
           fallback: !d7.length }
});
watch$2([filterStatus, filterChannel, filterChannelSub, filterPoints,
       filterToday, chipPreset, keyword],
      () => { filteredLimit.value = 120; });
const displayRows = computed$4(() => {
  if (showAllRows.value) return filtered.value.slice(0, allLimit.value)
  if (isFiltered.value) return filtered.value.slice(0, filteredLimit.value)
  return recentRows.value.rows
});
// 2.4.26（F-S5）：总表行级派生字段一次算好（画质/悬浮窗/状态样式/来源色），模板不再每格反复调同一函数；
// computed 派生，响应性不变；RecItemCard 仍用原始 rec（卡片内各算一次，不重复）。
const tableRows = computed$4(() => displayRows.value.map((r) => {
  const colors = sourceColors(r.source_cat, r.source_sub);
  const stText = normStatusText(r.status);
  return {
    ...r,
    _qual: recQual(r),
    _qualTip: recQualTip(r),
    _statusText: stText,
    _statusStyle: statusBadgeStyle(stText, !!r.is_failed),
    _catColor: colors.catColor,
    _subColor: colors.subColor,
    _epsFull: normRecEps(r, movieSids.value, movieTitles.value),
    _epsTitle: epsTitleWithCount(r, movieSids.value, movieTitles.value)
  }
}));
function recKey(r) {
  return `${r.channel}|${r.title}|${r.eps}|${r.at_raw}|${r.status}|${r.source}|${r.id || ''}`
}
// 2.4.38：画质格/悬浮窗统一走 helpers qualAndTip（与 ShowDetail 同口径）。
function recQual(r) { return qualAndTip(r).qual }
function recQualTip(r) { return qualAndTip(r).tip }

const RecItemCard = defineComponent$2({
  props: {
    rec: { type: Object, required: true },
    movieSids: { type: Object, required: true },
    movieTitles: { type: Object, required: true },
    onShow: { type: Function }
  },
  setup(props2) {
    return () => {
      const r = props2.rec;
      const isCloud = r.channel === 'cloud';
      const isFail = !!r.is_failed;
      const rTitle = String(r.title || '未知剧集');
      const rPoster = String(r.poster || '');
      // 2.4.21：清理性删除的“已入库”暗下来（status_dim），只剩 STRM 在库。
      const [stFg0] = statusBadgeStyle(normStatusText(r.status), isFail);
      const stFg = r.status_dim ? 'var(--mpt-text-3)' : stFg0;
      const srcParts = splitSource(r.source, r.source_cat, r.source_sub);
      const { catColor: srcCatFg, subColor: srcSubFg } = sourceColors(srcParts.cat, srcParts.sub);
      const epFull = normRecEps(r, props2.movieSids, props2.movieTitles);
      const epDisp = shortEps(epFull, 40);
      // 2.4.21：卡片第三行的画质同样默认不显示 WEB-DL（与表格格子同一规则）。
      const qualText = stripWebDl(qualityWithTags(r));
      const reasonFull = String(r.reason || r.error_msg || '').trim();
      const reason = reasonFull ? shortReason(reasonFull) : '';
      // 2.4.21：已下载超 24 小时未整理的 warn，金色显示（优先于原因）。
      const warnText = String(r.warn || '').trim();
      const hoverTip = String(r.error_msg || r.torrent_name || r.size || r.source || '');
      const pts = r.points;
      const cardBd = isFail ? '1px solid rgba(248,113,113,0.35)' : '1px solid var(--mpt-w-007)';
      const cardBl = isFail ? '3px solid rgba(248,113,113,0.75)' : '3px solid var(--mpt-w-014)';
      const cardBg = isFail ? 'rgba(248,113,113,0.06)' : 'var(--mpt-w-0025)';
      const clickable = r.sid !== null && r.sid !== undefined;
      const go = () => {
        if (clickable) props2.onShow?.(r.sid);
      };
      // 第二行只放集数：前置「共 N 集」，后面不再挤画质/体积/积分（避免集数被截断）。
      const epTotal = countEps(epFull);
      const midSpans = [];
      if (epTotal > 0) {
        midSpans.push(
          // v2.4.1：与详情页 ShowDetail.vue:179 那行一致，加 opacity: 0.65（用户 2026-12-10 决定）。
          // 只加透明度，不改 float、不改位置、不动“共 N 集”显示与否的逻辑。
          h$2('span', { class: 'mpt-ep-total', style: 'font-size: 12px; font-weight: 600; color: var(--mpt-text-3); white-space: nowrap;' }, `共 ${epTotal} 集`)
        );
      }
      midSpans.push(
        h$2('span', { title: epTotal > 0 ? `${epFull}（共 ${epTotal} 集）` : epFull, style: 'font-size: 12.5px; font-weight: 600; color: var(--mpt-text-2c);' }, epDisp)
      );
      // 第三行：渠道/来源后面接画质 · 体积 · 积分。
      const tailSpans = [];
      if (qualText) {
        tailSpans.push(h$2('span', { style: 'font-size: 12px; color: var(--mpt-text-3); white-space: nowrap;' }, qualText));
      }
      if (r.size) {
        tailSpans.push(h$2('span', { style: 'font-size: 12px; color: var(--mpt-text-3); white-space: nowrap;' }, r.size));
      }
      if (isCloud && pts !== null && pts !== undefined) {
        const ptsTxt = Number(pts) === 0 ? '0 分' : `${pts} 分`;
        tailSpans.push(
          h$2('span', { style: `font-size: 12px; font-weight: 600; white-space: nowrap; color: ${Number(pts) ? 'var(--mpt-gold)' : 'var(--mpt-text-3)'};` }, ptsTxt)
        );
      }
      return h$2(
        'div',
        {
          class: 'rounded-lg pa-3 mb-2',
          style: `width: 100%; min-height: 96px; display: flex; flex-direction: column; justify-content: center; background: ${cardBg}; border: ${cardBd}; border-left: ${cardBl};`
        },
        [
          h$2('div', { style: 'display: flex; align-items: center; gap: 12px; width: 100%;' }, [
            h$2(
              'div',
              {
                style: `width: 44px; min-width: 44px; aspect-ratio: 2 / 3; border-radius: 6px; overflow: hidden; background: var(--mpt-w-006);${clickable ? ' cursor: pointer;' : ''}`,
                onClick: go
              },
              [
                rPoster ? h$2('img', { src: rPoster, loading: 'lazy', decoding: 'async', onError: (e) => { e.target.style.display = 'none'; }, style: 'width: 100%; height: 100%; object-fit: cover; display: block;' }) : h$2('div', { class: 'd-flex align-center justify-center text-subtitle-1 font-weight-bold text-medium-emphasis', style: 'width: 100%; height: 100%;' }, rTitle.slice(0, 1) || '?')
              ]
            ),
            h$2('div', { style: 'flex: 1; min-width: 0;' }, [
              h$2('div', { class: 'd-flex align-center justify-space-between ga-2' }, [
                h$2(
                  'div',
                  {
                    title: hoverTip,
                    // 2.4.47（老板 19:28）：只有点击海报才跳详情，标题点击不跳。
                    style: 'font-size: 14px; font-weight: 600; color: var(--mpt-text-1); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; flex: 1; min-width: 0;'
                  },
                  `《${rTitle}》`
                ),
                h$2('div', { class: 'd-flex align-center flex-shrink-0' }, [
                  // 2.4.46：已入库理由不直写，悬浮窗只挂状态文字 span 本身（activator=parent），
                  // 子节点为 VNode 数组（文字 + tooltip），不用 TEXT patchFlag（h() 默认 patchFlag 0）。
                  h$2('span', { style: `font-size: 12px; font-weight: ${r.status_dim ? '400' : '600'}; color: ${stFg}; white-space: nowrap;` }, [
                    normStatusText(r.status),
                    normStatusText(r.status) === '已入库' && reasonFull
                      ? h$2(resolveComponent$1('v-tooltip'), { activator: 'parent', location: 'top', maxWidth: 480 }, {
                          default: () => [h$2('div', { style: 'padding: 4px 2px; min-width: 240px; font-size: 13px; line-height: 1.7; white-space: normal; word-break: break-word;' }, reasonFull)]
                        })
                      : null
                  ])
                ])
              ]),
              h$2('div', { class: 'd-flex align-center justify-space-between ga-2 mt-1' }, [
                h$2('div', { class: 'd-flex flex-wrap align-center ga-1', style: 'flex: 1; min-width: 0;' }, midSpans),
                h$2(
                  'span',
                  {
                    // 2.4.46：已入库理由改状态悬浮，此处不再直写、也不带原生 title；warn 警示仍直写。
                    title: normStatusText(r.status) === '已入库' ? (warnText || undefined) : (warnText || reasonFull),
                    class: isFail ? 'text-caption text-error text-right flex-shrink-0' : 'text-caption text-medium-emphasis text-right flex-shrink-0',
                    style: `white-space: nowrap; overflow: hidden; text-overflow: ellipsis; width: 42%; flex-shrink: 0; text-align: right;${warnText ? ' color: var(--mpt-gold); font-weight: 600;' : ''}`
                  },
                  warnText || (normStatusText(r.status) === '已入库' ? '' : reason) || ''
                )
              ]),
              h$2('div', { class: 'd-flex flex-wrap align-center justify-space-between text-caption mt-1 ga-2' }, [
                h$2(
                  'div',
                  {
                    class: 'd-flex flex-wrap align-center ga-1',
                    style: 'opacity: 0.9; font-weight: 500; min-width: 0; flex: 1; overflow: hidden;'
                  },
                  [
                    h$2('span', { style: `color: ${srcCatFg}; white-space: nowrap;` }, srcParts.cat),
                    srcParts.sub ? h$2('span', { style: `color: ${srcSubFg}; font-weight: ${String(srcParts.sub || '').includes('Re0') ? '600' : '400'}; white-space: nowrap;` }, `/${srcParts.sub}`) : null,
                    tailSpans.length ? h$2('span', { style: 'color: var(--mpt-text-4); white-space: nowrap;' }, '·') : null,
                    // 2.4.22：悬浮窗只在滑到画质/体积/积分文字本身时触发——
                    // tailSpans 与 v-tooltip 包在同一个 span 里，activator="parent"
                    // 挂在这个 span 上，不挂整个 div；滑到来源文字上不触发。
                    // 2.4.21：画质/体积/积分悬浮详情（与 GapfillCard 悬浮窗同一做法；
                    // 原生 title 气泡调不了字号颜色，不用）。
                    tailSpans.length ? h$2('span', { style: 'display: inline-flex; align-items: center; gap: 4px; white-space: nowrap;' }, [
                      ...tailSpans,
                      h$2(resolveComponent$1('v-tooltip'), { activator: 'parent', location: 'top', maxWidth: 480 }, {
                        default: () => [h$2('div', { style: 'padding: 4px 2px; min-width: 240px;' }, recQualTip(r).map((row) =>
                          h$2('div', { style: 'display: flex; gap: 8px; font-size: 10px; line-height: 1.7;' }, [
                            h$2('span', { style: 'color: var(--mpt-text-3); flex-shrink: 0;' }, row.label),
                            h$2('span', { style: row.tone === 'gold' ? 'color: var(--mpt-gold); font-weight: 600;' : 'color: var(--mpt-text-1);' }, row.value)
                          ])
                        ))]
                      })
                    ]) : null,
                  ]
                ),
                h$2('span', { class: 'text-no-wrap flex-shrink-0', style: 'color: var(--mpt-text-4);' }, [
                  String(r.at || ''),
                  h$2(resolveComponent$1('v-tooltip'), { activator: 'parent', location: 'top', maxWidth: 480 }, {
                    default: () => [h$2('div', { style: 'padding: 4px 2px; min-width: 240px;' }, recTimeTip(r).map((row) =>
                      h$2('div', { style: 'display: flex; gap: 8px; font-size: 10px; line-height: 1.7;' }, [
                        h$2('span', { style: 'color: var(--mpt-text-3); flex-shrink: 0;' }, row.label),
                        h$2('span', { style: row.tone === 'warn' ? 'color: var(--mpt-orange);' : 'color: var(--mpt-text-1);' }, row.value)
                      ])
                    ))]
                  })
                ])
              ])
            ])
          ])
        ]
      )
    }
  }
});

return (_ctx, _cache) => {
  const _component_v_icon = _resolveComponent$4("v-icon");
  const _component_v_spacer = _resolveComponent$4("v-spacer");
  const _component_v_chip = _resolveComponent$4("v-chip");
  const _component_v_card_title = _resolveComponent$4("v-card-title");
  const _component_v_col = _resolveComponent$4("v-col");
  const _component_v_row = _resolveComponent$4("v-row");
  const _component_v_alert = _resolveComponent$4("v-alert");
  const _component_v_btn = _resolveComponent$4("v-btn");
  const _component_v_text_field = _resolveComponent$4("v-text-field");
  const _component_v_tooltip = _resolveComponent$4("v-tooltip");
  const _component_v_table = _resolveComponent$4("v-table");
  const _component_v_card_text = _resolveComponent$4("v-card-text");
  const _component_v_card = _resolveComponent$4("v-card");

  return (_openBlock$6(), _createBlock$6(_component_v_card, { class: "mb-4 plugin-card" }, {
    default: _withCtx$4(() => [
      _createVNode$4(_component_v_card_title, { class: "d-flex align-center flex-wrap ga-2" }, {
        default: _withCtx$4(() => [
          _createVNode$4(_component_v_icon, {
            size: "18",
            class: "mr-2 card-title-icon"
          }, {
            default: _withCtx$4(() => [...(_cache[8] || (_cache[8] = [
              _createTextVNode$4("mdi-swap-horizontal-bold", -1)
            ]))]),
            _: 1
          }),
          _cache[9] || (_cache[9] = _createElementVNode$4("span", { class: "card-title-text" }, "转存与下载记录", -1)),
          _createVNode$4(_component_v_spacer),
          _createVNode$4(_component_v_chip, {
            size: "small",
            variant: "tonal"
          }, {
            default: _withCtx$4(() => [
              _createTextVNode$4(_toDisplayString$4(hint.value), 1)
            ]),
            _: 1
          })
        ]),
        _: 1
      }),
      _createVNode$4(_component_v_card_text, null, {
        default: _withCtx$4(() => [
          _createElementVNode$4("div", _hoisted_1$4, [
            _cache[10] || (_cache[10] = _createElementVNode$4("span", { class: "text-caption text-medium-emphasis" }, "今日动态快筛（点击即筛选明细）：", -1)),
            _createElementVNode$4("div", _hoisted_2$4, [
              (_openBlock$6(true), _createElementBlock$4(_Fragment$4, null, _renderList$4(topChips.value, (c) => {
                return (_openBlock$6(), _createBlock$6(_component_v_chip, {
                  key: c.text,
                  size: "small",
                  variant: "outlined",
                  color: c.color,
                  style: {"cursor":"pointer"},
                  title: `点此筛选：${c.text}`,
                  onClick: $event => (applyChipFilter(c.preset))
                }, {
                  default: _withCtx$4(() => [
                    _createTextVNode$4(_toDisplayString$4(c.text), 1)
                  ]),
                  _: 2
                }, 1032, ["color", "title", "onClick"]))
              }), 128))
            ])
          ]),
          (preview.value.length)
            ? (_openBlock$6(), _createBlock$6(_component_v_row, { key: 0 }, {
                default: _withCtx$4(() => [
                  _createVNode$4(_component_v_col, {
                    cols: "12",
                    md: rightItems.value.length ? 6 : 12
                  }, {
                    default: _withCtx$4(() => [
                      _createElementVNode$4("div", _hoisted_3$4, [
                        _createElementVNode$4("div", _hoisted_4$4, [
                          _createVNode$4(_component_v_icon, {
                            size: "small",
                            style: {"color":"var(--mpt-blue)"}
                          }, {
                            default: _withCtx$4(() => [...(_cache[11] || (_cache[11] = [
                              _createTextVNode$4("mdi-history", -1)
                            ]))]),
                            _: 1
                          }),
                          _cache[12] || (_cache[12] = _createElementVNode$4("span", { style: {"font-size":"14px","font-weight":"700"} }, "最新记录", -1))
                        ]),
                        _createVNode$4(_component_v_chip, {
                          size: "x-small",
                          variant: "tonal"
                        }, {
                          default: _withCtx$4(() => [
                            _createTextVNode$4("最新 " + _toDisplayString$4(preview.value.length) + " / 共 " + _toDisplayString$4(mergedTotal.value) + " 条", 1)
                          ]),
                          _: 1
                        })
                      ]),
                      (_openBlock$6(true), _createElementBlock$4(_Fragment$4, null, _renderList$4(leftItems.value, (r) => {
                        return (_openBlock$6(), _createElementBlock$4("div", {
                          key: recKey(r)
                        }, [
                          _createVNode$4(_unref$2(RecItemCard), {
                            rec: r,
                            "movie-sids": movieSids.value,
                            "movie-titles": movieTitles.value,
                            "on-show": __props.onShow
                          }, null, 8, ["rec", "movie-sids", "movie-titles", "on-show"])
                        ]))
                      }), 128))
                    ]),
                    _: 1
                  }, 8, ["md"]),
                  (rightItems.value.length)
                    ? (_openBlock$6(), _createBlock$6(_component_v_col, {
                        key: 0,
                        cols: "12",
                        md: "6"
                      }, {
                        default: _withCtx$4(() => [
                          _createElementVNode$4("div", _hoisted_5$4, [
                            _createElementVNode$4("div", _hoisted_6$4, [
                              _createVNode$4(_component_v_icon, {
                                size: "small",
                                style: {"color":"var(--mpt-purple)"}
                              }, {
                                default: _withCtx$4(() => [...(_cache[13] || (_cache[13] = [
                                  _createTextVNode$4("mdi-history", -1)
                                ]))]),
                                _: 1
                              }),
                              _cache[14] || (_cache[14] = _createElementVNode$4("span", { style: {"font-size":"14px","font-weight":"700"} }, [
                                _createElementVNode$4("span", { class: "mpt-latest-t1" }, "最新记录（续）"),
                                _createElementVNode$4("span", { class: "mpt-latest-t2" }, "最新记录 2/2")
                              ], -1))
                            ]),
                            _createVNode$4(_component_v_chip, {
                              size: "x-small",
                              variant: "tonal"
                            }, {
                              default: _withCtx$4(() => [
                                _createTextVNode$4("第 " + _toDisplayString$4(splitIdx.value + 1) + "–" + _toDisplayString$4(preview.value.length) + " 条", 1)
                              ]),
                              _: 1
                            })
                          ]),
                          (_openBlock$6(true), _createElementBlock$4(_Fragment$4, null, _renderList$4(rightItems.value, (r) => {
                            return (_openBlock$6(), _createElementBlock$4("div", {
                              key: recKey(r)
                            }, [
                              _createVNode$4(_unref$2(RecItemCard), {
                                rec: r,
                                "movie-sids": movieSids.value,
                                "movie-titles": movieTitles.value,
                                "on-show": __props.onShow
                              }, null, 8, ["rec", "movie-sids", "movie-titles", "on-show"])
                            ]))
                          }), 128))
                        ]),
                        _: 1
                      }))
                    : _createCommentVNode$4("", true)
                ]),
                _: 1
              }))
            : (_openBlock$6(), _createBlock$6(_component_v_alert, {
                key: 1,
                type: "info",
                variant: "tonal",
                density: "compact"
              }, {
                default: _withCtx$4(() => [...(_cache[15] || (_cache[15] = [
                  _createTextVNode$4("暂无转存或下载记录（快照范围内无最新记录）。", -1)
                ]))]),
                _: 1
              })),
          _createElementVNode$4("div", {
            ref_key: "recBoxRef",
            ref: recBoxRef,
            class: "rec-table-box"
          }, [
            _createElementVNode$4("div", {
              class: "rec-table-summary",
              role: "button",
              tabindex: "0",
              style: _normalizeStyle$3(showFullTable.value ? { 'border-bottom': '1px solid var(--mpt-w-007)' } : undefined),
              onClick: _cache[4] || (_cache[4] = $event => (showFullTable.value = !showFullTable.value)),
              onKeydown: onRecSummaryKeydown
            }, [
              _createElementVNode$4("div", _hoisted_7$4, [
                _createElementVNode$4("span", _hoisted_8$4, _toDisplayString$4(showFullTable.value ? '▾ 转存记录' : '▸ 转存记录'), 1),
                _createElementVNode$4("span", _hoisted_9$4, _toDisplayString$4(isFiltered.value ? `（已筛 ${filtered.value.length} 条，显示 ${displayRows.value.length} 条 / 共 ${mergedTotal.value} 条）` : (showAllRows.value ? `（显示 ${displayRows.value.length} / 共 ${mergedTotal.value} 条）` : (recentRows.value.fallback ? `（近 7 日无记录，显示最近 ${displayRows.value.length} 条 / 共 ${filtered.value.length} 条）` : `（显示近 7 日 ${displayRows.value.length} 条 / 共 ${filtered.value.length} 条）`))), 1),
                (!isFiltered.value && !showAllRows.value && merged.value.length > displayRows.value.length)
                  ? (_openBlock$6(), _createBlock$6(_component_v_btn, {
                      key: 0,
                      size: "x-small",
                      variant: "text",
                      color: "primary",
                      style: {"margin-left":"8px","min-height":"32px","padding":"0 10px"},
                      onClick: _cache[0] || (_cache[0] = _withModifiers$2($event => {showAllRows.value = true; allLimit.value = 200;}, ["stop"]))
                    }, {
                      default: _withCtx$4(() => [...(_cache[16] || (_cache[16] = [
                        _createTextVNode$4("查看全部", -1)
                      ]))]),
                      _: 1
                    }))
                  : _createCommentVNode$4("", true),
                (showAllRows.value)
                  ? (_openBlock$6(), _createBlock$6(_component_v_btn, {
                      key: 1,
                      size: "x-small",
                      variant: "text",
                      style: {"margin-left":"8px","min-height":"32px","padding":"0 10px"},
                      onClick: _cache[1] || (_cache[1] = _withModifiers$2($event => {showAllRows.value = false; allLimit.value = 200;}, ["stop"]))
                    }, {
                      default: _withCtx$4(() => [...(_cache[17] || (_cache[17] = [
                        _createTextVNode$4("仅近7日", -1)
                      ]))]),
                      _: 1
                    }))
                  : _createCommentVNode$4("", true),
                (isFiltered.value && !showAllRows.value && displayRows.value.length < filtered.value.length)
                  ? (_openBlock$6(), _createBlock$6(_component_v_btn, {
                      key: 2,
                      size: "x-small",
                      variant: "text",
                      color: "primary",
                      style: {"margin-left":"8px","min-height":"32px","padding":"0 10px"},
                      onClick: _cache[2] || (_cache[2] = _withModifiers$2($event => (filteredLimit.value += 120), ["stop"]))
                    }, {
                      default: _withCtx$4(() => [...(_cache[18] || (_cache[18] = [
                        _createTextVNode$4("加载更多", -1)
                      ]))]),
                      _: 1
                    }))
                  : _createCommentVNode$4("", true),
                (showAllRows.value && displayRows.value.length < filtered.value.length)
                  ? (_openBlock$6(), _createBlock$6(_component_v_btn, {
                      key: 3,
                      size: "x-small",
                      variant: "text",
                      color: "primary",
                      style: {"margin-left":"8px","min-height":"32px","padding":"0 10px"},
                      onClick: _cache[3] || (_cache[3] = _withModifiers$2($event => (allLimit.value += 200), ["stop"]))
                    }, {
                      default: _withCtx$4(() => [...(_cache[19] || (_cache[19] = [
                        _createTextVNode$4("加载更多", -1)
                      ]))]),
                      _: 1
                    }))
                  : _createCommentVNode$4("", true)
              ])
            ], 36),
            (showFullTable.value)
              ? (_openBlock$6(), _createElementBlock$4(_Fragment$4, { key: 0 }, [
                  (_openBlock$6(), _createElementBlock$4("div", {
                    key: 'fbar-' + filterChannel.value,
                    style: {"width":"100%"}
                  }, [
                    _createElementVNode$4("div", _hoisted_10$4, [
                      _cache[22] || (_cache[22] = _createElementVNode$4("span", { class: "text-caption text-medium-emphasis" }, "状态：", -1)),
                      (_openBlock$6(), _createElementBlock$4(_Fragment$4, null, _renderList$4(statusOptions, (o) => {
                        return _createVNode$4(_component_v_btn, {
                          key: o.value,
                          size: "small",
                          class: _normalizeClass$4('rec-filter-btn' + (o.value === 'all' ? ' rec-filter-all' : '')),
                          variant: filterStatus.value === o.value ? 'elevated' : 'outlined',
                          color: filterStatus.value === o.value ? 'primary' : undefined,
                          style: _normalizeStyle$3(filterStatus.value === o.value ? _unref$2(SEL_ON_STYLE) : undefined),
                          onClick: $event => (filterStatus.value = o.value)
                        }, {
                          default: _withCtx$4(() => [
                            _createTextVNode$4(_toDisplayString$4(o.label), 1)
                          ]),
                          _: 2
                        }, 1032, ["class", "variant", "color", "style", "onClick"])
                      }), 64)),
                      _cache[23] || (_cache[23] = _createElementVNode$4("span", { class: "text-caption text-medium-emphasis ml-2" }, "渠道：", -1)),
                      (_openBlock$6(), _createElementBlock$4(_Fragment$4, null, _renderList$4(channelOptions, (o) => {
                        return _createVNode$4(_component_v_btn, {
                          key: o.value,
                          size: "small",
                          class: _normalizeClass$4('rec-filter-btn' + (o.value === 'all' ? ' rec-filter-all' : '')),
                          variant: filterChannel.value === o.value ? 'elevated' : 'outlined',
                          color: filterChannel.value === o.value ? 'primary' : undefined,
                          style: _normalizeStyle$3(filterChannel.value === o.value ? _unref$2(SEL_ON_STYLE) : undefined),
                          onClick: $event => (setChannel(o.value))
                        }, {
                          default: _withCtx$4(() => [
                            _createTextVNode$4(_toDisplayString$4(o.label), 1)
                          ]),
                          _: 2
                        }, 1032, ["class", "variant", "color", "style", "onClick"])
                      }), 64)),
                      (filterToday.value)
                        ? (_openBlock$6(), _createBlock$6(_component_v_btn, {
                            key: 0,
                            size: "small",
                            class: "rec-filter-btn",
                            variant: "outlined",
                            color: "primary",
                            onClick: _cache[5] || (_cache[5] = $event => (filterToday.value = false))
                          }, {
                            default: _withCtx$4(() => [...(_cache[20] || (_cache[20] = [
                              _createTextVNode$4("今天 ×", -1)
                            ]))]),
                            _: 1
                          }))
                        : _createCommentVNode$4("", true),
                      _createVNode$4(_component_v_text_field, {
                        modelValue: keywordInput.value,
                        "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((keywordInput).value = $event)),
                        class: "rec-search",
                        placeholder: "搜索剧名/原因(回车)",
                        density: "compact",
                        variant: "outlined",
                        clearable: "",
                        "hide-details": "",
                        "prepend-inner-icon": "mdi-magnify",
                        style: {"flex":"1 1 200px","max-width":"200px","min-width":"180px","margin-left":"auto"},
                        onKeyup: _withKeys$1(applyKeyword, ["enter"]),
                        onChange: applyKeyword,
                        "onClick:clear": clearKeyword
                      }, null, 8, ["modelValue"]),
                      _createVNode$4(_component_v_btn, {
                        size: "small",
                        class: "rec-filter-btn rec-filter-reset",
                        variant: "outlined",
                        onClick: resetFilter
                      }, {
                        default: _withCtx$4(() => [...(_cache[21] || (_cache[21] = [
                          _createTextVNode$4("重置", -1)
                        ]))]),
                        _: 1
                      })
                    ]),
                    (filterChannel.value !== 'all' && channelSubOptions.value.length > 1)
                      ? (_openBlock$6(), _createElementBlock$4("div", _hoisted_11$3, [
                          _cache[25] || (_cache[25] = _createElementVNode$4("span", {
                            class: "text-caption text-medium-emphasis",
                            style: {"flex-shrink":"0"}
                          }, "来源：", -1)),
                          _createVNode$4(_component_v_btn, {
                            size: "small",
                            class: "rec-filter-btn rec-filter-all",
                            variant: filterChannelSub.value === 'all' ? 'elevated' : 'outlined',
                            color: filterChannelSub.value === 'all' ? 'primary' : undefined,
                            style: _normalizeStyle$3(filterChannelSub.value === 'all' ? _unref$2(SEL_ON_STYLE) : undefined),
                            onClick: _cache[7] || (_cache[7] = $event => (filterChannelSub.value = 'all'))
                          }, {
                            default: _withCtx$4(() => [...(_cache[24] || (_cache[24] = [
                              _createTextVNode$4("全部", -1)
                            ]))]),
                            _: 1
                          }, 8, ["variant", "color", "style"]),
                          _createElementVNode$4("div", _hoisted_12$3, [
                            (_openBlock$6(true), _createElementBlock$4(_Fragment$4, null, _renderList$4(channelSubOptions.value.slice(1), (o) => {
                              return (_openBlock$6(), _createBlock$6(_component_v_btn, {
                                key: o.value,
                                size: "small",
                                class: "rec-filter-btn",
                                variant: filterChannelSub.value === o.value ? 'elevated' : 'outlined',
                                color: filterChannelSub.value === o.value ? 'primary' : (o.value === 'all' ? undefined : ''),
                                style: _normalizeStyle$3(filterChannelSub.value === o.value ? _unref$2(SEL_ON_STYLE) : (o.value === 'all' ? undefined : { color: 'var(--mpt-text-2b)', fontWeight: '400', outline: 'none', boxShadow: 'none', background: 'transparent' })),
                                onClick: $event => (filterChannelSub.value = o.value)
                              }, {
                                default: _withCtx$4(() => [
                                  _createTextVNode$4(_toDisplayString$4(o.label), 1)
                                ]),
                                _: 2
                              }, 1032, ["variant", "color", "style", "onClick"]))
                            }), 128))
                          ])
                        ]))
                      : _createCommentVNode$4("", true)
                  ])),
                  _createElementVNode$4("div", _hoisted_13$3, [
                    _createElementVNode$4("div", _hoisted_14$3, [
                      (displayRows.value.length)
                        ? (_openBlock$6(), _createBlock$6(_component_v_table, {
                            key: 0,
                            density: "compact",
                            class: "rec-table rec-table-main"
                          }, {
                            default: _withCtx$4(() => [
                              _cache[26] || (_cache[26] = _createElementVNode$4("thead", null, [
                                _createElementVNode$4("tr", { style: {"height":"38px","border-bottom":"1px solid var(--mpt-w-01)"} }, [
                                  _createElementVNode$4("th", {
                                    class: "text-center text-no-wrap",
                                    style: {"width":"10%","padding":"0 8px","font-weight":"600","font-size":"13px"}
                                  }, "时间"),
                                  _createElementVNode$4("th", {
                                    class: "text-center text-no-wrap",
                                    style: {"width":"15%","padding":"0 8px","font-weight":"600","font-size":"13px"}
                                  }, "剧名"),
                                  _createElementVNode$4("th", {
                                    class: "text-center text-no-wrap",
                                    style: {"width":"13%","padding":"0 8px","font-weight":"600","font-size":"13px"}
                                  }, "渠道 / 来源"),
                                  _createElementVNode$4("th", {
                                    class: "text-center text-no-wrap",
                                    style: {"width":"13%","padding":"0 22px 0 8px","font-weight":"600","font-size":"13px"}
                                  }, "集数"),
                                  _createElementVNode$4("th", {
                                    class: "text-center text-no-wrap",
                                    style: {"width":"18%","padding":"0 22px","font-weight":"600","font-size":"13px"}
                                  }, "画质 / 体积 / 积分"),
                                  _createElementVNode$4("th", {
                                    class: "text-center text-no-wrap",
                                    style: {"width":"9%","padding":"0 2px 0 18px","font-weight":"600","font-size":"13px"}
                                  }, [
                                    _createElementVNode$4("span", { style: {"display":"inline-block","transform":"translateX(12px)"} }, "状态")
                                  ]),
                                  _createElementVNode$4("th", {
                                    class: "text-center text-no-wrap",
                                    style: {"width":"22%","padding":"0 8px 0 2px","font-weight":"600","font-size":"13px"}
                                  }, "原因")
                                ])
                              ], -1)),
                              _createElementVNode$4("tbody", null, [
                                (_openBlock$6(true), _createElementBlock$4(_Fragment$4, null, _renderList$4(tableRows.value, (r) => {
                                  return (_openBlock$6(), _createElementBlock$4("tr", {
                                    key: recKey(r),
                                    style: {"height":"38px","border-bottom":"1px solid var(--mpt-w-005)"}
                                  }, [
                                    _createElementVNode$4("td", _hoisted_15$3, [
                                      _createElementVNode$4("span", null, [
                                        _createTextVNode$4(_toDisplayString$4(r.at || '—'), 1),
                                        _createVNode$4(_component_v_tooltip, {
                                          activator: "parent",
                                          location: "top",
                                          "max-width": 480
                                        }, {
                                          default: _withCtx$4(() => [
                                            _createElementVNode$4("div", _hoisted_16$3, [
                                              (_openBlock$6(true), _createElementBlock$4(_Fragment$4, null, _renderList$4(_unref$2(recTimeTip)(r), (row) => {
                                                return (_openBlock$6(), _createElementBlock$4("div", {
                                                  key: row.label,
                                                  style: {"display":"flex","gap":"8px","font-size":"10px","line-height":"1.7"}
                                                }, [
                                                  _createElementVNode$4("span", _hoisted_17$3, _toDisplayString$4(row.label), 1),
                                                  _createElementVNode$4("span", {
                                                    style: _normalizeStyle$3(row.tone === 'warn' ? 'color: var(--mpt-orange);' : 'color: var(--mpt-text-1);')
                                                  }, _toDisplayString$4(row.value), 5)
                                                ]))
                                              }), 128))
                                            ])
                                          ]),
                                          _: 2
                                        }, 1024)
                                      ])
                                    ]),
                                    _createElementVNode$4("td", {
                                      class: "text-center font-weight-medium",
                                      title: String(r.error_msg || r.torrent_name || r.size || r.source || ''),
                                      style: {"width":"15%","padding":"0 8px","overflow":"hidden","text-overflow":"ellipsis","white-space":"nowrap"}
                                    }, "《" + _toDisplayString$4(r.title || '—') + "》", 9, _hoisted_18$3),
                                    _createElementVNode$4("td", _hoisted_19$3, [
                                      _createElementVNode$4("span", null, [
                                        _createElementVNode$4("span", {
                                          style: _normalizeStyle$3({ color: r._catColor })
                                        }, _toDisplayString$4(r.source_cat || '—'), 5),
                                        (r.source_sub)
                                          ? (_openBlock$6(), _createElementBlock$4("span", {
                                              key: 0,
                                              style: _normalizeStyle$3({ color: r._subColor, fontWeight: String(r.source_sub || '').includes('Re0') ? '600' : '400' })
                                            }, "/" + _toDisplayString$4(r.source_sub), 5))
                                          : _createCommentVNode$4("", true),
                                        (_unref$2(originTip)(r))
                                          ? (_openBlock$6(), _createBlock$6(_component_v_tooltip, {
                                              key: 1,
                                              activator: "parent",
                                              location: "top",
                                              "max-width": 480
                                            }, {
                                              default: _withCtx$4(() => [
                                                _createElementVNode$4("div", _hoisted_20$3, _toDisplayString$4(_unref$2(originTip)(r)), 1)
                                              ]),
                                              _: 2
                                            }, 1024))
                                          : _createCommentVNode$4("", true)
                                      ])
                                    ]),
                                    _createElementVNode$4("td", {
                                      class: "text-center text-no-wrap",
                                      title: r._epsTitle,
                                      style: {"width":"13%","padding":"0 22px 0 8px"}
                                    }, _toDisplayString$4(_unref$2(shortEps)(r._epsFull)), 9, _hoisted_21$3),
                                    _createElementVNode$4("td", _hoisted_22$3, [
                                      _createElementVNode$4("span", null, [
                                        (r._qual.pts !== null)
                                          ? (_openBlock$6(), _createElementBlock$4(_Fragment$4, { key: 0 }, [
                                              (r._qual.q)
                                                ? (_openBlock$6(), _createElementBlock$4("span", _hoisted_23$3, _toDisplayString$4(r._qual.q) + " · ", 1))
                                                : _createCommentVNode$4("", true),
                                              _createElementVNode$4("span", {
                                                style: _normalizeStyle$3({ color: r._qual.isPaid ? 'var(--mpt-gold)' : 'var(--mpt-text-3)', fontWeight: r._qual.isPaid ? '600' : '400' })
                                              }, _toDisplayString$4(r._qual.pts), 5)
                                            ], 64))
                                          : (_openBlock$6(), _createElementBlock$4(_Fragment$4, { key: 1 }, [
                                              _createTextVNode$4(_toDisplayString$4(r._qual.text), 1)
                                            ], 64)),
                                        _createVNode$4(_component_v_tooltip, {
                                          activator: "parent",
                                          location: "top",
                                          "max-width": 480
                                        }, {
                                          default: _withCtx$4(() => [
                                            _createElementVNode$4("div", _hoisted_24$3, [
                                              (_openBlock$6(true), _createElementBlock$4(_Fragment$4, null, _renderList$4(r._qualTip, (row) => {
                                                return (_openBlock$6(), _createElementBlock$4("div", {
                                                  key: row.label,
                                                  style: {"display":"flex","gap":"8px","font-size":"10px","line-height":"1.7"}
                                                }, [
                                                  _createElementVNode$4("span", _hoisted_25$3, _toDisplayString$4(row.label), 1),
                                                  _createElementVNode$4("span", {
                                                    style: _normalizeStyle$3(row.tone === 'gold' ? 'color: var(--mpt-gold); font-weight: 600;' : 'color: var(--mpt-text-1);')
                                                  }, _toDisplayString$4(row.value), 5)
                                                ]))
                                              }), 128))
                                            ])
                                          ]),
                                          _: 2
                                        }, 1024)
                                      ])
                                    ]),
                                    _createElementVNode$4("td", {
                                      class: _normalizeClass$4(['text-center text-no-wrap', r.status_dim ? 'font-weight-medium' : (r._statusStyle[1] ? 'font-weight-bold' : 'font-weight-medium')]),
                                      style: _normalizeStyle$3({ width: '9%', padding: '0 2px 0 18px', color: r.status_dim ? 'var(--mpt-text-3)' : r._statusStyle[0] })
                                    }, [
                                      _createElementVNode$4("span", _hoisted_26$3, [
                                        _createTextVNode$4(_toDisplayString$4(r._statusText), 1),
                                        (r._statusText === '已入库' && (r.reason || r.error_msg))
                                          ? (_openBlock$6(), _createBlock$6(_component_v_tooltip, {
                                              key: 0,
                                              activator: "parent",
                                              location: "top",
                                              "max-width": 480
                                            }, {
                                              default: _withCtx$4(() => [
                                                _createElementVNode$4("div", _hoisted_27$3, _toDisplayString$4(String(r.reason || r.error_msg || '')), 1)
                                              ]),
                                              _: 2
                                            }, 1024))
                                          : _createCommentVNode$4("", true)
                                      ])
                                    ], 6),
                                    _createElementVNode$4("td", {
                                      class: "text-center text-medium-emphasis rec-reason-td",
                                      title: r._statusText === '已入库' ? String(r.warn || '') : String(r.warn || r.reason || r.error_msg || ''),
                                      style: {"width":"22%","padding":"0 8px 0 2px","white-space":"pre-line"}
                                    }, [
                                      (r.warn)
                                        ? (_openBlock$6(), _createElementBlock$4("span", _hoisted_29$3, _toDisplayString$4(r.warn), 1))
                                        : _createCommentVNode$4("", true),
                                      (r._statusText !== '已入库')
                                        ? (_openBlock$6(), _createElementBlock$4(_Fragment$4, { key: 1 }, [
                                            (r.warn && (r.reason || r.error_msg))
                                              ? (_openBlock$6(), _createElementBlock$4("span", _hoisted_30$3, " · "))
                                              : _createCommentVNode$4("", true),
                                            _createElementVNode$4("span", _hoisted_31$3, _toDisplayString$4(_unref$2(shortReason)(String(r.reason || r.error_msg || ''))), 1),
                                            _createElementVNode$4("span", _hoisted_32$3, _toDisplayString$4(String(r.reason || r.error_msg || '')), 1)
                                          ], 64))
                                        : _createCommentVNode$4("", true)
                                    ], 8, _hoisted_28$3)
                                  ]))
                                }), 128))
                              ])
                            ]),
                            _: 1
                          }))
                        : (_openBlock$6(), _createBlock$6(_component_v_alert, {
                            key: 1,
                            type: "info",
                            variant: "tonal",
                            density: "compact",
                            class: "ma-2"
                          }, {
                            default: _withCtx$4(() => [
                              _createTextVNode$4(_toDisplayString$4(isFiltered.value ? '没有符合筛选条件的记录。' : '暂无转存或下载记录。'), 1)
                            ]),
                            _: 1
                          }))
                    ])
                  ])
                ], 64))
              : _createCommentVNode$4("", true)
          ], 512)
        ]),
        _: 1
      })
    ]),
    _: 1
  }))
}
}

};

const {toDisplayString:_toDisplayString$3,createElementVNode:_createElementVNode$3,createTextVNode:_createTextVNode$3,resolveComponent:_resolveComponent$3,withCtx:_withCtx$3,openBlock:_openBlock$5,createBlock:_createBlock$5,createCommentVNode:_createCommentVNode$3,createVNode:_createVNode$3,normalizeStyle:_normalizeStyle$2,createElementBlock:_createElementBlock$3,unref:_unref$1,renderList:_renderList$3,Fragment:_Fragment$3,normalizeClass:_normalizeClass$3} = await importShared('vue');


const _hoisted_1$3 = { class: "detail-header-bar" };
const _hoisted_2$3 = { class: "d-flex flex-wrap align-center ga-2" };
const _hoisted_3$3 = { class: "card-title-text ml-1" };
const _hoisted_4$3 = { class: "d-flex flex-wrap align-center ga-2" };
const _hoisted_5$3 = { class: "detail-poster" };
const _hoisted_6$3 = ["src"];
const _hoisted_7$3 = {
  key: 1,
  class: "d-flex align-center justify-center text-h3 font-weight-bold text-medium-emphasis",
  style: {"width":"100%","height":"100%"}
};
const _hoisted_8$3 = { class: "poster-badge-tl" };
const _hoisted_9$3 = ["title"];
const _hoisted_10$3 = {
  key: 4,
  class: "poster-badge-bl",
  style: {"color":"rgba(248, 250, 252, 0.92)"},
  title: "媒体库暂无已入库集数"
};
const _hoisted_11$2 = ["title"];
const _hoisted_12$2 = { class: "d-flex flex-wrap align-center ga-2" };
const _hoisted_13$2 = { style: {"font-size":"20px","font-weight":"700","color":"var(--mpt-text-1)"} };
const _hoisted_14$2 = { class: "mt-2" };
const _hoisted_15$2 = { class: "detail-meta-strip" };
const _hoisted_16$2 = { key: 0 };
const _hoisted_17$2 = ["href"];
const _hoisted_18$2 = { key: 1 };
const _hoisted_19$2 = ["href"];
const _hoisted_20$2 = { key: 2 };
const _hoisted_21$2 = {
  key: 0,
  class: "mb-3",
  style: {"display":"inline-block","vertical-align":"middle","margin-right":"16px"}
};
const _hoisted_22$2 = { class: "season-tabs" };
const _hoisted_23$2 = {
  key: 0,
  class: "text-caption text-medium-emphasis px-2"
};
const _hoisted_24$2 = {
  key: 1,
  class: "text-caption text-medium-emphasis mb-3"
};
const _hoisted_25$2 = {
  key: 2,
  class: "mb-3",
  style: {"width":"100%"}
};
const _hoisted_26$2 = { class: "ep-bar" };
const _hoisted_27$2 = ["onClick"];
const _hoisted_28$2 = {
  key: 3,
  class: "d-flex flex-wrap align-center ga-4 mb-2 text-caption text-medium-emphasis"
};
const _hoisted_29$2 = { key: 0 };
const _hoisted_30$2 = { key: 1 };
const _hoisted_31$2 = { key: 2 };
const _hoisted_32$2 = {
  key: 4,
  class: "ep-wall"
};
const _hoisted_33$2 = ["onClick"];
const _hoisted_34$2 = {
  key: 0,
  class: "text-body-2 text-medium-emphasis"
};
const _hoisted_35$2 = {
  key: 6,
  class: "d-flex align-center ga-2 mt-3 px-3 py-2 rounded-lg text-body-2",
  style: {"background":"var(--mpt-w-0024)","border":"1px solid var(--mpt-w-007)","color":"var(--mpt-text-2)"}
};
const _hoisted_36$2 = {
  key: 0,
  style: {"width":"100%","overflow":"auto"}
};
const _hoisted_37$2 = {
  class: "font-weight-medium text-no-wrap",
  style: {"width":"calc(15% + 40px)","padding":"0 10px"}
};
const _hoisted_38$2 = {
  key: 0,
  class: "mpt-ep-total",
  style: {"color":"var(--mpt-text-3)","float":"right"}
};
const _hoisted_39$2 = {
  class: "text-center text-no-wrap",
  style: {"width":"11%","padding":"0 8px"}
};
const _hoisted_40$2 = {
  class: "text-center text-no-wrap font-weight-medium",
  style: {"width":"14%","padding":"0 8px"}
};
const _hoisted_41$2 = { style: {"padding":"4px 2px","font-size":"13px","line-height":"1.7","white-space":"pre-line"} };
const _hoisted_42$2 = {
  class: "text-center text-no-wrap",
  style: {"width":"23%","padding":"0 8px"}
};
const _hoisted_43$2 = { key: 0 };
const _hoisted_44$2 = { style: {"padding":"4px 2px","min-width":"240px"} };
const _hoisted_45$2 = { style: {"color":"var(--mpt-text-3)","flex-shrink":"0"} };
const _hoisted_46$2 = { style: {"padding":"4px 2px","min-width":"240px","font-size":"13px","line-height":"1.7","white-space":"normal","word-break":"break-word"} };
const _hoisted_47$2 = {
  class: "text-center text-medium-emphasis rec-reason-td",
  style: {"width":"calc(26% - 40px)","padding":"0 8px","white-space":"pre-line"}
};
const _hoisted_48$2 = {
  key: 0,
  style: { color: 'var(--mpt-gold)', fontWeight: '600' }
};
const _hoisted_49$2 = { key: 0 };
const _hoisted_50$1 = { class: "rec-reason-short" };
const _hoisted_51$1 = { class: "rec-reason-full" };
const _hoisted_52$1 = { style: {"padding":"4px 2px","min-width":"240px","font-size":"13px","line-height":"1.7","white-space":"normal","word-break":"break-word"} };
const _hoisted_53$1 = { class: "d-flex align-center ga-2 mt-3 px-3 py-2 rounded-lg last-status-row" };
const _hoisted_54$1 = { class: "text-caption text-medium-emphasis" };

const {computed: computed$3,onMounted: onMounted$3,ref: ref$5,watch: watch$1} = await importShared('vue');


const _sfc_main$6 = {
  __name: 'ShowDetail',
  props: {
  show: {},
  snapshot: {},
  api: {},
  onBack: { type: Function },
  onNotice: { type: Function },
  onActionStart: { type: Function },
  onRefresh: { type: Function },
  onProtectChange: { type: Function }
},
  setup(__props) {

const props = __props;

const stateMap = posterStateMap;
const sid = computed$3(() => props.show.sid);
const title = computed$3(() => String(props.show.title || sid.value || ''));
const st = computed$3(() => String(props.show.state || ''));
const seasonN = computed$3(() => Number(props.show.season || 1));
const isMovie = computed$3(() => String(props.show.kind || '') === 'movie');
const movieIn = computed$3(() => !!props.show.movie_obtained);
const poster = computed$3(() => String(props.show.poster || '').trim());
const mon = computed$3(() => props.show.monitor || {});
const nextChk = computed$3(() => {
  const n = String(mon.value.next || '—');
  return mon.value.overdue ? `${n}（过期）` : n
});
const lastChk = computed$3(() => String(mon.value.last || '—'));
// 2.4.51（老板 22:30）：后端 status_text 为准；旧快照无此字段时按 enabled/status/overdue 兜底推导，不再满屏「未知」。
const monStatusText = computed$3(() => {
  const t = String(mon.value.status_text || '').trim();
  if (t) return t
  if (!mon.value || !Object.keys(mon.value).length) return '未关联 TTD 订阅'
  if (mon.value.enabled === false) return '已停用'
  if (mon.value.overdue) return '监控中 · 检查已过期'
  if (mon.value.status === 'success') return '监控中 · 上次有更新'
  if (mon.value.status === 'no_update') return '监控中 · 上次无更新'
  return '监控中'
});
const seasons = ref$5([]);
const embyUrl = ref$5('');
const seasonsLoading = ref$5(false);
const selectedSeason = ref$5(null);
let seasonsSeq = 0;
async function loadSeasons() {
  const seq = ++seasonsSeq;
  const wantSid = sid.value;
  seasonsLoading.value = true;
  try {
    const data = await props.api.post('/show_seasons', { sid: wantSid });
    if (seq !== seasonsSeq || wantSid !== sid.value) return
    // 2.5.16：后端 emby_url 若是内网/回环 host（emby_public_host 默认值脱敏误伤），
    // 前端按浏览器当前 hostname 派生，与 TTD 深链同口径；显式配置的真实 host 不动。
    embyUrl.value = rewriteInnerHost(String(data?.emby_url || ''));
    if (isMovie.value) return
    const list = Array.isArray(data?.seasons) ? data.seasons : [];
    seasons.value = list;
    if (list.length && !list.some((s) => s.season === (selectedSeason.value ?? seasonN.value))) {
      selectedSeason.value = seasonN.value;
    }
  } catch (e) {
    if (seq !== seasonsSeq) return
    seasons.value = [];
    props.onNotice?.(e instanceof Error ? e.message : '季列表加载失败', false);
  } finally {
    if (seq === seasonsSeq) seasonsLoading.value = false;
  }
}
onMounted$3(loadSeasons);
watch$1(sid, () => {
  seasons.value = [];
  embyUrl.value = '';
  selectedSeason.value = null;
  loadSeasons();
});
const displaySeason = computed$3(() => selectedSeason.value ?? seasonN.value);
// 2.4.26（F-M3）：与 PosterWall 同口径的季前缀——多季带 S 前缀（S03，季号补 0 到两位），单季为空。
// seasons_total 是快照 show 对象的 TMDB 季数字段（PosterWall 同款判定）；若快照缺失，
// 以 /show_seasons 拉回的季列表长度兜底（>1 即多季）。“库”角标与 title 同步用它。
const seasonPrefix = computed$3(() => {
  const multi = Number(props.show.seasons_total || 0) > 1 || seasons.value.length > 1;
  return multi ? `S${String(displaySeason.value).padStart(2, '0')}` : ''
});
const seasonView = computed$3(() => {
  const sel = selectedSeason.value ?? seasonN.value;
  const found = seasons.value.find((s) => s.season === sel);
  if (!found) return null
  return {
    have_list: found.have_list,
    emby_missing_list: found.missing_list,
    missing_list: found.missing_list,
    unaired_list: found.unaired_list,
    unaired_eps: found.unaired_list.length,
    emby_aired_total: found.max_aired,
    emby_missing_total: found.missing_list.length,
    emby_have_total: found.have_list.length,
    have_eps: found.have_list.length,
    missing_eps: found.missing_list.length,
    range_eps: found.max_aired,
    total: found.total,
    max_aired: found.max_aired,
    latest_air_date: found.latest_air_date,
    next_ep: found.next_ep,
    next_air_date: found.next_air_date,
    air_dates: found.air_dates || {},
    start: 1
  }
});
const view = computed$3(() => seasonView.value ?? props.show);
const rawHaveSet = computed$3(
  () => new Set((view.value.have_list || []).map((x) => Number(x)).filter((n) => Number.isFinite(n)))
);
const missList = computed$3(() => {
  const src = view.value.emby_missing_list !== null && view.value.emby_missing_list !== undefined ? view.value.emby_missing_list : view.value.missing_list || [];
  return src.map((x) => Number(x)).filter((n) => Number.isFinite(n))
});
const missSet = computed$3(() => new Set(missList.value));
const unairedSet = computed$3(
  () => new Set((view.value.unaired_list || []).map((x) => Number(x)).filter((n) => Number.isFinite(n)))
);
const pendingEmbySet = computed$3(() => new Set([...rawHaveSet.value].filter((e) => missSet.value.has(e))));
const haveSet = computed$3(() => {
  if (view.value.emby_aired_total !== null && view.value.emby_aired_total !== undefined && view.value.emby_missing_list !== null && view.value.emby_missing_list !== undefined && rangeN.value > 0) {
    const s = new Set();
    for (let e = 1; e <= rangeN.value; e++) if (!missSet.value.has(e)) s.add(e);
    for (const e of rawHaveSet.value) if (!missSet.value.has(e)) s.add(e);
    return s
  }
  return new Set([...rawHaveSet.value].filter((e) => !missSet.value.has(e)))
});
const haveN = computed$3(() => {
  if (view.value.emby_aired_total !== null && view.value.emby_aired_total !== undefined && view.value.emby_missing_list !== null && view.value.emby_missing_list !== undefined && rangeN.value > 0) {
    let n = 0;
    for (let e = 1; e <= rangeN.value; e++) if (haveSet.value.has(e)) n++;
    return n
  }
  return view.value.emby_have_total !== null && view.value.emby_have_total !== undefined ? Number(view.value.emby_have_total) : Number(view.value.have_eps || 0)
});
const rangeN = computed$3(
  () => view.value.emby_aired_total !== null && view.value.emby_aired_total !== undefined ? Number(view.value.emby_aired_total) : Number(view.value.range_eps || 0)
);
const missN = computed$3(() => {
  if (view.value.emby_aired_total !== null && view.value.emby_aired_total !== undefined && view.value.emby_missing_list !== null && view.value.emby_missing_list !== undefined && rangeN.value > 0) {
    let n = 0;
    for (let e = 1; e <= rangeN.value; e++) if (missSet.value.has(e)) n++;
    return n
  }
  return view.value.emby_missing_total !== null && view.value.emby_missing_total !== undefined ? Number(view.value.emby_missing_total) : Number(view.value.missing_eps || 0)
});
const unairedN = computed$3(() => Number(view.value.unaired_eps || 0));
const startEp = computed$3(() => Number(view.value.start || 1));
const totalEp = computed$3(() => Number(view.value.total || 0));
const pct = computed$3(
  () => rangeN.value > 0 ? Math.max(0, Math.min(missN.value > 0 ? 99 : 100, Math.floor(haveN.value * 100 / rangeN.value))) : 100
);
const wbPct = computed$3(() => {
  // 2.4.87：季视图 view 无 transferred/confirmed 字段恒 0，
  // 与上方数值同口径用整剧 props.show。
  const tr = Number(props.show.transferred_eps || 0);
  const cf = Number(props.show.confirmed_eps || 0);
  if (tr <= 0) return 0
  return Math.max(0, Math.min(100, Math.floor(cf * 100 / tr)))
});
const latestAir = computed$3(() => latestAirDate(view.value));
const maxAired = computed$3(() => latestAir.value[0]);
const latestAirD = computed$3(() => latestAir.value[1]);
const nextAir = computed$3(() => nextAirDate(view.value));
const nextEp = computed$3(() => nextAir.value[0]);
const nextAirD = computed$3(() => nextAir.value[1]);
const airDates = computed$3(() => view.value.air_dates || {});
const maxHave = computed$3(() => {
  const nums = [...haveSet.value];
  return nums.length ? Math.max(...nums) : 0
});
const planSub = computed$3(() => {
  if (maxAired.value && latestAirD.value) {
    return `最新 E${maxAired.value}（${latestAirD.value}）` + (nextAirD.value ? ` · 下集 ${nextAirD.value}` : ` · 共 ${totalEp.value} 集`)
  }
  if (maxAired.value) return `已播至 E${maxAired.value} · 计划至 E${totalEp.value}`
  return `计划范围 E${startEp.value}-E${totalEp.value}`
});
const catText = computed$3(() => {
  const kind = String(props.show.kind || '');
  return kind === 'movie' ? '电影' : kind === 'tv' ? '剧集' : `S${displaySeason.value}`
});
const topR = computed$3(() => posterTopBadge({ state: st.value, isMovie: isMovie.value, missN: missN.value, unairedN: unairedN.value }));
const heroHint = computed$3(
  () => isMovie.value ? `电影 · ${movieIn.value ? '已入库' : '未入库'}` : missN.value ? `缺 ${missN.value} 集` : ''
);
const heroHintColor = computed$3(
  () => isMovie.value ? movieIn.value ? 'success' : 'warning' : missN.value ? 'warning' : 'success'
);
const epEnd = computed$3(() => {
  const haveMax = haveSet.value.size ? Math.max(...haveSet.value) : 0;
  const missMax = missSet.value.size ? Math.max(...missSet.value) : 0;
  return Math.max(totalEp.value, rangeN.value, haveMax, missMax)
});
// 2.4.14：分段进度条分母——本季总数与三段之和取大，防止三段之和偶超总数时溢出条外。
const epBarTotal = computed$3(() => Math.max(epEnd.value, haveN.value + missN.value + unairedN.value));
function epStateOf(epNo) {
  if (missSet.value.has(epNo)) {
    const lbl = pendingEmbySet.value.has(epNo) ? '已播缺集（待 Emby 入库）' : '已播缺集';
    return { code: 'miss', bg: 'rgba(217, 119, 6, 0.22)', bd: '1px solid rgba(245, 158, 11, 0.78)', fg: 'var(--mpt-gold)', lbl }
  }
  if (haveSet.value.has(epNo)) {
    // 2.4.15：已入库药丸改空心（底透明，只剩绿描边绿字）；缺集仍实色填充以突出。
    return { code: 'have', bg: 'transparent', bd: '1px solid rgba(16, 185, 129, 0.55)', fg: 'var(--mpt-green)', lbl: '已入库' }
  }
  if (unairedSet.value.has(epNo)) {
    return { code: 'unaired', bg: 'rgba(128, 128, 128, 0.06)', bd: '1px dashed rgba(128, 128, 128, 0.35)', fg: 'rgba(156, 163, 175, 0.85)', lbl: '未播' }
  }
  if (view.value.have_list === null && maxAired.value && epNo > maxAired.value) {
    return { code: 'unaired', bg: 'rgba(128, 128, 128, 0.06)', bd: '1px dashed rgba(128, 128, 128, 0.35)', fg: 'rgba(156, 163, 175, 0.85)', lbl: '未播' }
  }
  return { code: 'have', bg: 'transparent', bd: '1px solid rgba(16, 185, 129, 0.4)', fg: 'var(--mpt-green)', lbl: '已入库' }
}
const epTiles = computed$3(() => {
  const end = epEnd.value;
  if (end <= 0) return []
  const runs = [];
  let cur = epStateOf(1);
  let a = 1;
  let b = 1;
  for (let ep = 2; ep <= end; ep++) {
    const s = epStateOf(ep);
    if (s.code === cur.code) b = ep;
    else {
      runs.push({ a, b, st: cur });
      cur = s;
      a = ep;
      b = ep;
    }
  }
  runs.push({ a, b, st: cur });
  return runs.map(({ a: ra, b: rb, st: s }) => {
    const cnt = rb - ra + 1;
    const label = ra === rb ? `E${ra}` : `E${ra}–E${rb} · ${cnt}集`;
    const dA = airDates.value[String(ra)] || '';
    const dZ = airDates.value[String(rb)] || '';
    const dTip = dA && dZ && ra !== rb && dA !== dZ ? ` · ${dA}~${dZ}` : dA || dZ ? ` · ${dA || dZ}` : '';
    const tip = `S${String(displaySeason.value).padStart(2, '0')} ${ra === rb ? `E${ra}` : `E${ra}–E${rb}`}（共 ${cnt} 集）· ${s.lbl}${dTip}`;
    return { a: ra, b: rb, label, tip, bg: s.bg, bd: s.bd, fg: s.fg, code: s.code }
  })
});
// 2.4.26（U-S3）：集墙段提示改点击展开（手机无 hover，title 不可达）——点分段条/集块显示该段说明，再点同一段收起。
const epTip = ref$5('');
function toggleEpTip(t) {
  const tip = String((t && t.tip) || '');
  epTip.value = epTip.value === tip ? '' : tip;
}
const movieSids = computed$3(() => movieSets(props.snapshot.shows).sids);
const movieTitles = computed$3(() => movieSets(props.snapshot.shows).titles);
// 2.4.26（F-S2/F-S9）：记录归一化已抽 helpers.js normalizeRecord（以 RecordsCard 版为准，含 source_cat/sub 预拆）；
// 此处只传本剧的 title/sid/poster 回退（RecordsCard 传 posterByTitle，共用同一入口）。
function normCloudRec(r, fallbackTitle, fallbackSid, fallbackPoster) {
  return normalizeRecord(r, 'cloud', { title: fallbackTitle, sid: fallbackSid, poster: fallbackPoster })
}
function normPtRec(r, fallbackTitle, fallbackSid, fallbackPoster) {
  return normalizeRecord(r, 'pt', { title: fallbackTitle, sid: fallbackSid, poster: fallbackPoster })
}
const recs = computed$3(() => {
  const bTitle = title.value;
  const bPoster = poster.value;
  const bSid = sid.value;
  const matches = (r) => {
    const rSid = r.sid;
    if (bSid !== null && bSid !== undefined && rSid !== null && rSid !== undefined && String(rSid) === String(bSid)) return true
    const rTitle = String(r.title || '').trim();
    return !!bTitle && !!rTitle && rTitle === bTitle
  };
  const cands = [];
  for (const r of props.show.recent_transfers || []) {
    if (!r || typeof r !== 'object') continue
    cands.push(normCloudRec(r, bTitle, bSid, bPoster));
  }
  for (const r of props.snapshot.recent_transfers || []) {
    if (r && typeof r === 'object' && matches(r)) cands.push(normCloudRec(r, bTitle, bSid, bPoster));
  }
  for (const r of props.snapshot.recent_downloads || []) {
    if (r && typeof r === 'object' && matches(r)) cands.push(normPtRec(r, bTitle, bSid, bPoster));
  }
  const seen = new Map();
  const out = [];
  for (const nr of cands) {
    const dk = [
      String(nr.channel || ''),
      String(nr.eps || '').trim(),
      String(nr.at_raw || '').slice(0, 16) || String(nr.at || '').trim(),
      String(nr.status || '').trim(),
      String(nr.source || '').trim()
    ].join('|');
    const prev = seen.get(dk);
    if (prev) {
      if (prev.points === null || prev.points === undefined) prev.points = nr.points;
      for (const fk of ['resolution', 'quality', 'size', 'reason', 'error_msg', 'downloader', 'torrent_name']) {
        if (!prev[fk] && nr[fk]) prev[fk] = nr[fk];
      }
      if (!prev.is_failed && nr.is_failed) prev.is_failed = true;
      continue
    }
    seen.set(dk, nr);
    out.push(nr);
  }
  out.sort((a, b) => (parseRecTime(b.at_raw || b.at) || 0) - (parseRecTime(a.at_raw || a.at) || 0));
  const rows = out.slice(0, 15);
  // 2.4.26（F-S5）：行级派生字段一次算好（集数/来源色/画质/悬浮窗/状态样式/原因全文），模板不再反复调同一表达式；
  // computed 派生，响应性不变。
  for (const nr of rows) {
    nr._eps = normRecEps(nr, movieSids.value, movieTitles.value);
    nr._epsShort = shortEps(nr._eps);
    nr._epsCount = countEps(nr._eps);
    nr._srcParts = splitSource(nr.source, nr.source_cat, nr.source_sub);
    nr._srcColors = sourceColors(nr._srcParts.cat, nr._srcParts.sub);
    nr._originTip = originTip(nr);
    nr._qual = showQual(nr);
    nr._qualTip = showQualTip(nr);
    nr._statusText = normStatusText(nr.status);
    nr._statusStyle = statusBadgeStyle(nr._statusText, !!nr.is_failed);
    nr._reasonFull = nr.warn
      ? (nr.warn + ((nr.reason || nr.error_msg) ? ' · ' + String(nr.reason || nr.error_msg) : ''))
      : String(nr.reason || nr.error_msg || '');
  }
  return rows
});
function recKey(r) {
  return `${r.channel}|${r.title}|${r.eps}|${r.at_raw}|${r.status}|${r.source}`
}
// 2.4.38：画质格/悬浮窗统一走 helpers qualAndTip（与 RecordsCard 同口径）。
function showQual(r) { return qualAndTip(r).qual }
function showQualTip(r) { return qualAndTip(r).tip }
const detailBusy = ref$5({ search: false, confirm: false, protect: false });
// 洗版保护状态：快照 wash_protected（后端现读下发）为准，切换后本地乐观覆盖，
// 切剧重置。匹配口径同后端：tmdb_id+类型主键，无 tmdb 退标题+年份+类型。
const washProtectOverride = ref$5(null);
watch$1(sid, () => { washProtectOverride.value = null; });
const washProtected = computed$3(() => {
  if (washProtectOverride.value !== null) return washProtectOverride.value
  const kind = isMovie.value ? 'movie' : 'tv';
  const list = Array.isArray(props.snapshot?.wash_protected) ? props.snapshot.wash_protected : [];
  return list.some((entry) => {
    if ((entry.kind || 'tv') !== kind) return false
    if (props.show.tmdb_id && entry.tmdb_id) return String(entry.tmdb_id) === String(props.show.tmdb_id)
    return String(entry.title || '').trim().toLowerCase() === title.value.trim().toLowerCase()
      && String(entry.year || '') === String(props.show.year || '')
  })
});
async function onToggleWashProtect() {
  const target = !washProtected.value;
  detailBusy.value.protect = true;
  try {
    const data = await props.api.post('/wash_protect', {
      tmdb_id: props.show.tmdb_id || null, kind: isMovie.value ? 'movie' : 'tv',
      title: title.value, year: props.show.year || null, protected: target
    });
    washProtectOverride.value = target;
    if (Array.isArray(data?.protected_list) && typeof props.onProtectChange === 'function') {
      props.onProtectChange(data.protected_list);
    }
    if (typeof props.onNotice === 'function') {
      props.onNotice(data?.message || (target
        ? `已开启洗版保护：《${title.value}》归入洗版排除类，全部列表显示、默认跳过`
        : `已取消洗版保护：《${title.value}》恢复正常显示与洗版`), true);
    }
  } catch (e) {
    if (typeof props.onNotice === 'function') props.onNotice(e instanceof Error ? e.message : '洗版保护切换失败', false);
  } finally {
    detailBusy.value.protect = false;
  }
}
// v2.2.84：补搜区双选项——点「MP搜索」「TTD搜索」直接跳到该资源搜索到的资源页面。
// 2.4.26（F-S1）：跳转构造已抽 helpers.js（mpSearchUrl/ttdSearchUrl），此处只传参。
function mpSearchUrlDetail() {
  return mpSearchUrl(title.value, isMovie.value, (typeof window !== 'undefined' && window.location && window.location.origin) || '')
}
function ttdSearchUrlDetail() {
  const cfg = (props.snapshot && props.snapshot.quick_config) || {};
  return ttdSearchUrl({ title: title.value, tmdbId: (props.show && props.show.tmdb_id) || '', isMovie: isMovie.value, ttdBase: cfg.ttd_base || '' })
}
function gotoMpSearch() {
  const u = mpSearchUrlDetail();
  if (u) window.open(u, '_blank', 'noopener,noreferrer');
  else props.onNotice('无法生成 MP 搜索链接', false);
}
function gotoTtdSearch() {
  const u = ttdSearchUrlDetail();
  if (u) window.open(u, '_blank', 'noopener,noreferrer');
  else props.onNotice('未配置 TTD 地址，无法跳转', false);
}
// v2.3.20：详情页动作走进行中状态栏（蓝底 + 进度），完成后才变绿/变红；老前端没传 onActionStart 时回退到普通通知。
function startAction(action, message) {
  if (typeof props.onActionStart === 'function') props.onActionStart(action, message);
  else if (typeof props.onNotice === 'function') props.onNotice(message, true);
}
async function onSearchMissing() {
  detailBusy.value.search = true;
  try {
    await props.api.post('/search_missing', { subscribe_id: sid.value, stay_detail: true });
    startAction(isMovie.value ? '一次性搜索' : '补搜缺集', isMovie.value ? `已开始为电影《${title.value}》执行一次性搜索，完成后发通知` : `已开始为《${title.value}》补搜网盘缺集，完成后发通知`);
  } catch (e) {
    props.onNotice(e instanceof Error ? e.message : '补搜失败', false);
  } finally {
    detailBusy.value.search = false;
  }
}
async function onConfirm() {
  detailBusy.value.confirm = true;
  try {
    await props.api.post('/confirm_transferred', { subscribe_id: sid.value, stay_detail: true });
    startAction('确认回写', '已开始确认回写（后台执行），完成后发通知');
  } catch (e) {
    props.onNotice(e instanceof Error ? e.message : '确认回写失败', false);
  } finally {
    detailBusy.value.confirm = false;
  }
}

return (_ctx, _cache) => {
  const _component_v_chip = _resolveComponent$3("v-chip");
  const _component_v_btn = _resolveComponent$3("v-btn");
  const _component_v_col = _resolveComponent$3("v-col");
  const _component_v_row = _resolveComponent$3("v-row");
  const _component_v_card_text = _resolveComponent$3("v-card-text");
  const _component_v_card = _resolveComponent$3("v-card");
  const _component_v_icon = _resolveComponent$3("v-icon");
  const _component_v_spacer = _resolveComponent$3("v-spacer");
  const _component_v_card_title = _resolveComponent$3("v-card-title");
  const _component_v_alert = _resolveComponent$3("v-alert");
  const _component_v_tooltip = _resolveComponent$3("v-tooltip");
  const _component_v_table = _resolveComponent$3("v-table");

  return (_openBlock$5(), _createElementBlock$3("div", null, [
    _createVNode$3(_component_v_card, { class: "mb-4 plugin-card" }, {
      default: _withCtx$3(() => [
        _createElementVNode$3("div", _hoisted_1$3, [
          _createElementVNode$3("div", _hoisted_2$3, [
            _createElementVNode$3("span", _hoisted_3$3, "《" + _toDisplayString$3(title.value) + "》", 1),
            (heroHint.value)
              ? (_openBlock$5(), _createBlock$5(_component_v_chip, {
                  key: 0,
                  size: "small",
                  variant: "outlined",
                  color: heroHintColor.value
                }, {
                  default: _withCtx$3(() => [
                    _createTextVNode$3(_toDisplayString$3(heroHint.value), 1)
                  ]),
                  _: 1
                }, 8, ["color"]))
              : _createCommentVNode$3("", true)
          ]),
          _createElementVNode$3("div", _hoisted_4$3, [
            _createVNode$3(_component_v_btn, {
              size: "small",
              variant: "outlined",
              rounded: "lg",
              "prepend-icon": "mdi-movie-search-outline",
              onClick: gotoMpSearch
            }, {
              default: _withCtx$3(() => [...(_cache[1] || (_cache[1] = [
                _createTextVNode$3("MP搜索", -1)
              ]))]),
              _: 1
            }),
            _createVNode$3(_component_v_btn, {
              size: "small",
              variant: "outlined",
              rounded: "lg",
              "prepend-icon": "mdi-cloud-search-outline",
              onClick: gotoTtdSearch
            }, {
              default: _withCtx$3(() => [...(_cache[2] || (_cache[2] = [
                _createTextVNode$3("TTD搜索", -1)
              ]))]),
              _: 1
            }),
            _createVNode$3(_component_v_btn, {
              size: "small",
              variant: "outlined",
              rounded: "lg",
              "prepend-icon": "mdi-magnify-plus-outline",
              loading: detailBusy.value.search,
              disabled: detailBusy.value.search,
              onClick: onSearchMissing
            }, {
              default: _withCtx$3(() => [...(_cache[3] || (_cache[3] = [
                _createTextVNode$3("补搜缺集", -1)
              ]))]),
              _: 1
            }, 8, ["loading", "disabled"]),
            _createVNode$3(_component_v_btn, {
              size: "small",
              variant: "outlined",
              rounded: "lg",
              "prepend-icon": "mdi-check-all",
              loading: detailBusy.value.confirm,
              disabled: detailBusy.value.confirm,
              onClick: onConfirm
            }, {
              default: _withCtx$3(() => [...(_cache[4] || (_cache[4] = [
                _createTextVNode$3("确认回写", -1)
              ]))]),
              _: 1
            }, 8, ["loading", "disabled"]),
            _createVNode$3(_component_v_btn, {
              size: "small",
              rounded: "lg",
              variant: washProtected.value ? 'elevated' : 'outlined',
              color: washProtected.value ? 'success' : undefined,
              style: _normalizeStyle$2(washProtected.value ? '' : 'color: var(--mpt-text-3); border-color: var(--mpt-w-016)'),
              "prepend-icon": washProtected.value ? 'mdi-shield-check' : 'mdi-shield-outline',
              loading: detailBusy.value.protect,
              disabled: detailBusy.value.protect,
              title: washProtected.value ? '已归入洗版排除·洗版保护类，点击取消保护' : '点一下归入洗版排除·洗版保护类，全部列表显示、默认跳过',
              onClick: onToggleWashProtect
            }, {
              default: _withCtx$3(() => [
                _createTextVNode$3(_toDisplayString$3(washProtected.value ? '已洗版保护' : '洗版保护'), 1)
              ]),
              _: 1
            }, 8, ["variant", "color", "style", "prepend-icon", "loading", "disabled", "title"]),
            _createVNode$3(_component_v_btn, {
              size: "small",
              variant: "outlined",
              rounded: "lg",
              color: "success",
              "prepend-icon": "mdi-arrow-left",
              onClick: __props.onBack
            }, {
              default: _withCtx$3(() => [...(_cache[5] || (_cache[5] = [
                _createTextVNode$3("返回首页", -1)
              ]))]),
              _: 1
            }, 8, ["onClick"])
          ])
        ]),
        _createVNode$3(_component_v_card_text, null, {
          default: _withCtx$3(() => [
            _createVNode$3(_component_v_row, { align: "center" }, {
              default: _withCtx$3(() => [
                _createVNode$3(_component_v_col, {
                  cols: "12",
                  sm: "4",
                  md: "3",
                  lg: "2"
                }, {
                  default: _withCtx$3(() => [
                    _createElementVNode$3("div", _hoisted_5$3, [
                      (poster.value)
                        ? (_openBlock$5(), _createElementBlock$3("img", {
                            key: 0,
                            src: poster.value,
                            loading: "lazy",
                            decoding: "async",
                            style: {"width":"100%","height":"100%","object-fit":"cover","display":"block"},
                            onError: _cache[0] || (_cache[0] = $event => ($event.target.style.display = 'none'))
                          }, null, 40, _hoisted_6$3))
                        : (_openBlock$5(), _createElementBlock$3("div", _hoisted_7$3, _toDisplayString$3(title.value.slice(0, 1) || '?'), 1)),
                      _createElementVNode$3("div", _hoisted_8$3, _toDisplayString$3(catText.value), 1),
                      (topR.value)
                        ? (_openBlock$5(), _createElementBlock$3("div", {
                            key: 2,
                            class: "poster-badge-tr",
                            style: _normalizeStyle$2({ background: topR.value[1], color: topR.value[2] })
                          }, _toDisplayString$3(topR.value[0]), 5))
                        : _createCommentVNode$3("", true),
                      (maxHave.value > 0)
                        ? (_openBlock$5(), _createElementBlock$3("div", {
                            key: 3,
                            class: "poster-badge-bl",
                            title: `媒体库最新一集：${seasonPrefix.value}E${maxHave.value}`
                          }, "库 " + _toDisplayString$3(seasonPrefix.value) + "E" + _toDisplayString$3(maxHave.value), 9, _hoisted_9$3))
                        : (totalEp.value > 0)
                          ? (_openBlock$5(), _createElementBlock$3("div", _hoisted_10$3, "未入库"))
                          : _createCommentVNode$3("", true),
                      (maxAired.value > maxHave.value)
                        ? (_openBlock$5(), _createElementBlock$3("div", {
                            key: 5,
                            class: "poster-badge-br",
                            style: { color: 'var(--mpt-gold)' },
                            title: `TMDB 最新已播：E${maxAired.value}`
                          }, "新 E" + _toDisplayString$3(maxAired.value), 9, _hoisted_11$2))
                        : _createCommentVNode$3("", true)
                    ])
                  ]),
                  _: 1
                }),
                _createVNode$3(_component_v_col, {
                  cols: "12",
                  sm: "8",
                  md: "9",
                  lg: "10"
                }, {
                  default: _withCtx$3(() => [
                    _createElementVNode$3("div", _hoisted_12$2, [
                      _createElementVNode$3("span", _hoisted_13$2, "《" + _toDisplayString$3(title.value) + "》", 1),
                      _createVNode$3(_component_v_chip, {
                        size: "small",
                        variant: "outlined"
                      }, {
                        default: _withCtx$3(() => [
                          _createTextVNode$3(_toDisplayString$3(isMovie.value ? '电影' : `第 ${displaySeason.value} 季`), 1)
                        ]),
                        _: 1
                      }),
                      _createVNode$3(_component_v_chip, {
                        size: "small",
                        variant: "outlined",
                        color: st.value === 'R' ? 'success' : undefined
                      }, {
                        default: _withCtx$3(() => [
                          _createTextVNode$3(_toDisplayString$3(_unref$1(stateMap)[st.value] || st.value || '—'), 1)
                        ]),
                        _: 1
                      }, 8, ["color"]),
                      (maxAired.value && latestAirD.value)
                        ? (_openBlock$5(), _createBlock$5(_component_v_chip, {
                            key: 0,
                            size: "small",
                            variant: "outlined",
                            color: "primary"
                          }, {
                            default: _withCtx$3(() => [
                              _createTextVNode$3("最新集 E" + _toDisplayString$3(maxAired.value) + " · " + _toDisplayString$3(latestAirD.value), 1)
                            ]),
                            _: 1
                          }))
                        : (latestAirD.value)
                          ? (_openBlock$5(), _createBlock$5(_component_v_chip, {
                              key: 1,
                              size: "small",
                              variant: "outlined"
                            }, {
                              default: _withCtx$3(() => [
                                _createTextVNode$3("最新播出 " + _toDisplayString$3(latestAirD.value), 1)
                              ]),
                              _: 1
                            }))
                          : (maxAired.value)
                            ? (_openBlock$5(), _createBlock$5(_component_v_chip, {
                                key: 2,
                                size: "small",
                                variant: "outlined"
                              }, {
                                default: _withCtx$3(() => [
                                  _createTextVNode$3("最新已播 E" + _toDisplayString$3(maxAired.value) + "（播出时间未知）", 1)
                                ]),
                                _: 1
                              }))
                            : _createCommentVNode$3("", true),
                      (nextEp.value && nextAirD.value)
                        ? (_openBlock$5(), _createBlock$5(_component_v_chip, {
                            key: 3,
                            size: "small",
                            variant: "outlined"
                          }, {
                            default: _withCtx$3(() => [
                              _createTextVNode$3("下集 E" + _toDisplayString$3(nextEp.value) + " · " + _toDisplayString$3(nextAirD.value), 1)
                            ]),
                            _: 1
                          }))
                        : _createCommentVNode$3("", true)
                    ]),
                    _createElementVNode$3("div", _hoisted_14$2, [
                      _createElementVNode$3("div", _hoisted_15$2, [
                        _createElementVNode$3("span", null, _toDisplayString$3(monStatusText.value), 1),
                        _cache[9] || (_cache[9] = _createElementVNode$3("span", { style: {"opacity":"0.4"} }, "·", -1)),
                        _createElementVNode$3("span", null, "下次检查 " + _toDisplayString$3(nextChk.value), 1),
                        (__props.show.tmdb_id)
                          ? (_openBlock$5(), _createElementBlock$3("span", _hoisted_16$2, [
                              _cache[6] || (_cache[6] = _createElementVNode$3("span", { style: {"opacity":"0.4","margin-right":"6px"} }, "·", -1)),
                              _createElementVNode$3("a", {
                                href: `https://www.themoviedb.org/${isMovie.value ? 'movie' : 'tv'}/${__props.show.tmdb_id}`,
                                target: "_blank",
                                rel: "noopener noreferrer",
                                style: {"color":"var(--mpt-blue-2)","text-decoration":"none"}
                              }, "TMDB " + _toDisplayString$3(__props.show.tmdb_id) + " ↗", 9, _hoisted_17$2)
                            ]))
                          : _createCommentVNode$3("", true),
                        (embyUrl.value)
                          ? (_openBlock$5(), _createElementBlock$3("span", _hoisted_18$2, [
                              _cache[7] || (_cache[7] = _createElementVNode$3("span", { style: {"opacity":"0.4","margin-right":"6px"} }, "·", -1)),
                              _createElementVNode$3("a", {
                                href: embyUrl.value,
                                target: "_blank",
                                rel: "noopener noreferrer",
                                style: {"color":"var(--mpt-blue-2)","text-decoration":"none"}
                              }, "Emby ↗", 8, _hoisted_19$2)
                            ]))
                          : _createCommentVNode$3("", true),
                        (__props.show.ttd_id)
                          ? (_openBlock$5(), _createElementBlock$3("span", _hoisted_20$2, [
                              _cache[8] || (_cache[8] = _createElementVNode$3("span", { style: {"opacity":"0.4","margin-right":"6px"} }, "·", -1)),
                              _createTextVNode$3(" TTD #" + _toDisplayString$3(__props.show.ttd_id), 1)
                            ]))
                          : _createCommentVNode$3("", true)
                      ])
                    ]),
                    _createVNode$3(_component_v_row, { class: "mt-2" }, {
                      default: _withCtx$3(() => [
                        _createVNode$3(_component_v_col, {
                          cols: "6",
                          sm: "6",
                          md: "3"
                        }, {
                          default: _withCtx$3(() => [
                            _createVNode$3(KpiBox, {
                              label: "已播进度",
                              value: isMovie.value ? (movieIn.value ? '已入库' : '未入库') : `${pct.value}%`,
                              sub: isMovie.value ? '电影' : `已入库 ${haveN.value} / ${rangeN.value} 集`,
                              accent: "var(--mpt-gold)",
                              pct: isMovie.value ? (movieIn.value ? 100 : 0) : pct.value
                            }, null, 8, ["value", "sub", "pct"])
                          ]),
                          _: 1
                        }),
                        _createVNode$3(_component_v_col, {
                          cols: "6",
                          sm: "6",
                          md: "3"
                        }, {
                          default: _withCtx$3(() => [
                            _createVNode$3(KpiBox, {
                              label: "已播缺集",
                              value: isMovie.value ? '—' : `${missN.value} 集`,
                              sub: isMovie.value ? '电影无集数' : (missList.value.length ? _unref$1(fmtEpRanges)(missList.value) : '已播剧集已全部追齐'),
                              accent: isMovie.value ? 'var(--mpt-text-3)' : (missN.value ? 'rgb(var(--v-theme-warning))' : 'rgb(var(--v-theme-success))')
                            }, null, 8, ["value", "sub", "accent"])
                          ]),
                          _: 1
                        }),
                        _createVNode$3(_component_v_col, {
                          cols: "6",
                          sm: "6",
                          md: "3"
                        }, {
                          default: _withCtx$3(() => [
                            _createVNode$3(KpiBox, {
                              label: "待播计划",
                              value: isMovie.value ? '—' : `${unairedN.value} 集`,
                              sub: isMovie.value ? '电影无待播' : planSub.value,
                              accent: "rgb(var(--v-theme-info))"
                            }, null, 8, ["value", "sub"])
                          ]),
                          _: 1
                        }),
                        _createVNode$3(_component_v_col, {
                          cols: "6",
                          sm: "6",
                          md: "3"
                        }, {
                          default: _withCtx$3(() => [
                            _createVNode$3(KpiBox, {
                              label: "转存 / 回写",
                              value: `${__props.show.transferred_eps || 0} / ${__props.show.confirmed_eps || 0}`,
                              sub: `最近检查 ${lastChk.value}`,
                              accent: "rgb(var(--v-theme-success))",
                              pct: wbPct.value
                            }, null, 8, ["value", "sub", "pct"])
                          ]),
                          _: 1
                        })
                      ]),
                      _: 1
                    })
                  ]),
                  _: 1
                })
              ]),
              _: 1
            })
          ]),
          _: 1
        })
      ]),
      _: 1
    }),
    _createVNode$3(_component_v_card, { class: "mb-4 plugin-card" }, {
      default: _withCtx$3(() => [
        _createVNode$3(_component_v_card_title, { class: "d-flex align-center" }, {
          default: _withCtx$3(() => [
            _createVNode$3(_component_v_icon, {
              size: "18",
              class: "mr-2 card-title-icon"
            }, {
              default: _withCtx$3(() => [...(_cache[10] || (_cache[10] = [
                _createTextVNode$3("mdi-grid", -1)
              ]))]),
              _: 1
            }),
            _cache[11] || (_cache[11] = _createElementVNode$3("span", { class: "card-title-text" }, "分集播出与入库状态墙", -1)),
            _createVNode$3(_component_v_spacer),
            _createVNode$3(_component_v_chip, {
              size: "small",
              variant: "outlined"
            }, {
              default: _withCtx$3(() => [
                _createTextVNode$3(_toDisplayString$3(epEnd.value ? `S${displaySeason.value}E1–E${epEnd.value}` : '电影'), 1)
              ]),
              _: 1
            })
          ]),
          _: 1
        }),
        _createVNode$3(_component_v_card_text, null, {
          default: _withCtx$3(() => [
            (!isMovie.value && seasons.value.length >= 1)
              ? (_openBlock$5(), _createElementBlock$3("div", _hoisted_21$2, [
                  _createElementVNode$3("div", _hoisted_22$2, [
                    (_openBlock$5(true), _createElementBlock$3(_Fragment$3, null, _renderList$3(seasons.value, (s) => {
                      return (_openBlock$5(), _createBlock$5(_component_v_btn, {
                        key: s.season,
                        size: "small",
                        rounded: "lg",
                        variant: displaySeason.value === s.season ? 'elevated' : 'outlined',
                        color: (s.missing_list || []).length > 0 ? 'warning' : ((s.unaired_list || []).length > 0 ? 'info' : (displaySeason.value === s.season ? 'primary' : undefined)),
                        onClick: $event => (selectedSeason.value = s.season)
                      }, {
                        default: _withCtx$3(() => [
                          _createTextVNode$3("S" + _toDisplayString$3(s.season) + _toDisplayString$3(Number(s.total || s.max_aired || 0) > 0 ? ' · ' + (s.total || s.max_aired) + '集' : ''), 1)
                        ]),
                        _: 2
                      }, 1032, ["variant", "color", "onClick"]))
                    }), 128)),
                    (seasonsLoading.value)
                      ? (_openBlock$5(), _createElementBlock$3("span", _hoisted_23$2, "加载季列表…"))
                      : _createCommentVNode$3("", true)
                  ])
                ]))
              : (!isMovie.value && seasonsLoading.value)
                ? (_openBlock$5(), _createElementBlock$3("div", _hoisted_24$2, "正在加载全部季…"))
                : _createCommentVNode$3("", true),
            (!isMovie.value && epEnd.value > 0)
              ? (_openBlock$5(), _createElementBlock$3("div", _hoisted_25$2, [
                  _createElementVNode$3("div", _hoisted_26$2, [
                    (_openBlock$5(true), _createElementBlock$3(_Fragment$3, null, _renderList$3(epTiles.value, (t) => {
                      return (_openBlock$5(), _createElementBlock$3("div", {
                        key: `bar-${t.a}-${t.b}`,
                        class: _normalizeClass$3(['ep-bar-seg', t.code === 'miss' ? 'ep-bar-seg-miss' : t.code === 'unaired' ? 'ep-bar-seg-unaired' : 'ep-bar-seg-have']),
                        style: _normalizeStyle$2({ width: ((t.b - t.a + 1) / epBarTotal.value * 100) + '%', cursor: 'pointer' }),
                        onClick: $event => (toggleEpTip(t))
                      }, _toDisplayString$3((t.b - t.a + 1) / epBarTotal.value >= 0.05 ? (t.b - t.a + 1) : ''), 15, _hoisted_27$2))
                    }), 128))
                  ])
                ]))
              : _createCommentVNode$3("", true),
            (!isMovie.value)
              ? (_openBlock$5(), _createElementBlock$3("div", _hoisted_28$2, [
                  (missN.value > 0)
                    ? (_openBlock$5(), _createElementBlock$3("span", _hoisted_29$2, [...(_cache[12] || (_cache[12] = [
                        _createElementVNode$3("span", { style: {"display":"inline-block","width":"10px","height":"10px","border-radius":"3px","background":"rgba(217, 119, 6, 0.22)","border":"1px solid rgba(245, 158, 11, 0.78)","margin-right":"4px","vertical-align":"middle"} }, null, -1),
                        _createTextVNode$3("缺集", -1)
                      ]))]))
                    : _createCommentVNode$3("", true),
                  (haveN.value > 0)
                    ? (_openBlock$5(), _createElementBlock$3("span", _hoisted_30$2, [...(_cache[13] || (_cache[13] = [
                        _createElementVNode$3("span", { style: {"display":"inline-block","width":"10px","height":"10px","border-radius":"3px","background":"rgba(16, 185, 129, 0.16)","border":"1px solid rgba(16, 185, 129, 0.55)","margin-right":"4px","vertical-align":"middle"} }, null, -1),
                        _createTextVNode$3("已入库", -1)
                      ]))]))
                    : _createCommentVNode$3("", true),
                  (unairedN.value > 0)
                    ? (_openBlock$5(), _createElementBlock$3("span", _hoisted_31$2, [...(_cache[14] || (_cache[14] = [
                        _createElementVNode$3("span", { style: {"display":"inline-block","width":"10px","height":"10px","border-radius":"3px","background":"rgba(128, 128, 128, 0.06)","border":"1px dashed rgba(128, 128, 128, 0.35)","margin-right":"4px","vertical-align":"middle"} }, null, -1),
                        _createTextVNode$3("未播", -1)
                      ]))]))
                    : _createCommentVNode$3("", true)
                ]))
              : _createCommentVNode$3("", true),
            (!isMovie.value)
              ? (_openBlock$5(), _createElementBlock$3("div", _hoisted_32$2, [
                  (_openBlock$5(true), _createElementBlock$3(_Fragment$3, null, _renderList$3(epTiles.value, (t) => {
                    return (_openBlock$5(), _createElementBlock$3("div", {
                      key: `${t.a}-${t.b}`,
                      class: "ep-tile",
                      style: _normalizeStyle$2({ background: t.bg, border: t.bd, color: t.fg, cursor: 'pointer' }),
                      onClick: $event => (toggleEpTip(t))
                    }, _toDisplayString$3(t.label), 13, _hoisted_33$2))
                  }), 128)),
                  (!epTiles.value.length)
                    ? (_openBlock$5(), _createElementBlock$3("div", _hoisted_34$2, "暂无分集范围数据"))
                    : _createCommentVNode$3("", true)
                ]))
              : (_openBlock$5(), _createBlock$5(_component_v_alert, {
                  key: 5,
                  type: movieIn.value ? 'success' : 'warning',
                  variant: "tonal",
                  density: "compact"
                }, {
                  default: _withCtx$3(() => [
                    _createTextVNode$3(_toDisplayString$3(movieIn.value ? '电影已完成入库。' : '电影尚未入库，可点击上方「MP搜索」或「TTD搜索」查找资源。'), 1)
                  ]),
                  _: 1
                }, 8, ["type"])),
            (!isMovie.value && epTip.value)
              ? (_openBlock$5(), _createElementBlock$3("div", _hoisted_35$2, [
                  _createVNode$3(_component_v_icon, {
                    size: "16",
                    style: {"color":"var(--mpt-text-3)"}
                  }, {
                    default: _withCtx$3(() => [...(_cache[15] || (_cache[15] = [
                      _createTextVNode$3("mdi-information-outline", -1)
                    ]))]),
                    _: 1
                  }),
                  _createElementVNode$3("span", null, _toDisplayString$3(epTip.value), 1)
                ]))
              : _createCommentVNode$3("", true),
            (!isMovie.value)
              ? (_openBlock$5(), _createElementBlock$3("div", {
                  key: 7,
                  class: "d-flex align-center ga-2 mt-3 px-3 py-2 rounded-lg text-body-2",
                  style: _normalizeStyle$2(missList.value.length ? 'background: rgba(245, 158, 11, 0.08); border: 1px solid rgba(245, 158, 11, 0.25); color: var(--mpt-gold-sub);' : 'background: rgba(16, 185, 129, 0.06); border: 1px solid rgba(16, 185, 129, 0.2); color: var(--mpt-text-1);')
                }, [
                  _createVNode$3(_component_v_icon, {
                    size: "16",
                    style: _normalizeStyle$2({ color: missList.value.length ? 'var(--mpt-gold)' : 'var(--mpt-green)' })
                  }, {
                    default: _withCtx$3(() => [
                      _createTextVNode$3(_toDisplayString$3(missList.value.length ? 'mdi-alert-circle-outline' : 'mdi-check-circle-outline'), 1)
                    ]),
                    _: 1
                  }, 8, ["style"]),
                  _createElementVNode$3("span", null, _toDisplayString$3(missList.value.length ? `已播缺集清单：${_unref$1(fmtEpRanges)(missList.value)}` : '当前已播集数已全部入库，无需补搜。'), 1)
                ], 4))
              : _createCommentVNode$3("", true)
          ]),
          _: 1
        })
      ]),
      _: 1
    }),
    _createVNode$3(_component_v_card, {
      class: "mb-4 plugin-card",
      style: {"margin-bottom":"84px"}
    }, {
      default: _withCtx$3(() => [
        _createVNode$3(_component_v_card_title, { class: "d-flex align-center" }, {
          default: _withCtx$3(() => [
            _createVNode$3(_component_v_icon, {
              size: "18",
              class: "mr-2 card-title-icon"
            }, {
              default: _withCtx$3(() => [...(_cache[16] || (_cache[16] = [
                _createTextVNode$3("mdi-history", -1)
              ]))]),
              _: 1
            }),
            _cache[17] || (_cache[17] = _createElementVNode$3("span", { class: "card-title-text" }, "最近转存与监控动态", -1)),
            _createVNode$3(_component_v_spacer),
            _createVNode$3(_component_v_chip, {
              size: "small",
              variant: "outlined"
            }, {
              default: _withCtx$3(() => [
                _createTextVNode$3("最新 " + _toDisplayString$3(recs.value.length) + " 条", 1)
              ]),
              _: 1
            })
          ]),
          _: 1
        }),
        _createVNode$3(_component_v_card_text, null, {
          default: _withCtx$3(() => [
            (recs.value.length)
              ? (_openBlock$5(), _createElementBlock$3("div", _hoisted_36$2, [
                  _createVNode$3(_component_v_table, {
                    density: "compact",
                    class: "rec-table"
                  }, {
                    default: _withCtx$3(() => [
                      _cache[18] || (_cache[18] = _createElementVNode$3("thead", null, [
                        _createElementVNode$3("tr", { style: {"height":"38px","border-bottom":"1px solid rgba(128,128,128,0.22)"} }, [
                          _createElementVNode$3("th", {
                            class: "text-start text-no-wrap",
                            style: {"width":"calc(15% + 40px)","padding":"0 8px","font-weight":"600","font-size":"13px"}
                          }, "集数"),
                          _createElementVNode$3("th", {
                            class: "text-center text-no-wrap",
                            style: {"width":"11%","padding":"0 8px","font-weight":"600","font-size":"13px"}
                          }, "时间"),
                          _createElementVNode$3("th", {
                            class: "text-center text-no-wrap",
                            style: {"width":"14%","padding":"0 8px","font-weight":"600","font-size":"13px"}
                          }, "来源"),
                          _createElementVNode$3("th", {
                            class: "text-center text-no-wrap",
                            style: {"width":"23%","padding":"0 8px","font-weight":"600","font-size":"13px"}
                          }, "画质 / 体积 / 积分"),
                          _createElementVNode$3("th", {
                            class: "text-center text-no-wrap",
                            style: {"width":"11%","padding":"0 8px","font-weight":"600","font-size":"13px"}
                          }, "状态"),
                          _createElementVNode$3("th", {
                            class: "text-center text-no-wrap",
                            style: {"width":"calc(26% - 40px)","padding":"0 8px","font-weight":"600","font-size":"13px"}
                          }, "原因 / 备注")
                        ])
                      ], -1)),
                      _createElementVNode$3("tbody", null, [
                        (_openBlock$5(true), _createElementBlock$3(_Fragment$3, null, _renderList$3(recs.value, (r) => {
                          return (_openBlock$5(), _createElementBlock$3("tr", {
                            key: recKey(r),
                            style: {"height":"38px","border-bottom":"1px solid rgba(128,128,128,0.12)"}
                          }, [
                            _createElementVNode$3("td", _hoisted_37$2, [
                              _createTextVNode$3(_toDisplayString$3(r._epsShort), 1),
                              (r._epsCount > 1 && !r._epsShort.includes(' 共 '))
                                ? (_openBlock$5(), _createElementBlock$3("span", _hoisted_38$2, " 共 " + _toDisplayString$3(r._epsCount) + " 集", 1))
                                : _createCommentVNode$3("", true)
                            ]),
                            _createElementVNode$3("td", _hoisted_39$2, _toDisplayString$3(_unref$1(fmtRecTime)(r.at_raw, String(r.at || ''))), 1),
                            _createElementVNode$3("td", _hoisted_40$2, [
                              _createElementVNode$3("span", null, [
                                _createElementVNode$3("span", {
                                  style: _normalizeStyle$2({ color: r._srcColors.catColor })
                                }, _toDisplayString$3(r._srcParts.cat), 5),
                                (r._srcParts.sub)
                                  ? (_openBlock$5(), _createElementBlock$3("span", {
                                      key: 0,
                                      style: _normalizeStyle$2({ color: r._srcColors.subColor, fontWeight: String(r._srcParts.sub || '').includes('Re0') ? '600' : '400' })
                                    }, "/" + _toDisplayString$3(r._srcParts.sub), 5))
                                  : _createCommentVNode$3("", true),
                                (r._originTip)
                                  ? (_openBlock$5(), _createBlock$5(_component_v_tooltip, {
                                      key: 1,
                                      activator: "parent",
                                      location: "top",
                                      "max-width": 480
                                    }, {
                                      default: _withCtx$3(() => [
                                        _createElementVNode$3("div", _hoisted_41$2, _toDisplayString$3(r._originTip), 1)
                                      ]),
                                      _: 2
                                    }, 1024))
                                  : _createCommentVNode$3("", true)
                              ])
                            ]),
                            _createElementVNode$3("td", _hoisted_42$2, [
                              _createElementVNode$3("span", null, [
                                (r._qual.pts !== null)
                                  ? (_openBlock$5(), _createElementBlock$3(_Fragment$3, { key: 0 }, [
                                      (r._qual.q)
                                        ? (_openBlock$5(), _createElementBlock$3("span", _hoisted_43$2, _toDisplayString$3(r._qual.q) + " · ", 1))
                                        : _createCommentVNode$3("", true),
                                      _createElementVNode$3("span", {
                                        style: _normalizeStyle$2({ color: r._qual.isPaid ? 'var(--mpt-gold)' : 'var(--mpt-text-3)', fontWeight: r._qual.isPaid ? '600' : '400' })
                                      }, _toDisplayString$3(r._qual.pts), 5)
                                    ], 64))
                                  : (_openBlock$5(), _createElementBlock$3(_Fragment$3, { key: 1 }, [
                                      _createTextVNode$3(_toDisplayString$3(r._qual.text), 1)
                                    ], 64)),
                                _createVNode$3(_component_v_tooltip, {
                                  activator: "parent",
                                  location: "top",
                                  "max-width": 480
                                }, {
                                  default: _withCtx$3(() => [
                                    _createElementVNode$3("div", _hoisted_44$2, [
                                      (_openBlock$5(true), _createElementBlock$3(_Fragment$3, null, _renderList$3(r._qualTip, (row) => {
                                        return (_openBlock$5(), _createElementBlock$3("div", {
                                          key: row.label,
                                          style: {"display":"flex","gap":"8px","font-size":"10px","line-height":"1.7"}
                                        }, [
                                          _createElementVNode$3("span", _hoisted_45$2, _toDisplayString$3(row.label), 1),
                                          _createElementVNode$3("span", {
                                            style: _normalizeStyle$2(row.tone === 'gold' ? 'color: var(--mpt-gold); font-weight: 600;' : 'color: var(--mpt-text-1);')
                                          }, _toDisplayString$3(row.value), 5)
                                        ]))
                                      }), 128))
                                    ])
                                  ]),
                                  _: 2
                                }, 1024)
                              ])
                            ]),
                            _createElementVNode$3("td", {
                              class: _normalizeClass$3(['text-center text-no-wrap', r.status_dim ? 'font-weight-medium' : (r._statusStyle[1] ? 'font-weight-bold' : 'font-weight-medium')]),
                              style: _normalizeStyle$2({ width: '11%', padding: '0 8px', color: r.status_dim ? 'var(--mpt-text-3)' : r._statusStyle[0] })
                            }, [
                              _createElementVNode$3("span", null, [
                                _createTextVNode$3(_toDisplayString$3(r._statusText), 1),
                                (r._statusText === '已入库' ? (r.reason || r.error_msg) : r.error_msg)
                                  ? (_openBlock$5(), _createBlock$5(_component_v_tooltip, {
                                      key: 0,
                                      activator: "parent",
                                      location: "top",
                                      "max-width": 480
                                    }, {
                                      default: _withCtx$3(() => [
                                        _createElementVNode$3("div", _hoisted_46$2, _toDisplayString$3(r._statusText === '已入库' ? String(r.reason || r.error_msg || '') : r.error_msg), 1)
                                      ]),
                                      _: 2
                                    }, 1024))
                                  : _createCommentVNode$3("", true)
                              ])
                            ], 6),
                            _createElementVNode$3("td", _hoisted_47$2, [
                              _createElementVNode$3("span", null, [
                                (r.warn)
                                  ? (_openBlock$5(), _createElementBlock$3("span", _hoisted_48$2, _toDisplayString$3(r.warn), 1))
                                  : _createCommentVNode$3("", true),
                                (r._statusText !== '已入库')
                                  ? (_openBlock$5(), _createElementBlock$3(_Fragment$3, { key: 1 }, [
                                      (r.warn && (r.reason || r.error_msg))
                                        ? (_openBlock$5(), _createElementBlock$3("span", _hoisted_49$2, " · "))
                                        : _createCommentVNode$3("", true),
                                      _createElementVNode$3("span", _hoisted_50$1, _toDisplayString$3(_unref$1(shortReason)(String(r.reason || r.error_msg || ''))), 1),
                                      _createElementVNode$3("span", _hoisted_51$1, _toDisplayString$3(String(r.reason || r.error_msg || '')), 1)
                                    ], 64))
                                  : _createCommentVNode$3("", true),
                                (r._statusText !== '已入库' && r._reasonFull)
                                  ? (_openBlock$5(), _createBlock$5(_component_v_tooltip, {
                                      key: 2,
                                      activator: "parent",
                                      location: "top",
                                      "max-width": 480
                                    }, {
                                      default: _withCtx$3(() => [
                                        _createElementVNode$3("div", _hoisted_52$1, _toDisplayString$3(r._reasonFull), 1)
                                      ]),
                                      _: 2
                                    }, 1024))
                                  : _createCommentVNode$3("", true)
                              ])
                            ])
                          ]))
                        }), 128))
                      ])
                    ]),
                    _: 1
                  })
                ]))
              : (_openBlock$5(), _createBlock$5(_component_v_alert, {
                  key: 1,
                  type: "info",
                  variant: "tonal",
                  density: "compact"
                }, {
                  default: _withCtx$3(() => [...(_cache[19] || (_cache[19] = [
                    _createTextVNode$3("暂无该剧近 90 天转存、整理或 PT 下载记录。", -1)
                  ]))]),
                  _: 1
                })),
            _createElementVNode$3("div", _hoisted_53$1, [
              _createVNode$3(_component_v_icon, {
                size: "small",
                style: {"color":"var(--mpt-text-3)"}
              }, {
                default: _withCtx$3(() => [...(_cache[20] || (_cache[20] = [
                  _createTextVNode$3("mdi-history", -1)
                ]))]),
                _: 1
              }),
              _createElementVNode$3("span", _hoisted_54$1, "最近一次系统回写（全部剧集）：" + _toDisplayString$3(__props.snapshot.last_status || '—'), 1)
            ])
          ]),
          _: 1
        })
      ]),
      _: 1
    })
  ]))
}
}

};

const {defineComponent: defineComponent$1} = await importShared('vue');

// 极小渲染组件：props.nodes → 返回该 VNode 数组。
// 模板语法无法插值 VNode 数组时用它承载（与 AppPage.vue / GapfillCard.vue 原先各自定义的版本相同）。
const _sfc_main$5 = defineComponent$1({
  name: 'VNodes',
  props: { nodes: { type: Array, default: () => [] } },
  setup(props) {
    return () => props.nodes
  }
});

const {toDisplayString:_toDisplayString$2,createTextVNode:_createTextVNode$2,resolveComponent:_resolveComponent$2,withCtx:_withCtx$2,createVNode:_createVNode$2,createElementVNode:_createElementVNode$2,openBlock:_openBlock$4,createElementBlock:_createElementBlock$2,createCommentVNode:_createCommentVNode$2,createBlock:_createBlock$4,withModifiers:_withModifiers$1,normalizeStyle:_normalizeStyle$1,Fragment:_Fragment$2,normalizeClass:_normalizeClass$2,mergeProps:_mergeProps$2,renderList:_renderList$2,unref:_unref} = await importShared('vue');


const _hoisted_1$2 = { style: {"color":"var(--mpt-green)","font-size":"14px"} };
const _hoisted_2$2 = { class: "gapfill-title" };
const _hoisted_3$2 = {
  key: 0,
  style: {"font-size":"13px","color":"var(--mpt-text-3)","font-weight":"400","font-variant-numeric":"tabular-nums"}
};
const _hoisted_4$2 = {
  key: 0,
  style: {"padding":"10px 20px 0"}
};
const _hoisted_5$2 = { style: {"display":"flex","justify-content":"space-between","align-items":"center","font-size":"13px","color":"var(--mpt-text-2)","margin-bottom":"6px"} };
const _hoisted_6$2 = { style: {"color":"var(--mpt-text-3)"} };
const _hoisted_7$2 = {
  key: 1,
  style: {"padding":"10px 20px 0","font-size":"13px","color":"var(--mpt-green)"}
};
const _hoisted_8$2 = {
  key: 0,
  class: "plan-toolbar"
};
const _hoisted_9$2 = {
  key: 1,
  class: "plan-toolbar-divider"
};
const _hoisted_10$2 = { class: "plan-toolbar-label" };
const _hoisted_11$1 = {
  key: 0,
  style: {"font-size":"12px","color":"var(--mpt-text-3)"}
};
const _hoisted_12$1 = {
  key: 1,
  class: "text-caption text-medium-emphasis py-2"
};
const _hoisted_13$1 = {
  key: 2,
  class: "plan-toolbar lib-toolbar",
  style: {"margin-top":"-4px"}
};
const _hoisted_14$1 = {
  class: "d-flex flex-wrap align-center",
  style: {"flex":"1 1 auto","min-width":"0","gap":"4px"}
};
const _hoisted_15$1 = {
  key: 3,
  class: "gapfill-table-wrap",
  style: {"max-height":"600px","overflow-y":"auto"}
};
const _hoisted_16$1 = { class: "text-start" };
const _hoisted_17$1 = { key: 0 };
const _hoisted_18$1 = {
  colspan: "4",
  class: "text-center text-medium-emphasis py-4"
};
const _hoisted_19$1 = { style: {"display":"flex","gap":"10px","align-items":"flex-start"} };
const _hoisted_20$1 = ["src", "onClick"];
const _hoisted_21$1 = ["onClick"];
const _hoisted_22$1 = { style: {"min-width":"0","flex":"1"} };
const _hoisted_23$1 = { class: "gapfill-name-row" };
const _hoisted_24$1 = { class: "gapfill-name-text" };
const _hoisted_25$1 = { style: {"padding":"4px 2px","min-width":"260px"} };
const _hoisted_26$1 = {
  class: "text-caption text-medium-emphasis mt-1",
  style: {"word-break":"break-word","line-height":"1.6"}
};
const _hoisted_27$1 = ["onClick"];
const _hoisted_28$1 = {
  key: 0,
  class: "text-caption text-medium-emphasis text-truncate",
  style: {"font-size":"12px"}
};
const _hoisted_29$1 = {
  key: 1,
  style: {"margin-top":"2px"}
};
const _hoisted_30$1 = ["onClick"];
const _hoisted_31$1 = {
  key: 2,
  style: {"margin-top":"4px","padding":"4px 8px","border-radius":"6px","background":"rgba(245,158,11,0.14)","border":"1px solid rgba(245,158,11,0.45)","color":"var(--mpt-warn, #f59e0b)","font-size":"12px","font-weight":"600","line-height":"1.6","word-break":"break-word"}
};
const _hoisted_32$1 = {
  key: 3,
  style: {"margin-top":"2px"}
};
const _hoisted_33$1 = { style: {"min-width":"0"} };
const _hoisted_34$1 = {
  key: 4,
  style: {"margin-top":"6px","display":"flex","flex-wrap":"wrap","gap":"6px","align-items":"center"}
};
const _hoisted_35$1 = { class: "text-body-2" };
const _hoisted_36$1 = ["href"];
const _hoisted_37$1 = { style: {"padding":"4px 2px","min-width":"260px"} };
const _hoisted_38$1 = { class: "text-caption text-medium-emphasis" };
const _hoisted_39$1 = ["onClick"];
const _hoisted_40$1 = {
  key: 0,
  style: {"margin-top":"4px"}
};
const _hoisted_41$1 = { style: {"color":"var(--mpt-gold)","font-weight":"700"} };
const _hoisted_42$1 = { style: {"font-weight":"600"} };
const _hoisted_43$1 = ["href"];
const _hoisted_44$1 = {
  key: 1,
  style: {"word-break":"break-all"}
};
const _hoisted_45$1 = { style: {"padding":"4px 2px","min-width":"260px"} };
const _hoisted_46$1 = { style: {"color":"var(--mpt-text-3)"} };
const _hoisted_47$1 = { style: {"color":"var(--mpt-text-3)"} };
const _hoisted_48$1 = { style: {"color":"var(--mpt-text-1)","font-weight":"600"} };
const _hoisted_49$1 = { style: {"color":"var(--mpt-text-1)","font-weight":"600"} };
const _hoisted_50 = { key: 1 };
const _hoisted_51 = { class: "text-body-2" };
const _hoisted_52 = ["href"];
const _hoisted_53 = { style: {"padding":"4px 2px","min-width":"260px"} };
const _hoisted_54 = { class: "text-caption text-medium-emphasis" };
const _hoisted_55 = ["title"];
const _hoisted_56 = {
  key: 0,
  style: {"color":"var(--mpt-warn, #f59e0b)","font-weight":"600"}
};
const _hoisted_57 = ["onClick"];
const _hoisted_58 = {
  key: 0,
  style: {"margin-top":"4px"}
};
const _hoisted_59 = { style: {"color":"var(--mpt-gold)","font-weight":"700"} };
const _hoisted_60 = { style: {"font-weight":"600"} };
const _hoisted_61 = {
  key: 0,
  style: {"word-break":"break-all"}
};
const _hoisted_62 = { style: {"padding":"4px 2px","min-width":"260px"} };
const _hoisted_63 = { style: {"color":"var(--mpt-text-3)"} };
const _hoisted_64 = ["title"];
const _hoisted_65 = { key: 0 };
const _hoisted_66 = { style: {"color":"var(--mpt-text-3)"} };
const _hoisted_67 = { style: {"color":"var(--mpt-text-1)","font-weight":"600"} };
const _hoisted_68 = { style: {"color":"var(--mpt-text-1)","font-weight":"600"} };
const _hoisted_69 = ["title"];
const _hoisted_70 = { key: 1 };
const _hoisted_71 = { class: "d-flex justify-center flex-wrap ga-1" };
const _hoisted_72 = {
  key: 4,
  style: {"display":"flex","align-items":"center","justify-content":"center","gap":"10px","padding":"10px 0 2px"}
};
const _hoisted_73 = { style: {"font-size":"12.5px","color":"var(--mpt-text-3)"} };
const _hoisted_74 = {
  key: 5,
  class: "gapfill-summary",
  style: {"display":"grid","grid-template-columns":"28% 25% 23% 24%","border-top":"1px solid var(--mpt-w-008)","padding":"7px 0"}
};
const _hoisted_75 = { style: {"font-size":"15px","color":"var(--mpt-text-2)","padding-left":"12px"} };
const _hoisted_76 = { style: {"font-size":"15px","color":"var(--mpt-text-2)","padding-left":"12px"} };
const _hoisted_77 = { style: {"font-size":"15px","color":"var(--mpt-text-2)","padding-left":"12px"} };
const _hoisted_78 = { style: {"font-size":"13.5px","color":"var(--mpt-text-1)"} };
const _hoisted_79 = {
  key: 1,
  class: "gapfill-footer"
};
const _hoisted_80 = { class: "d-flex flex-wrap align-center ga-2" };
const _hoisted_81 = { class: "d-flex flex-wrap align-center ga-2" };

const {computed: computed$2,h: h$1,onMounted: onMounted$2,onUnmounted: onUnmounted$2,ref: ref$4} = await importShared('vue');


const _sfc_main$4 = {
  __name: 'PlanCard',
  props: {
  api: { type: Object, required: true },
  pluginId: { type: String, required: true },
  todaySpent: { type: Number, default: 0 },
  dailyCap: { type: Number, default: 0 },
  washExcludes: { type: Object, default: null },
  snapshot: { type: Object, default: () => ({}) },
  onShow: { type: Function },
  mode: { type: String, default: 'gapfill' }
},
  setup(__props, { expose: __expose }) {

const props = __props;
const api = createApi(props.api, props.pluginId);
const base = props.mode === 'wash' ? '/wash' : '/gapfill';
const plans = ref$4([]);
const choices = ref$4({});
const meta = ref$4({});
const loading = ref$4(false);
const loadedOnce = ref$4(false);
const loadFailed = ref$4(false);
const pendingKey = ref$4('');
const notice = ref$4(null);
const executing = ref$4(false);
const execArmed = ref$4(false);
const jobRunning = ref$4(false);
const execProgress = ref$4({ running: false, current: 0, total: 0, message: '', doneText: '' });
let execPolling = false; // 2.4.90：执行进度轮询单例，切页回来恢复时不重复开
let execPollDead = false;
const clearing = ref$4(false);
const clearArmed = ref$4(false);
const restartArmed = ref$4(false);
const collapsed = ref$4(true);
const visibleCount = ref$4(30);
const protectedList = ref$4([]);
const protectBusyKey = ref$4('');
const washFilter = ref$4('all');
const libFilter = ref$4(''); // 2.4.72（老板 04:10）：按媒体库筛选，空=全部库
const searchQuery = ref$4(''); // 2.4.80（老板 07:04）：标题行中间搜索框，按剧名筛选
const washExcludesData = ref$4(null);
const bulkBusy = ref$4(false);
const manualChoices = ref$4(new Set()); // 2.4.81：手动改选 key，排除项默认跳过、手动改选才参与
const bulkMode = ref$4(''); // 2.4.64：批量胶囊选中态，补全/洗版共用（老板 01:25/01:37）
const visiblePlans = computed$2(() => filteredPlans.value.slice(0, visibleCount.value));
const expanded = ref$4(new Set());
let clearArmTimer = null;

const posterByTitle = computed$2(() => {
  const m = new Map();
  for (const sh of props.snapshot?.shows || []) if (sh.title) m.set(String(sh.title), String(sh.poster || ''));
  return m
});
const posterByTmdb = computed$2(() => {
  const m = new Map();
  for (const sh of props.snapshot?.shows || []) if (sh.tmdb_id) m.set(String(sh.tmdb_id), String(sh.poster || ''));
  return m
});
// 2.4.48（老板 20:39）：海报优先用候选自带（订阅/TMDB，洗版全库无订阅也带），
// 再按 TMDB/剧名匹配快照；补全洗版一致。
function posterFor(plan) {
  return String(plan?.poster || '')
    || posterByTmdb.value.get(String(plan?.tmdb_id || '')) || ''
    || posterByTitle.value.get(String(plan?.title || '')) || ''
}
// 2.4.47（老板 19:02）：左侧恢复旧版信息密度。旧版 GapfillCard 左列：
// 剧名（+共N集徽标）/ 集数行（电影为「电影 · 未入库」）/ 状态行
// （状态彩字 · 最新 E{max_aired} · {latest_air_date}，showMetaParts）。
// 数据取快照 shows（按 sid 优先、剧名兜底）；洗版无订阅剧查不到则不显示状态行。
const showBySid = computed$2(() => {
  const m = new Map();
  for (const sh of props.snapshot?.shows || []) if (sh.sid !== null && sh.sid !== undefined) m.set(String(sh.sid), sh);
  return m
});
const showByTitle = computed$2(() => {
  const m = new Map();
  for (const sh of props.snapshot?.shows || []) if (sh.title) m.set(String(sh.title), sh);
  return m
});
function showFor(plan) {
  if (plan?.sid !== null && plan?.sid !== undefined && showBySid.value.has(String(plan.sid))) return showBySid.value.get(String(plan.sid))
  return showByTitle.value.get(String(plan?.title || '')) || null
}
function existingSizeText(plan) {
  // 2.4.73（老板 04:28）：单集含电影，现有画质后加体积。
  const eps = plan.missing_eps || plan.eps || [];
  if (plan.kind !== 'movie' && eps.length !== 1) return ''
  const det = Object.values(plan.existing_detail || {});
  const sz = det.map((d) => Number(d?.size_bytes || 0)).filter(Boolean);
  return sz.length ? ` · ${fmtSize(Math.max(...sz))}` : ''
}
function leftSubLine(plan) {
  const year = plan.year ? ` · ${plan.year}` : '';
  if (plan.kind === 'movie') {
    return props.mode === 'wash'
      ? `电影${year}${plan.current_quality ? ` · 现有 ${stripWebDl(plan.current_quality)}${existingSizeText(plan)}` : ''}`
      : `电影 · 未入库${year}`
  }
  // 2.4.47（老板 19:31）：集数范围并到季数那一行（S01 · S01E394-E431），省一行高度。
  const eps = missingLabel(plan);
  return `S${String(plan.season || 1).padStart(2, '0')}${eps ? ` · ${eps}` : ''}${props.mode === 'wash' && plan.current_quality ? ` · 现有 ${stripWebDl(plan.current_quality)}${existingSizeText(plan)}` : ''}`
}
function leftSeasonLines(plan) {
  if (plan.kind === 'movie') return [leftSubLine(plan)]
  // 多季数据：plan.seasons=[{season,eps,current_quality}] 或 plan.season_eps={5:[...],6:[...]}
  let groups = [];
  if (Array.isArray(plan.seasons) && plan.seasons.length) {
    groups = plan.seasons.map((g) => ({ season: Number(g.season || 1), eps: g.eps || g.missing_eps || [], quality: g.current_quality || '' }));
  } else if (plan.season_eps && typeof plan.season_eps === 'object' && Object.keys(plan.season_eps).length > 1) {
    groups = Object.entries(plan.season_eps).map(([sn, eps]) => ({ season: Number(sn), eps: eps || [], quality: '' }));
  }
  if (groups.length <= 1) return [leftSubLine(plan)]
  return groups.sort((a, b) => a.season - b.season).map((g) => {
    const sn = `S${String(g.season).padStart(2, '0')}`;
    const eps = epRangesLabel(g.eps || [], g.season);
    const q = props.mode === 'wash' && (g.quality || plan.current_quality) ? ` · 现有 ${stripWebDl(g.quality || plan.current_quality)}` : '';
    return `${sn}${` · ${eps}` }${q}`
  })
}
function leftEpsLong(plan) {
  return leftSeasonLines(plan).join('；').length > 180
}
function leftEpsDisplay(plan) {
  const text = leftSeasonLines(plan).join('；');
  if (!leftEpsLong(plan) || expanded.value.has(plan.key + ':eps')) return text
  return text.slice(0, 180) + '…'
}
function metaParts(plan) {
  const sh = showFor(plan);
  if (!sh) return null
  const stMap = { R: '进行中', S: '已暂停', P: '待定', N: '未开始' };
  const st = stMap[String(sh.state || '')] || String(sh.state || '');
  const stColorMap = { R: 'var(--mpt-green)', S: 'var(--mpt-text-1)', P: 'var(--mpt-blue)' };
  const stColor = stColorMap[String(sh.state || '')] || '';
  const parts = [];
  if (plan.kind !== 'movie') {
    const maxAired = Number(sh.max_aired || 0);
    // 2.4.48（老板 20:32）：状态行不带播出日期，补全洗版一致。
    if (maxAired > 0) parts.push(`最新 E${maxAired}`);
    const have = Number(sh.emby_have_total ?? sh.have_eps ?? 0);
    if (maxAired > 0 && have > 0) parts.push(`已播 ${maxAired} · 在库 ${have}`);
  }
  const rest = parts.join(' · ');
  if (!st && !rest) return null
  return { st, stColor, rest }
}
function openDetail(plan) {
  if (plan?.sid === null || plan?.sid === undefined || typeof props.onShow !== 'function') return
  props.onShow(plan.sid);
}
function toggleExpand(k) {
  const s = new Set(expanded.value);
  if (s.has(k)) s.delete(k); else s.add(k);
  expanded.value = s;
}
function organizedRangesText(plan) {
  const rs = plan.organized_not_in_emby_ranges || [];
  if (!rs.length) return ''
  const txt = rs.map(r => (r[0] === r[1] ? `E${r[0]}` : `E${r[0]}-E${r[1]}`)).join('、');
  return `（${txt.length > 60 ? txt.slice(0, 60) + '…' : txt}）`
}
function choiceOf(plan) {
  if (props.mode === 'wash' && planExcluded(plan) && !manualChoices.value.has(String(plan.key))) return 'skip'
  return choices.value[String(plan.key)] || plan.recommended || 'skip'
}
function choiceBtnProps(current, target, width) {
  const on = current === target;
  return { color: on ? 'primary' : 'var(--mpt-text-1b)', variant: on ? 'elevated' : 'outlined', style: on ? { ...SEL_ON_STYLE, width } : { width } }
}
function fmtSize(bytes) {
  const n = Number(bytes);
  if (!Number.isFinite(n) || n <= 0) return '—'
  if (n < 1024) return `${n} B`
  if (n < 1024 ** 2) return `${(n / 1024).toFixed(1)} KB`
  if (n < 1024 ** 3) return `${(n / 1024 ** 2).toFixed(1)} MB`
  return `${(n / 1024 ** 3).toFixed(1)} GB`
}
function sourceText(source) {
  const s = String(source ?? '').trim(); const lower = s.toLowerCase();
  if (lower === 'hdhive' || lower === 're0') return 'Re0'
  if (lower === 'guanying') return '观影'
  if (lower === 'seedhub') return 'SeedHub'
  return s || '—'
}
function isRe0Points(ttd) { const s = String(ttd?.source || '').trim().toLowerCase(); return s === 're0' || s === 'hdhive' }
function effectivePoints(ttd) {
  if (!ttd) return 0
  if (ttd.is_unlocked) return 0
  if (ttd.points_known === false) return 0
  return Number(ttd.effective_points ?? ttd.points ?? 0) || 0
}
function pointsText(ttd) {
  const p = effectivePoints(ttd);
  if (ttd?.is_unlocked) return '0 分（已解锁）'
  return p === 0 ? '0 分（免费）' : `${p} 分`
}
function priText(mpPri, priority) {
  const v = mpPri ?? priority;
  return v === null || v === undefined ? '优先级 —' : `优先级 ${v}`
}
function epRangesLabel(eps, season) {
  const nums = [...new Set((eps || []).map(Number))].sort((a, b) => a - b);
  const ss = String(season || 1).padStart(2, '0');
  return mergeRanges(nums).map(([a, b]) => a === b ? `S${ss}E${String(a).padStart(2, '0')}` : `S${ss}E${String(a).padStart(2, '0')}-E${String(b).padStart(2, '0')}`).join('、') || '—'
}
function missingLabel(plan) {
  if (plan.kind === 'movie') return '电影未入库'
  return epRangesLabel(plan.missing_eps || [], plan.season || 1)
}
function coversCount(res) {
  return new Set((res.covers || []).map(Number)).size
}
function packParts(plan, res) {
  const label = packLabel(plan, res);
  if (!label) return null
  const m = label.match(/^(.*)，本次只(补|洗) (.+?)（共 \d+ 集）$/);
  if (!m) return null
  return { head: m[1], verb: m[2], eps: m[3], count: coversCount(res) }
}
function coversLabel(plan, res) {
  if (plan.kind === 'movie') return '整部'
  return epRangesLabel(res.covers || [], plan.season || 1)
}
// 2.4.46：包资源明示整包范围与本次覆盖（大小是整包大小，不是单集）。
function packLabel(plan, res) {
  if (plan.kind === 'movie') return ''
  const covers = (res.covers || []).length;
  const b = Number(res.pack_begin || 0); const e = Number(res.pack_end || 0);
  if (b > 0 && e >= b && (e - b + 1) > covers) {
    return `整包 ${epRangesLabel(Array.from({ length: e - b + 1 }, (_, i) => b + i), plan.season || 1)}（共 ${e - b + 1} 集），本次只${props.mode === 'wash' ? '洗' : '补'} ${coversLabel(plan, res)}（共 ${coversCount(res)} 集）`
  }
  const ec = Number(res.ep_count || 0);
  if (ec > covers && covers > 0) {
    return `整包共 ${ec} 集，本次只${props.mode === 'wash' ? '洗' : '补'} ${coversLabel(plan, res)}（共 ${coversCount(res)} 集）`
  }
  return ''
}
function planHasPack(planSide) {
  return (planSide?.resources || []).some((r) => {
    const covers = (r.covers || []).length;
    const b = Number(r.pack_begin || 0); const e = Number(r.pack_end || 0);
    return (b > 0 && e >= b && (e - b + 1) > covers) || Number(r.ep_count || 0) > covers
  })
}
// 2.4.46（老板 18:43）：资源标识——单集只写 MP/TTD，包资源加括号备注合集与包集数，一眼分清。
function resIsPack(res) {
  const b = Number(res.pack_begin || 0); const e = Number(res.pack_end || 0);
  return Number(res.ep_count || 0) > 1 || (b > 0 && e > b) || (res.covers || []).length > 1
}
function resKindLabel(plan, res, label) {
  if (plan.kind === 'movie' || !resIsPack(res)) return label
  const b = Number(res.pack_begin || 0); const e = Number(res.pack_end || 0);
  const ec = Number(res.ep_count || 0) || (b > 0 && e >= b ? e - b + 1 : (res.covers || []).length);
  const range = b > 0 && e > b ? `${epRangesLabel(Array.from({ length: e - b + 1 }, (_, i) => b + i), plan.season || 1)} ` : '';
  return `${label}（合集·${range}共 ${ec} 集）`
}
function sideKindLabel(plan, side, label) {
  if (plan.kind === 'movie') return label
  const ress = side?.resources || [];
  const packs = ress.filter(resIsPack).length;
  if (!packs) return label
  return packs === ress.length ? `${label}（合集）` : `${label}（合集+单集）`
}
function mpResUrl(plan, res) {
  // 既有口径：MP 资源跳 MP 搜索结果核对。
  return mpSearchUrl(plan.title, plan.kind === 'movie',
    (typeof window !== 'undefined' && window.location && window.location.origin) || '')
}
function mpTorrentUrl(res) {
  // 2.4.68（老板 02:46）：MP 明细标题跳种子页面（page_url），不是 MP 搜索结果页；TTD 明细标题不跳。
  const u = String(res.page_url || '').trim();
  return /^https?:\/\//i.test(u) ? u : ''
}
function ttdSideUrl(plan) {
  // 2.4.69（老板 02:55/02:56）：TTD 列首行对应到该资源 TTD 搜索结果页，
  // 和详情页 TTD 搜索同款构造（ttdSearchUrl：tmdb_id+标题，ttd_base 容器地址换浏览器当前 hostname）。
  // 不是分享链接——存量候选 share_url 全为空（洗版16/16、补全5/5），2.4.68 无链接不跳等于没生效。
  return ttdSearchUrl({ title: plan.title, tmdbId: plan.tmdb_id || '',
    isMovie: plan.kind === 'movie',
    ttdBase: props.snapshot?.quick_config?.ttd_base || 'http://172.19.0.1:12366' })
}
// ---- 2.4.46 对照旧版候选表恢复悬浮（老板 18:36）：剧名/方案/资源明细都给悬浮，
// 只挂目标元素本身。内容口径照旧版 mpTipNodes/ttdTipNodes（有啥写啥、空字段跳过）。
// 2.4.47（老板 19:18）：明细按覆盖起始集升序，序号随排序编号；
// 电影按优先级/画质序。只改呈现顺序，不改方案选择与执行。
function sortedResources(plan, side) {
  const ress = [...(side?.resources || [])];
  const pri = (r) => Number(r.pri ?? r.mp_pri ?? r.priority ?? -1);
  if (plan.kind === 'movie') return ress.sort((a, b) => pri(b) - pri(a) || Number(b.rank || 0) - Number(a.rank || 0))
  const start = (r) => Math.min(...(r.covers || [Number.MAX_SAFE_INTEGER]).map(Number));
  const end = (r) => Math.max(...(r.covers || [0]).map(Number));
  return ress.sort((a, b) => start(a) - start(b) || end(a) - end(b) || pri(b) - pri(a))
}
// 2.4.47（老板 19:21）：大小双口径——体积大小（整包实际体积）与优惠后大小
// （按促销下载折扣算下载量：免费=0、50%=一半）。无优惠只显示一个并注明无优惠；
// 有促销但折扣数据取不到（存量候选）标优惠后未知，不臆测。
function dualSizeText(resources) {
  const ress = resources || [];
  const total = ress.reduce((a, r) => a + (Number(r.size_bytes) || 0), 0);
  if (!total) return '—'
  let discounted = 0;
  let hasPromo = false;
  let unknown = false;
  for (const r of ress) {
    const size = Number(r.size_bytes) || 0;
    const f = r.download_factor;
    if (f === null || f === undefined) {
      if (r.promotion) unknown = true;
      discounted += size;
    } else {
      if (Number(f) < 1) hasPromo = true;
      discounted += size * Number(f);
    }
  }
  // 2.4.48（老板 20:30）：括号口径合并简写，不再括号堆叠。
  if (unknown) return `${fmtSize(total)} · 优惠后未知`
  if (!hasPromo || Math.round(discounted) === total) return `${fmtSize(total)} · 无优惠`
  return `${fmtSize(total)} · 优惠后 ${fmtSize(discounted)}`
}
function sizeLineText(side) {
  const base = dualSizeText(side?.resources);
  return planHasPack(side) && base !== '—' ? `${base} · 整包` : base
}
function promoText(res) {
  const parts = [];
  if (res.promotion) parts.push(String(res.promotion));
  if (res.hit_and_run || res.hr) parts.push('HR');
  return parts.join(' · ')
}
function fullTitle(plan) {
  const t = String(plan.title || '').trim();
  const y = plan.year ? String(plan.year) : '';
  return y && !t.includes(y) ? `${t} (${y})` : t
}
function washReasonLines(plan) {
  const byCh = plan.wash_reasons_by_channel || {};
  const lines = [];
  const dedup = (arr) => [...new Set((arr || []).map((x) => String(x).trim()).filter(Boolean))].join('；');
  if ((byCh.mp || []).length) lines.push({ ch: 'MP', color: 'var(--mpt-purple-2)', text: dedup(byCh.mp) });
  if ((byCh.ttd || []).length) lines.push({ ch: 'TTD', color: 'var(--mpt-blue)', text: dedup(byCh.ttd) });
  if (!lines.length && (plan.wash_reasons || []).length) lines.push({ ch: '洗版', color: 'var(--mpt-gold)', text: dedup(plan.wash_reasons) });
  return lines
}
function reasonDisplay(plan, ln) {
  // expanded 是 ref(Set)，脚本里须 .value（模板里自动解包）；写成 expanded.has 会让有洗版理由的行整表渲染崩掉（候选不显示根因）。
  if (expanded.value.has(plan.key + ':reason') || ln.text.length <= 180) return ln.text
  return ln.text.slice(0, 180) + '…'
}
function washReasonText(plan) {
  const byCh = plan.wash_reasons_by_channel || {};
  const parts = [];
  if ((byCh.mp || []).length) parts.push(`MP：${byCh.mp.join('；')}`);
  if ((byCh.ttd || []).length) parts.push(`TTD：${byCh.ttd.join('；')}`);
  if (parts.length) return parts.join('；')
  return (plan.wash_reasons || []).join('；')
}
// 2.4.47（老板 19:08）：现有资源完整信息悬浮——Emby 文件信息读得到的都写。
// 2.4.68（老板 02:40）：未知项整行隐藏，只显示已知信息，不再标未知。
// 存量候选无 existing_detail 时回退 current_quality 一行。
function existingTipLines(plan) {
  const detail = plan.existing_detail || {};
  const eps = Object.keys(detail).sort((a, b) => Number(a) - Number(b));
  if (!eps.length) {
    return plan.current_quality
      ? [{ label: '现有画质', value: plan.current_quality },
         { label: '说明', value: '完整文件信息需重新扫描后显示', tone: 'wrap' }]
      : []
  }
  const lines = [];
  const seen = new Set();
  for (const ep of eps) {
    const d = detail[ep] || {};
    const sig = [d.quality_text, d.size_bytes, d.video_codec, d.width, d.height].join('|');
    if (seen.has(sig) && eps.length > 1) continue
    seen.add(sig);
    const push = (label, value, tone) => { const v = String(value ?? '').trim(); if (v && v !== '未知' && v !== '画质未知') lines.push({ label, value: v, tone: tone || 'value' }); };
    if (plan.kind !== 'movie' && eps.length > 1) push('集数', epRangesLabel([Number(ep)], plan.season || 1));
    push('画质', d.quality_text);
    push('分辨率', d.width && d.height ? `${d.width}×${d.height}` : (d.rank ? `${d.rank}p` : ''));
    push('片源', d.quality);
    push('动态范围', d.dolby_vision ? '杜比视界' : (d.video_range || (Number(d.dyn_tier || 0) >= 2 ? 'HDR' : '')));
    push('编码', d.video_codec);
    if (d.high_bitrate) push('高码', 'HQ');
    push('大小', d.size_bytes ? fmtSize(d.size_bytes) : '');
    if (plan.kind !== 'movie' && d.size_bytes) push('单集平均', fmtSize(d.size_bytes) + '/集');
    if (d.video_bitrate) push('视频码率', `${(Number(d.video_bitrate) / 1e6).toFixed(1)} Mbps`);
    push('音频', (d.audio || []).join(' / '));
    push('容器', d.container);
    if (d.file_name) push('文件名', d.file_name, 'wrap');
  }
  return lines
}
// 2.4.47（老板 19:35）：左侧只留一个悬浮窗，滑到名称处显示，分行详细——
// 完整名称/集数/现有完整信息/洗版理由按渠道/媒体库/状态已播在库，补全洗版同口径。
function leftTipNodes(plan) {
  const lines = [{ label: '', value: `《${fullTitle(plan)}》`, tone: 'title' }];
  const push = (label, value, tone) => { const v = String(value ?? '').trim(); if (v) lines.push({ label, value: v, tone: tone || 'value' }); };
  if (plan.kind === 'movie') push('类型', props.mode === 'wash' ? '电影' : '电影 · 未入库');
  else leftSeasonLines(plan).forEach((line) => push('集数', line));
  push('共', `${plan.missing_count} 集`);
  const meta = metaParts(plan);
  if (meta) push('状态', [meta.st, meta.rest].filter(Boolean).join(' · '));
  if (props.mode === 'wash') {
    existingTipLines(plan).forEach((l) => lines.push(l));
    const byCh = plan.wash_reasons_by_channel || {};
    // 2.4.72（老板 04:08）：悬浮洗版理由亮色突出，MP 紫/TTD 蓝与渠道色一致。
    if ((byCh.mp || []).length) push('洗版理由 MP', byCh.mp.join('；'), 'reason-mp');
    if ((byCh.ttd || []).length) push('洗版理由 TTD', byCh.ttd.join('；'), 'reason-ttd');
    if (!(byCh.mp || []).length && !(byCh.ttd || []).length && washReasonText(plan)) push('洗版理由', washReasonText(plan), 'reason');
  }
  push('媒体库', (plan.libraries || []).join('、') || plan.library || '');
  if ((plan.notes || []).length) push('备注', plan.notes.join('；'), 'wrap');
  return tipNodes(lines)
}
function planSideTipNodes(plan, side, label) {
  // 2.4.71（老板 03:54）：覆盖悬浮层级优化——标题/覆盖清单白色集数+共多少集/
  // 未覆盖橙黄/积分金色，与明细本次只补白色共多少集同口径。
  const rows = [];
  const row = (lab, value, color, count) => rows.push(h$1('div', { style: 'font-size: 12px; line-height: 1.8; white-space: normal; word-break: break-word' }, [
    h$1('span', { style: 'color: rgba(255,255,255,0.55)' }, lab + '：'),
    h$1('span', { style: `color: ${color}; font-weight: 600` }, value),
    count ? h$1('span', { style: 'color: rgba(255,255,255,0.55)' }, `（共 ${count} 集）`) : null
  ]));
  rows.push(h$1('div', { style: 'font-size: 12px; font-weight: 700; color: rgba(255,255,255,0.95); margin-bottom: 4px' },
    `${label} 覆盖情况`));
  const covered = [...new Set((side.covered_eps || []).map(Number))];
  const uncovered = [...new Set((side.uncovered_eps || []).map(Number))];
  if (covered.length && plan.kind !== 'movie') {
    row('覆盖清单', epRangesLabel(covered, plan.season || 1), 'rgba(255,255,255,0.95)', covered.length);
  }
  if (uncovered.length) {
    row('未覆盖', epRangesLabel(uncovered, plan.season || 1), '#fb923c', uncovered.length);
  }
  if (label === 'TTD') {
    row('积分', `${side.total_points} 分${planPointsUnknown(plan) ? '（积分未知，按 0 分预估）' : ''}`,
      Number(side.total_points) > 0 ? '#fbbf24' : 'rgba(255,255,255,0.95)');
  }
  if (rows.length === 1) {
    rows.push(h$1('div', { style: 'font-size: 12px; line-height: 1.8; color: #34d399; font-weight: 600' },
      plan.kind === 'movie' ? '整部覆盖' : '全部覆盖，无未覆盖集'));
  }
  return rows
}
function planPointsUnknown(plan) {
  return (plan.ttd_plan?.resources || []).some((r) => isRe0Points(r) && r.points_known === false)
}
function avgPerEpText(res) {
  const per = Number(res.size_per_episode_bytes || 0);
  if (per > 0) return fmtSize(per)
  const bytes = Number(res.size_bytes || 0); const ec = Number(res.ep_count || 0);
  return bytes > 0 && ec > 1 ? fmtSize(bytes / ec) : ''
}
function ttdChoiceTip(plan) {
  const ress = plan.ttd_plan?.resources || [];
  if (!ress.length) return '无 TTD 候选，无法选择'
  const skip = ress.filter((r) => r.decision === 'skip');
  if (!skip.length) return ''
  return `系统建议不选 TTD（${skip.length}/${ress.length} 个资源判定为不值得转存）\n仍可手动选择，后端会按你的选择执行。`
}
function tipNodes(lines) {
  return lines.map((it) => {
    if (it.tone === 'title') return h$1('div', { style: 'font-size: 12px; font-weight: 600; color: rgba(255,255,255,0.95); margin-bottom: 6px; line-height: 1.4; white-space: normal; word-break: break-word' }, it.value)
    if (it.tone === 'badges') return h$1('div', { style: 'font-size: 10px; color: rgba(255,255,255,0.85); margin-bottom: 6px; line-height: 1.5' }, it.value)
    const wrap = it.tone === 'wrap' || String(it.tone || '').startsWith('reason');
    const reasonColor = it.tone === 'reason-mp' ? '#c084fc' : it.tone === 'reason-ttd' ? '#60a5fa' : it.tone === 'reason' ? '#fbbf24' : '';
    return h$1('div', { style: `font-size: 10px; line-height: 1.7; ${wrap ? 'white-space: normal; word-break: break-word' : 'white-space: nowrap'}` }, [
      h$1('span', { style: reasonColor ? `color: ${reasonColor}; font-weight: 700` : 'color: rgba(255,255,255,0.55)' }, it.label + '：'),
      h$1('span', { style: 'color: rgba(255,255,255,0.95); font-weight: 600' }, it.value) // 2.4.73 老板04:26：只小标题着色，理由保持原色
    ])
  })
}
function mpTipNodes(plan, res) {
  const lines = [];
  const push = (label, value, tone) => { const s = String(value ?? '').trim(); if (s) lines.push({ label, value: s, tone: tone || 'value' }); };
  push('', res.title, 'title');
  push('站点', res.site_name);
  push('画质', qualityWithTags(res));
  push('音频编码', res.audio_encode);  // 2.5.13：原始数据有值就显示，空值 push 自动跳过
  push('大小', (res.size_str || fmtSize(res.size_bytes)) + (packLabel(plan, res) ? '（整包大小）' : ''));
  if (avgPerEpText(res)) push('单集平均', avgPerEpText(res) + '/集');
  if (res.seeders !== undefined && res.seeders !== null) push('做种', String(res.seeders) + ' 人');
  push('优先级', priText(res.pri, res.priority));
  push('促销', res.promotion);
  const grp = String(res.title || '').match(/-([A-Za-z0-9][A-Za-z0-9\-_]{1,20})\s*$/);
  if (grp && !/^(2160p|1080p|720p|4K|WEB|DL|HDR|DV|HEVC|AAC|DDP)$/i.test(grp[1])) push('发布组', grp[1]);
  push('覆盖', coversLabel(plan, res));
  if (packLabel(plan, res)) push('整包', packLabel(plan, res), 'wrap');
  push('详情页', res.page_url, 'wrap');
  return tipNodes(lines)
}
function ttdTipNodes(res) {
  const st = String(res.validate_status || '').toLowerCase();
  if (st === 'invalid' || st === 'fail' || st === 'failed') return []
  if (String(res.validation_label || '').includes('无效')) return []
  const lines = [];
  const push = (label, value, tone) => { const s = String(value ?? '').trim(); if (s) lines.push({ label, value: s, tone: tone || 'value' }); };
  const joinList = (v) => Array.isArray(v) ? v.filter(Boolean).join(' / ') : String(v || '');
  push('', res.source_title, 'title');
  push('发布者', res.sharer);
  const pts = isRe0Points(res) ? (res.is_unlocked ? '已解锁' : (effectivePoints(res) > 0 ? effectivePoints(res) + ' 积分' : '0 分')) : '';
  const badges = [sourceText(res.source), res.provider, pts, res.size || fmtSize(res.size_bytes)].filter(Boolean);
  if (badges.length) push('', badges.join(' · '), 'badges');
  if (res.unlocked_users_count !== undefined && res.unlocked_users_count !== null) push('已解锁', res.unlocked_users_count + ' 人');
  const specTags = Array.isArray(res.resource_spec_tags) ? res.resource_spec_tags.filter(Boolean) : [];
  push('规格', specTags.length ? specTags.join(' · ') : res.resource_specification);
  push('音频编码', res.audio_encode);  // 2.5.13：同上
  if (res.dolby_vision) push('杜比视界', '是');
  push('字幕语言', joinList(res.subtitle_languages));
  push('字幕类型', joinList(res.subtitle_types));
  push('校验', res.validation_label);
  if (res.is_official) push('是否官方', '是');
  push('分享链接', res.share_url, 'wrap');
  push('备注', res.source_msg, 'wrap');
  push('发布时间', res.published_at);
  push('频道标题', res.channel_title);
  return tipNodes(lines)
}
const autoActive = computed$2(() => {
  const aw = meta.value?.auto;
  return props.mode === 'wash' && !!aw && aw.enabled !== false
    && (aw.status === 'running' || aw.status === 'paused')
});
const metaText = computed$2(() => {
  if (props.mode !== 'wash') return ''
  const aw = meta.value?.auto;
  let autoLine = '';
  if (aw) {
    if (aw.enabled === false) autoLine = '自动扫库：已关闭（快捷配置可打开）';
    else if (aw.status === 'running' || aw.status === 'paused') {
      autoLine = `自动扫库${aw.status === 'paused' ? '让路暂停' : '进行中'}：已扫 ${aw.scanned ?? 0}/${aw.total ?? 0} 部（${aw.pct ?? 0}%）`;
      if (aw.current_title) autoLine += ` · 当前《${aw.current_title}》`;
      if (aw.batches) autoLine += ` · 第 ${aw.batch_no ?? 0}/${aw.batches} 批（每批 ${aw.batch_size ?? 10} 部，批间休息 ${aw.rest_seconds ?? 15} 秒）`;
      if (aw.status === 'paused' && aw.pause_reason) autoLine += ` · ${aw.pause_reason}，静默后自动续扫`;
      if (aw.failed_pending) autoLine += ` · 失败待重扫 ${aw.failed_pending} 部`;
      if (aw.new_pending) autoLine += ` · 新入库待小扫 ${aw.new_pending} 部`;
    } else if (aw.status === 'waiting' && aw.next_due_at) {
      const d = new Date(Number(aw.next_due_at) * 1000);
      autoLine = `自动扫库：本轮已完成（扫 ${aw.scanned ?? 0}/${aw.total ?? 0} 部，候选 ${aw.candidates ?? 0} 部），下一轮 ${d.getMonth() + 1}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
    }
  }
  if (!meta.value?.libraries) return autoLine
  let t = `纳入媒体库：${(meta.value.libraries || []).join('、') || '无'}；全库共 ${meta.value.found ?? 0} 部，已扫 ${meta.value.scanned ?? 0} 部`;
  if (meta.value.batches) t += `（分 ${meta.value.batches} 批、每批 ${meta.value.batch_size ?? 10} 部、批间休息 ${meta.value.rest_seconds ?? 15} 秒）`;
  if (meta.value.partial) t += '；扫描进行中，候选分批累积呈现';
  if ((meta.value.excluded || []).length) t += `；未纳入：${meta.value.excluded.join('、')}`;
  return autoLine ? `${autoLine}；${t}` : t
});
// 2.4.58（老板 00:38）：每日积分上限以快捷配置当前值（乐观层）为准，快照是旧值会显示 100 不变。
const dailyCap = computed$2(() => Number(props.dailyCap) || Number(props.snapshot?.quick_config?.daily_points_cap) || 100);
const remain = computed$2(() => Math.max(0, dailyCap.value - (props.todaySpent || 0)));
// 洗版排除（2.4.81 老板 07:40）：全部列表含排除项，默认跳过、手动改选才参与。
const washExcludes = computed$2(() => {
  const src = props.washExcludes || washExcludesData.value || {};
  return { iso: src.iso !== false, bdmv: src.bdmv !== false, strm_no_info: !!src.strm_no_info, wash_protect: src.wash_protect !== false, sensitive: src.sensitive !== false }
});
function planExcluded(plan) {
  if (props.mode !== 'wash') return false
  return (plan.exclude_tags || []).some((t) => washExcludes.value[t])
}
const washableCount = computed$2(() => plans.value.filter((p) => !planExcluded(p)).length);
const baseFilteredPlans = computed$2(() => {
  if (props.mode !== 'wash' || washFilter.value === 'all') return plans.value
  // 2.4.89（老板 13:52）：全部候选胶囊再点切换全部可洗版，隐藏排除项。
  if (washFilter.value === 'washable') return plans.value.filter((p) => !planExcluded(p))
  return plans.value.filter((p) => (p.exclude_tags || []).includes(washFilter.value))
});
function planLibraries(plan) {
  const libs = [];
  for (const x of plan.libraries || []) if (String(x || '').trim()) libs.push(String(x).trim());
  if (plan.library && String(plan.library).trim()) libs.push(String(plan.library).trim());
  for (const nt of plan.notes || []) {
    const m = String(nt).match(/^媒体库：\s*(.+)$/);
    if (m) m[1].split(/[、,，]/).forEach((x) => { if (x.trim()) libs.push(x.trim()); });
  }
  return [...new Set(libs)]
}
const libraryOptions = computed$2(() => {
  const counts = new Map();
  for (const p of baseFilteredPlans.value) for (const lib of planLibraries(p)) counts.set(lib, (counts.get(lib) || 0) + 1);
  // 2.4.73（老板 04:22）：按 Emby 库排序（meta.libraries 为 Emby 媒体库顺序），不是部数。
  const order = new Map((meta.value.libraries || []).map((n, i) => [String(n), i]));
  return [...counts.entries()].map(([name, count]) => ({ name, count }))
    .sort((a, b) => (order.get(a.name) ?? 999) - (order.get(b.name) ?? 999) || a.name.localeCompare(b.name, 'zh'))
});
const filteredPlans = computed$2(() => {
  let list = baseFilteredPlans.value;
  if (libFilter.value) list = list.filter((p) => planLibraries(p).includes(libFilter.value));
  const q = String(searchQuery.value || '').trim().toLowerCase();
  if (q) list = list.filter((p) => String(p.title || '').toLowerCase().includes(q));
  return list
});
// 2.4.87：筛选口径统一含搜索框——批量标签与执行范围同口径，
// 搜了剧名执行只执行搜到的，不再误执行全部。
const filterActive = computed$2(() =>
  (props.mode === 'wash' && washFilter.value !== 'all')
  || !!libFilter.value
  || !!String(searchQuery.value || '').trim());
const emptyText = computed$2(() => {
  const q = String(searchQuery.value || '').trim();
  if (q) return `没有匹配「${q}」的候选，换个关键词或清空搜索`
  if (props.mode === 'wash' && washFilter.value === 'washable') return '全部可洗版下暂无候选（排除项已隐藏，再点全部可洗版切回全部候选）'
  if (props.mode === 'wash' && washFilter.value !== 'all') return '该排除标签下暂无候选'
  if (libFilter.value) return `「${libFilter.value}」库下暂无候选`
  return '暂无候选'
});
function tagCount(tag) {
  return plans.value.filter((p) => (p.exclude_tags || []).includes(tag)).length
}
const totalEps = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) !== 'skip' || !planExcluded(p)).reduce((a, p) => a + (Number(p.missing_count) || 0), 0));
const selMp = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) === 'mp').length);
const selTtd = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) === 'ttd').length);
const selSkip = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) === 'skip').length);
const selMpEps = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) === 'mp').reduce((a, p) => a + (p.mp_plan?.covered_count || 0), 0));
const selTtdEps = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) === 'ttd').reduce((a, p) => a + (p.ttd_plan?.covered_count || 0), 0));
const execEps = computed$2(() => selMpEps.value + selTtdEps.value);
const sumMpRes = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) === 'mp').reduce((a, p) => a + (p.mp_plan?.resource_count || 0), 0));
const selMpResources = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) === 'mp').flatMap((p) => p.mp_plan?.resources || []));
const selTtdResources = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) === 'ttd').flatMap((p) => p.ttd_plan?.resources || []));
const sumMpBytes = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) === 'mp').reduce((a, p) => a + (p.mp_plan?.total_size_bytes || 0), 0));
const sumTtdRes = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) === 'ttd').reduce((a, p) => a + (p.ttd_plan?.resource_count || 0), 0));
const sumTtdBytes = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) === 'ttd').reduce((a, p) => a + (p.ttd_plan?.total_size_bytes || 0), 0));
const needPts = computed$2(() => filteredPlans.value.filter((p) => choiceOf(p) === 'ttd').reduce((a, p) => a + (p.ttd_plan?.total_points || 0), 0));
const overLimit = computed$2(() => needPts.value > remain.value);
const needPtsColor = computed$2(() => (overLimit.value ? 'warning' : undefined));

// 2.4.87：双定时器合并单定时器 + load in-flight 合并，
// 自动扫库刷新与作业轮询不再各开一路重复打接口。
let reloadTimer = null;
let loadSeq = 0;
let loadPromise = null;
function scheduleReload() {
  if (reloadTimer) { clearTimeout(reloadTimer); reloadTimer = null; }
  const aw = meta.value?.auto;
  const autoBusy = props.mode === 'wash' && aw
    && (aw.status === 'running' || aw.status === 'paused');
  const jobBusy = jobRunning.value && !collapsed.value;
  if (autoBusy || jobBusy) reloadTimer = setTimeout(() => load(true), 15000);
}
function load(silent = false) {
  if (loadPromise) return loadPromise
  loadPromise = loadInner(silent).finally(() => { loadPromise = null; });
  return loadPromise
}
async function loadInner(silent = false) {
  const seq = ++loadSeq;
  // 2.4.49（老板 22:05）：刷新/轮询保留旧列表原地更新，不闪加载态；
  // 只有首次无数据才显示正在加载（2.4.87：silent 首次也要有加载态，
  // 不再空白装已加载）。补全洗版一致（共用本组件）。
  if (plans.value.length === 0 && !loadedOnce.value) loading.value = true;
  if (plans.value.length === 0 && !loadedOnce.value) loadFailed.value = false;
  try {
    const data = await api.get(base);
    if (seq !== loadSeq) return
    loadedOnce.value = true;
    if (!silent) visibleCount.value = 30;
    loadFailed.value = false;
    plans.value = Array.isArray(data?.plans) ? data.plans : [];
    choices.value = data?.choices && typeof data.choices === 'object' ? data.choices : {};
    meta.value = data?.meta && typeof data.meta === 'object' ? data.meta : {};
    if (props.mode === 'wash') {
      protectedList.value = Array.isArray(data?.protected) ? data.protected : [];
      washExcludesData.value = data?.wash_excludes && typeof data.wash_excludes === 'object' ? data.wash_excludes : null;
      manualChoices.value = new Set((data?.manual_choices || []).map(String));
    }
    // 2.4.50（老板 22:17）：候选表默认收起，老板点展开查看才展开；
    // 刷新/轮询/扫描推进不改变展开状态。补全洗版一致。
  } catch {
    if (seq !== loadSeq) return
    if (!silent && plans.value.length === 0) loadFailed.value = true;
    else if (!silent) notice.value = { type: 'error', text: '候选表刷新失败，已保留当前列表' };
  } finally { if (seq === loadSeq) loading.value = false; }
  void pollJobRunning();
  // 2.4.48：自动扫库进行/暂停时每 15 秒刷新洗版区进度与累积候选。
  scheduleReload();
}
onUnmounted$2(() => { execPollDead = true; if (reloadTimer) clearTimeout(reloadTimer); if (clearArmTimer) clearTimeout(clearArmTimer); });
// 2.4.48（老板 20:58/20:59）：扫描/收集运行时可展开查看已累积候选，
// 每批自动追加不用刷新；已选方案保留（选择即存服务端），作业未完不执行，
// 收起只折叠不影响作业与已选。补全洗版一致。
async function pollJobRunning() {
  try {
    const p = await api.get('/progress');
    const actionName = props.mode === 'wash' ? '一键洗版' : '一键补全';
    const list = Array.isArray(p?.action_progresses) && p.action_progresses.length
      ? p.action_progresses : [p?.action_progress];
    const running = list.some((ap) => ap && ap.status === 'running'
      && String(ap.action || '').includes(actionName));
    const was = jobRunning.value;
    jobRunning.value = running;
    // 2.4.90（老板 14:40）：切其他页面再回来，执行进度条恢复显示。
    // execProgress 是组件本地状态、重挂载即丢；这里凭后端 phase=execute
    // （旧后端按执行文案兜底）把正在执行的进度恢复并续上轮询。
    const execName = props.mode === 'wash' ? '一键洗版' : '一键补全缺集';
    const ap = list.find((x) => x && String(x.action || '') === execName);
    const isExec = ap && (ap.phase === 'execute'
      || /^(正在准备执行|正在洗版《|正在执行《|洗版执行完成|补全执行完成)/.test(String(ap.message || '')));
    if (isExec && ap.status === 'running' && !execProgress.value.running) {
      execProgress.value = { running: true, current: Number(ap.current || 0), total: Number(ap.total || 0), message: String(ap.message || '正在执行…'), doneText: '' };
      void pollExecProgress();
    } else if (isExec && ap.status === 'done' && !execProgress.value.running && !execProgress.value.doneText) {
      execProgress.value = { running: false, current: Number(ap.current || 0), total: Number(ap.total || 0), message: '', doneText: String(ap.message || '执行完成') };
    }
    if (running && !collapsed.value) {
      scheduleReload();
    } else if (was && !running) {
      // 等当前 load 收尾再刷一次终态（in-flight 合并会吞掉紧贴的调用）
      setTimeout(() => load(true), 60);
    }
  } catch { /* 进度查不到不打扰 */ }
}
function setCollapsed(v) {
  collapsed.value = !!v;
  if (!collapsed.value) void load(true);
  return collapsed.value
}
async function setChoice(plan, choice) {
  bulkMode.value = '';
  const key = String(plan.key);
  const prev = choices.value[key];
  const prevManual = new Set(manualChoices.value);
  choices.value = { ...choices.value, [key]: choice };
  const nextManual = new Set(manualChoices.value);
  if (choice === 'skip') nextManual.delete(key);
  else nextManual.add(key);
  manualChoices.value = nextManual;
  pendingKey.value = key;
  try {
    await api.post(base + '_set_choice', { key, choice });
  } catch (e) {
    const next = { ...choices.value };
    if (prev === undefined) delete next[key];
    else next[key] = prev;
    choices.value = next;
    manualChoices.value = prevManual;
    notice.value = { type: 'error', text: e instanceof Error ? e.message : '保存选择失败' };
  } finally { if (pendingKey.value === key) pendingKey.value = ''; }
}
function sameProtectedTarget(plan, entry) {
  if (plan.tmdb_id && entry.tmdb_id) return String(plan.tmdb_id) === String(entry.tmdb_id) && (plan.kind || 'tv') === (entry.kind || 'tv')
  return String(plan.title || '').trim().toLowerCase() === String(entry.title || '').trim().toLowerCase()
    && String(plan.year || '') === String(entry.year || '') && (plan.kind || 'tv') === (entry.kind || 'tv')
}
function isLibraryNote(nt) { return String(nt || '').startsWith('媒体库') }
function hasLibraryNote(plan) { return (plan.notes || []).some((nt) => isLibraryNote(nt)) }
function isProtectedPlan(plan) {
  return (plan.exclude_tags || []).includes('wash_protect')
    || protectedList.value.some((entry) => sameProtectedTarget(plan, entry))
}
async function toggleProtectPlan(plan) {
  if (protectBusyKey.value) return
  const target = !isProtectedPlan(plan);
  protectBusyKey.value = plan.key;
  try {
    const data = await api.post('/wash_protect', { tmdb_id: plan.tmdb_id || null, kind: plan.kind || 'tv', title: plan.title || '', year: plan.year || null, protected: target });
    protectedList.value = Array.isArray(data?.protected_list) ? data.protected_list : protectedList.value;
    // 同剧多季一并归类：本地同步全部匹配行的标签，不等轮询刷新。
    const entry = { tmdb_id: plan.tmdb_id, kind: plan.kind, title: plan.title, year: plan.year };
    plans.value = plans.value.map((pl) => {
      if (!sameProtectedTarget(pl, entry)) return pl
      const tags = new Set(pl.exclude_tags || []);
      if (target) tags.add('wash_protect'); else tags.delete('wash_protect');
      return { ...pl, exclude_tags: [...tags] }
    });
    notice.value = { type: 'success', text: data?.message || (target ? `已开启洗版保护：《${plan.title}》归入洗版排除类` : `已取消洗版保护：《${plan.title}》`) };
  } catch (e) {
    notice.value = { type: 'error', text: e instanceof Error ? e.message : '洗版保护切换失败' };
  } finally { protectBusyKey.value = ''; }
}
function setWashFilter(v) {
  washFilter.value = v;
  bulkMode.value = '';
  visibleCount.value = 30;
}
function toggleAllWashFilter() {
  setWashFilter(washFilter.value === 'all' ? 'washable' : 'all');
}
function setLibFilter(v) {
  libFilter.value = v;
  bulkMode.value = '';
  visibleCount.value = 30;
}
function bulkBtnProps(mode) {
  const on = bulkMode.value === mode;
  return on
    ? { variant: 'elevated', color: 'primary', prependIcon: 'mdi-check' }
    : { variant: 'outlined' }
}
function bulkTarget(plan, mode, fitState) {
  if (props.mode === 'wash' && (washFilter.value === 'all' || washFilter.value === 'washable') && planExcluded(plan)) return 'skip'
  const hasMp = !!(plan.mp_plan && plan.mp_plan.covered_count > 0);
  const hasTtd = !!(plan.ttd_plan && plan.ttd_plan.covered_count > 0);
  if (mode === 'mp') return hasMp ? 'mp' : 'skip'
  if (mode === 'ttd') return hasTtd ? 'ttd' : 'skip'
  if (mode === 'skip') return 'skip'
  if (mode === 'recommended') return plan.recommended || 'skip'
  if (mode === 'free') {
    if (hasTtd && !(plan.ttd_plan.total_points > 0)) return 'ttd'
    return hasMp ? 'mp' : 'skip'
  }
  if (mode === 'fit') {
    const cur = choiceOf(plan);
    if (cur !== 'ttd') return cur
    const pts = plan.ttd_plan?.total_points || 0;
    if (fitState.used + pts <= remain.value) { fitState.used += pts; return 'ttd' }
    return hasMp ? 'mp' : 'skip'
  }
  return choiceOf(plan)
}
async function bulkChoice(mode) {
  if (bulkBusy.value || !filteredPlans.value.length) return
  const fitState = { used: 0 };
  const next = {};
  for (const plan of filteredPlans.value) next[String(plan.key)] = bulkTarget(plan, mode, fitState);
  const prev = choices.value;
  const prevManual = new Set(manualChoices.value);
  const prevBulkMode = bulkMode.value;
  choices.value = { ...choices.value, ...next };
  const nextManual = new Set(manualChoices.value);
  for (const [k, v] of Object.entries(next)) {
    if (v === 'skip') nextManual.delete(k);
    else nextManual.add(k);
  }
  manualChoices.value = nextManual;
  bulkMode.value = mode;
  bulkBusy.value = true;
  try {
    await api.post(base + '_set_choices', { choices: next });
    notice.value = { type: 'success', text: `批量选择已保存（${filteredPlans.value.length} 部）` };
  } catch (e) {
    choices.value = prev;
    manualChoices.value = prevManual;
    bulkMode.value = prevBulkMode;
    notice.value = { type: 'error', text: e instanceof Error ? e.message : '批量保存选择失败' };
  } finally { bulkBusy.value = false; }
}
async function pollExecProgress() {
  if (execPolling) return
  execPolling = true;
  const actionName = props.mode === 'wash' ? '一键洗版' : '一键补全缺集';
  const deadline = Date.now() + 15 * 60 * 1e3;
  let finished = false;
  let failCount = 0;
  while (Date.now() < deadline && !execPollDead) {
    await new Promise((r) => setTimeout(r, 5e3));
    if (execPollDead) break
    try {
      const p = await api.get('/progress');
      const list = Array.isArray(p?.action_progresses) && p.action_progresses.length
        ? p.action_progresses : [p?.action_progress];
      const ap = list.find((x) => x && String(x.action || '') === actionName);
      if (!ap) continue
      failCount = 0;
      execProgress.value = { running: ap.status === 'running', current: Number(ap.current || 0), total: Number(ap.total || 0), message: String(ap.message || ''), doneText: ap.status === 'done' ? String(ap.message || '执行完成') : '' };
      if (ap.status === 'error') notice.value = { type: 'error', text: String(ap.message || '执行出错') };
      if (ap.status !== 'running') { finished = true; break }
    } catch {
      if (++failCount >= 3) { notice.value = { type: 'error', text: '执行进度查询失败，请刷新页面确认结果' }; finished = true; break }
    }
  }
  execPolling = false;
  if (execPollDead) return
  if (!finished) notice.value = { type: 'error', text: '执行状态未知（等待超时），请刷新页面确认结果' };
  execProgress.value.running = false;
  await load();
}
async function execute() {
  // 2.4.48（老板 20:41）：执行二次确认（照补全口径），确认条汇总集数/积分/双口径大小。
  if (executing.value || execProgress.value.running) return
  execArmed.value = false;
  executing.value = true;
  try {
    // 2.4.75（老板 05:03）：筛选时执行只执行当前筛选的候选，计数同口径。
    const data = await api.post(base + '_execute', filterActive.value ? { keys: filteredPlans.value.map((p) => String(p.key)) } : {});
    notice.value = { type: 'success', text: data?.message || '已开始执行' };
    const initTotal = Number(data?.count) || (selMp.value + selTtd.value) || filteredPlans.value.length;
    execProgress.value = { running: true, current: 0, total: initTotal, message: '正在执行…', doneText: '' };
    void pollExecProgress();
  } catch (e) {
    notice.value = { type: 'error', text: e instanceof Error ? e.message : '执行失败' };
  } finally { executing.value = false; }
}
async function clearAll(restart) {
  // 2.4.62（老板 01:11）：洗版清空二选一，restart=true 断点归零从头扫，
  // restart=false 仅清空保留断点；补全仍单确认清空。
  if (restart === undefined && !clearArmed.value) {
    clearArmed.value = true;
    if (clearArmTimer) clearTimeout(clearArmTimer);
    clearArmTimer = setTimeout(() => { clearArmed.value = false; }, props.mode === 'wash' ? 15e3 : 5e3);
    return
  }
  clearArmed.value = false; restartArmed.value = false; clearing.value = true;
  try {
    const data = await api.post(base + '_clear', restart ? { restart: true } : {});
    if (data?.message) notice.value = { type: 'success', text: data.message };
    await load();
  } catch (e) { notice.value = { type: 'error', text: e instanceof Error ? e.message : '清空失败' }; }
  finally { clearing.value = false; }
}
onMounted$2(load);
__expose({ reload: load, setCollapsed, isCollapsed: () => collapsed.value });

return (_ctx, _cache) => {
  const _component_v_icon = _resolveComponent$2("v-icon");
  const _component_v_spacer = _resolveComponent$2("v-spacer");
  const _component_v_chip = _resolveComponent$2("v-chip");
  const _component_v_text_field = _resolveComponent$2("v-text-field");
  const _component_v_card_title = _resolveComponent$2("v-card-title");
  const _component_v_progress_linear = _resolveComponent$2("v-progress-linear");
  const _component_v_alert = _resolveComponent$2("v-alert");
  const _component_v_btn = _resolveComponent$2("v-btn");
  const _component_v_tooltip = _resolveComponent$2("v-tooltip");
  const _component_v_table = _resolveComponent$2("v-table");
  const _component_v_card_text = _resolveComponent$2("v-card-text");
  const _component_v_card = _resolveComponent$2("v-card");

  return (loading.value || loadFailed.value || plans.value.length > 0 || notice.value || autoActive.value || (__props.mode === 'wash' && protectedList.value.length > 0))
    ? (_openBlock$4(), _createBlock$4(_component_v_card, {
        key: 0,
        class: _normalizeClass$2(["mb-4 gapfill-card", `plan-card-${__props.mode}`])
      }, {
        default: _withCtx$2(() => [
          _createVNode$2(_component_v_card_title, {
            class: "d-flex align-center ga-2 gapfill-header",
            style: _normalizeStyle$1({ 'border-bottom': !collapsed.value ? '1px solid var(--mpt-w-006)' : undefined }),
            title: collapsed.value ? '点击展开候选表' : '点击合上候选表',
            onClick: _cache[4] || (_cache[4] = $event => (collapsed.value = !collapsed.value))
          }, {
            default: _withCtx$2(() => [
              _createVNode$2(_component_v_icon, {
                size: "18",
                color: "var(--mpt-green)"
              }, {
                default: _withCtx$2(() => [
                  _createTextVNode$2(_toDisplayString$2(__props.mode === 'wash' ? 'mdi-auto-fix' : 'mdi-playlist-check'), 1)
                ]),
                _: 1
              }),
              _createElementVNode$2("span", _hoisted_1$2, _toDisplayString$2(collapsed.value ? '▸' : '▾'), 1),
              _createElementVNode$2("span", _hoisted_2$2, _toDisplayString$2(__props.mode === 'wash' ? '一键洗版候选表' : '一键补全缺集候选表'), 1),
              (plans.value.length > 0)
                ? (_openBlock$4(), _createElementBlock$2("span", _hoisted_3$2, "（共 " + _toDisplayString$2(plans.value.length) + " 部）", 1))
                : _createCommentVNode$2("", true),
              _createVNode$2(_component_v_spacer),
              (__props.mode === 'wash' && protectedList.value.length)
                ? (_openBlock$4(), _createBlock$4(_component_v_chip, {
                    key: 1,
                    size: "small",
                    variant: "tonal",
                    color: "success",
                    "prepend-icon": "mdi-shield-check",
                    title: "已开启洗版保护的资源数，展开候选表可查看/取消"
                  }, {
                    default: _withCtx$2(() => [
                      _createTextVNode$2("洗版保护 " + _toDisplayString$2(protectedList.value.length) + " 部", 1)
                    ]),
                    _: 1
                  }))
                : _createCommentVNode$2("", true),
              (__props.mode === 'wash')
                ? (_openBlock$4(), _createBlock$4(_component_v_text_field, {
                    key: 2,
                    modelValue: searchQuery.value,
                    "onUpdate:modelValue": [
                      _cache[0] || (_cache[0] = $event => ((searchQuery).value = $event)),
                      _cache[3] || (_cache[3] = $event => (visibleCount.value = 30))
                    ],
                    class: "plan-search",
                    density: "compact",
                    variant: "outlined",
                    "hide-details": "",
                    clearable: "",
                    "prepend-inner-icon": "mdi-magnify",
                    placeholder: "搜索剧名",
                    onClick: _cache[1] || (_cache[1] = _withModifiers$1(() => {}, ["stop"])),
                    onKeydown: _cache[2] || (_cache[2] = _withModifiers$1(() => {}, ["stop"]))
                  }, null, 8, ["modelValue"]))
                : _createCommentVNode$2("", true)
            ]),
            _: 1
          }, 8, ["style", "title"]),
          (execProgress.value.running)
            ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_4$2, [
                _createElementVNode$2("div", _hoisted_5$2, [
                  _createElementVNode$2("span", null, _toDisplayString$2(execProgress.value.message || '正在执行…'), 1),
                  _createElementVNode$2("span", _hoisted_6$2, _toDisplayString$2(execProgress.value.current) + " / " + _toDisplayString$2(execProgress.value.total) + " 部", 1)
                ]),
                _createVNode$2(_component_v_progress_linear, {
                  "model-value": execProgress.value.total > 0 ? Math.round(execProgress.value.current * 100 / execProgress.value.total) : 0,
                  color: "var(--mpt-green)",
                  height: 6,
                  rounded: ""
                }, null, 8, ["model-value"])
              ]))
            : (execProgress.value.doneText)
              ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_7$2, _toDisplayString$2(execProgress.value.doneText), 1))
              : _createCommentVNode$2("", true),
          (!collapsed.value)
            ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 2 }, [
                _createVNode$2(_component_v_card_text, { style: {"padding":"16px 20px 0"} }, {
                  default: _withCtx$2(() => [
                    (notice.value)
                      ? (_openBlock$4(), _createBlock$4(_component_v_alert, {
                          key: 0,
                          type: notice.value.type,
                          variant: "tonal",
                          density: "compact",
                          closable: "",
                          class: "mb-3",
                          "onClick:close": _cache[5] || (_cache[5] = $event => (notice.value = null))
                        }, {
                          default: _withCtx$2(() => [
                            _createTextVNode$2(_toDisplayString$2(notice.value.text), 1)
                          ]),
                          _: 1
                        }, 8, ["type"]))
                      : _createCommentVNode$2("", true),
                    (__props.mode === 'wash' && metaText.value)
                      ? (_openBlock$4(), _createBlock$4(_component_v_alert, {
                          key: 1,
                          type: "info",
                          variant: "tonal",
                          density: "compact",
                          class: "mb-3"
                        }, {
                          default: _withCtx$2(() => [
                            _createTextVNode$2(_toDisplayString$2(metaText.value), 1)
                          ]),
                          _: 1
                        }))
                      : _createCommentVNode$2("", true),
                    (loading.value && plans.value.length === 0 && !loadedOnce.value)
                      ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 2 }, [
                          _createVNode$2(_component_v_progress_linear, {
                            indeterminate: "",
                            color: "primary",
                            class: "mb-3"
                          }),
                          _cache[33] || (_cache[33] = _createElementVNode$2("div", { class: "text-caption text-medium-emphasis" }, "正在加载候选表…", -1))
                        ], 64))
                      : (loadFailed.value)
                        ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 3 }, [
                            _createVNode$2(_component_v_alert, {
                              type: "warning",
                              variant: "tonal",
                              density: "compact",
                              class: "mb-3"
                            }, {
                              default: _withCtx$2(() => [...(_cache[34] || (_cache[34] = [
                                _createTextVNode$2("候选表加载失败，请点“重新加载”重试。", -1)
                              ]))]),
                              _: 1
                            }),
                            _createVNode$2(_component_v_btn, {
                              color: "primary",
                              variant: "outlined",
                              size: "small",
                              onClick: load
                            }, {
                              default: _withCtx$2(() => [...(_cache[35] || (_cache[35] = [
                                _createTextVNode$2("重新加载", -1)
                              ]))]),
                              _: 1
                            })
                          ], 64))
                        : (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 4 }, [
                            (__props.mode === 'wash' || plans.value.length > 0)
                              ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_8$2, [
                                  (__props.mode === 'wash')
                                    ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 0 }, [
                                        _cache[36] || (_cache[36] = _createElementVNode$2("span", {
                                          class: "plan-toolbar-label",
                                          style: {"flex-shrink":"0","width":"52px"}
                                        }, "筛选：", -1)),
                                        _createVNode$2(_component_v_btn, {
                                          size: "x-small",
                                          rounded: "lg",
                                          variant: (washFilter.value === 'all' || washFilter.value === 'washable') ? 'elevated' : 'outlined',
                                          color: washFilter.value === 'washable' ? 'success' : (washFilter.value === 'all' ? 'primary' : undefined),
                                          style: _normalizeStyle$1(washFilter.value === 'washable' ? 'background: #16a34a; color: #fff' : ''),
                                          onClick: _withModifiers$1(toggleAllWashFilter, ["stop"]),
                                          title: washFilter.value === 'washable' ? '全部可洗版：已隐藏洗版排除项；再点切回全部候选' : '全部候选含已开启洗版排除的 ISO/原盘/情色/洗版保护/无信息STRM，排除项默认选择跳过、不直接参与洗版，手动改选 MP/TTD 后才参与；再点切换为全部可洗版（隐藏排除项）'
                                        }, {
                                          default: _withCtx$2(() => [
                                            _createTextVNode$2(_toDisplayString$2(washFilter.value === 'washable' ? `全部可洗版（${washableCount.value} 部）` : `全部候选（${plans.value.length} 部）`), 1)
                                          ]),
                                          _: 1
                                        }, 8, ["variant", "color", "style", "title"]),
                                        _createVNode$2(_component_v_btn, {
                                          size: "x-small",
                                          rounded: "lg",
                                          class: _normalizeClass$2(['filter-pill', washFilter.value === 'iso' ? '' : (washExcludes.value.iso ? 'wash-filter-pill--on' : 'wash-filter-pill--off')]),
                                          variant: washFilter.value === 'iso' ? 'elevated' : 'outlined',
                                          color: washFilter.value === 'iso' ? 'primary' : undefined,
                                          title: "现有文件为 ISO 的资源",
                                          onClick: _cache[6] || (_cache[6] = _withModifiers$1($event => (setWashFilter('iso')), ["stop"]))
                                        }, {
                                          default: _withCtx$2(() => [
                                            _createTextVNode$2("ISO（" + _toDisplayString$2(tagCount('iso')) + " 部）", 1)
                                          ]),
                                          _: 1
                                        }, 8, ["class", "variant", "color"]),
                                        _createVNode$2(_component_v_btn, {
                                          size: "x-small",
                                          rounded: "lg",
                                          class: _normalizeClass$2(['filter-pill', washFilter.value === 'bdmv' ? '' : (washExcludes.value.bdmv ? 'wash-filter-pill--on' : 'wash-filter-pill--off')]),
                                          variant: washFilter.value === 'bdmv' ? 'elevated' : 'outlined',
                                          color: washFilter.value === 'bdmv' ? 'primary' : undefined,
                                          title: "原盘 BDMV 资源",
                                          onClick: _cache[7] || (_cache[7] = _withModifiers$1($event => (setWashFilter('bdmv')), ["stop"]))
                                        }, {
                                          default: _withCtx$2(() => [
                                            _createTextVNode$2("原盘（" + _toDisplayString$2(tagCount('bdmv')) + " 部）", 1)
                                          ]),
                                          _: 1
                                        }, 8, ["class", "variant", "color"]),
                                        _createVNode$2(_component_v_btn, {
                                          size: "x-small",
                                          rounded: "lg",
                                          class: _normalizeClass$2(['filter-pill', washFilter.value === 'sensitive' ? '' : (washExcludes.value.sensitive ? 'wash-filter-pill--on' : 'wash-filter-pill--off')]),
                                          variant: washFilter.value === 'sensitive' ? 'elevated' : 'outlined',
                                          color: washFilter.value === 'sensitive' ? 'primary' : undefined,
                                          title: "情色资源（按 tmdb_id 查 TMDB 类型判定：adult/softcore/关键词/成人分级，不按库名）（纳入扫描产候选，全部列表显示、默认跳过）",
                                          onClick: _cache[8] || (_cache[8] = _withModifiers$1($event => (setWashFilter('sensitive')), ["stop"]))
                                        }, {
                                          default: _withCtx$2(() => [
                                            _createTextVNode$2("情色（" + _toDisplayString$2(tagCount('sensitive')) + " 部）", 1)
                                          ]),
                                          _: 1
                                        }, 8, ["class", "variant", "color"]),
                                        _createVNode$2(_component_v_btn, {
                                          size: "x-small",
                                          rounded: "lg",
                                          class: _normalizeClass$2(['filter-pill', washFilter.value === 'wash_protect' ? '' : (washExcludes.value.wash_protect ? 'wash-filter-pill--on' : 'wash-filter-pill--off')]),
                                          variant: washFilter.value === 'wash_protect' ? 'elevated' : 'outlined',
                                          color: washFilter.value === 'wash_protect' ? 'primary' : undefined,
                                          "prepend-icon": "mdi-shield-outline",
                                          title: "点了洗版保护的资源，可在此查看/取消",
                                          onClick: _cache[9] || (_cache[9] = _withModifiers$1($event => (setWashFilter('wash_protect')), ["stop"]))
                                        }, {
                                          default: _withCtx$2(() => [
                                            _createTextVNode$2("洗版保护（" + _toDisplayString$2(tagCount('wash_protect')) + " 部）", 1)
                                          ]),
                                          _: 1
                                        }, 8, ["class", "variant", "color"]),
                                        _createVNode$2(_component_v_btn, {
                                          size: "x-small",
                                          rounded: "lg",
                                          class: _normalizeClass$2(['filter-pill', washFilter.value === 'strm_no_info' ? '' : (washExcludes.value.strm_no_info ? 'wash-filter-pill--on' : 'wash-filter-pill--off')]),
                                          variant: washFilter.value === 'strm_no_info' ? 'elevated' : 'outlined',
                                          color: washFilter.value === 'strm_no_info' ? 'primary' : undefined,
                                          title: "信息缺失的 STRM 资源",
                                          onClick: _cache[10] || (_cache[10] = _withModifiers$1($event => (setWashFilter('strm_no_info')), ["stop"]))
                                        }, {
                                          default: _withCtx$2(() => [
                                            _createTextVNode$2("无信息STRM（" + _toDisplayString$2(tagCount('strm_no_info')) + " 部）", 1)
                                          ]),
                                          _: 1
                                        }, 8, ["class", "variant", "color"])
                                      ], 64))
                                    : _createCommentVNode$2("", true),
                                  (__props.mode === 'wash' && plans.value.length > 0)
                                    ? (_openBlock$4(), _createElementBlock$2("span", _hoisted_9$2))
                                    : _createCommentVNode$2("", true),
                                  (plans.value.length > 0)
                                    ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 2 }, [
                                        _createElementVNode$2("span", _hoisted_10$2, "批量选择（" + _toDisplayString$2(filterActive.value ? '当前筛选' : '全部') + " " + _toDisplayString$2(filteredPlans.value.length) + " 部）：", 1),
                                        _createVNode$2(_component_v_btn, _mergeProps$2({
                                          size: "x-small",
                                          rounded: "lg",
                                          class: "filter-pill"
                                        }, bulkBtnProps('mp'), {
                                          disabled: bulkBusy.value,
                                          onClick: _cache[11] || (_cache[11] = _withModifiers$1($event => (bulkChoice('mp')), ["stop"]))
                                        }), {
                                          default: _withCtx$2(() => [...(_cache[37] || (_cache[37] = [
                                            _createTextVNode$2("全选 MP", -1)
                                          ]))]),
                                          _: 1
                                        }, 16, ["disabled"]),
                                        _createVNode$2(_component_v_btn, _mergeProps$2({
                                          size: "x-small",
                                          rounded: "lg",
                                          class: "filter-pill"
                                        }, bulkBtnProps('ttd'), {
                                          disabled: bulkBusy.value,
                                          onClick: _cache[12] || (_cache[12] = _withModifiers$1($event => (bulkChoice('ttd')), ["stop"]))
                                        }), {
                                          default: _withCtx$2(() => [...(_cache[38] || (_cache[38] = [
                                            _createTextVNode$2("全选 TTD", -1)
                                          ]))]),
                                          _: 1
                                        }, 16, ["disabled"]),
                                        _createVNode$2(_component_v_btn, _mergeProps$2({
                                          size: "x-small",
                                          rounded: "lg",
                                          class: "filter-pill"
                                        }, bulkBtnProps('free'), {
                                          disabled: bulkBusy.value,
                                          onClick: _cache[13] || (_cache[13] = _withModifiers$1($event => (bulkChoice('free')), ["stop"])),
                                          title: "TTD 免费的选 TTD，其余有 MP 选 MP、没有跳过"
                                        }), {
                                          default: _withCtx$2(() => [...(_cache[39] || (_cache[39] = [
                                            _createTextVNode$2("只选免费", -1)
                                          ]))]),
                                          _: 1
                                        }, 16, ["disabled"]),
                                        _createVNode$2(_component_v_btn, _mergeProps$2({
                                          size: "x-small",
                                          rounded: "lg",
                                          class: "filter-pill"
                                        }, bulkBtnProps('fit'), {
                                          disabled: bulkBusy.value,
                                          onClick: _cache[14] || (_cache[14] = _withModifiers$1($event => (bulkChoice('fit')), ["stop"])),
                                          title: "所选 TTD 积分控制在剩余每日额度内，超出的改选 MP、没有 MP 跳过"
                                        }), {
                                          default: _withCtx$2(() => [...(_cache[40] || (_cache[40] = [
                                            _createTextVNode$2("超额度改 MP", -1)
                                          ]))]),
                                          _: 1
                                        }, 16, ["disabled"]),
                                        _createVNode$2(_component_v_btn, _mergeProps$2({
                                          size: "x-small",
                                          rounded: "lg",
                                          class: "filter-pill"
                                        }, bulkBtnProps('skip'), {
                                          disabled: bulkBusy.value,
                                          onClick: _cache[15] || (_cache[15] = _withModifiers$1($event => (bulkChoice('skip')), ["stop"]))
                                        }), {
                                          default: _withCtx$2(() => [...(_cache[41] || (_cache[41] = [
                                            _createTextVNode$2("全跳过", -1)
                                          ]))]),
                                          _: 1
                                        }, 16, ["disabled"]),
                                        _createVNode$2(_component_v_btn, _mergeProps$2({
                                          size: "x-small",
                                          rounded: "lg",
                                          class: "filter-pill"
                                        }, bulkBtnProps('recommended'), {
                                          disabled: bulkBusy.value,
                                          onClick: _cache[16] || (_cache[16] = _withModifiers$1($event => (bulkChoice('recommended')), ["stop"]))
                                        }), {
                                          default: _withCtx$2(() => [...(_cache[42] || (_cache[42] = [
                                            _createTextVNode$2("恢复推荐", -1)
                                          ]))]),
                                          _: 1
                                        }, 16, ["disabled"]),
                                        (bulkBusy.value)
                                          ? (_openBlock$4(), _createElementBlock$2("span", _hoisted_11$1, "保存中…"))
                                          : _createCommentVNode$2("", true)
                                      ], 64))
                                    : _createCommentVNode$2("", true)
                                ]))
                              : _createCommentVNode$2("", true),
                            (loadedOnce.value && plans.value.length === 0 && !loading.value)
                              ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_12$1, _toDisplayString$2(__props.mode === 'wash' ? '暂无洗版候选（自动扫库/手动扫描发现可升级资源后出现在这里）' : '暂无补全候选（收集缺集后出现在这里）'), 1))
                              : _createCommentVNode$2("", true),
                            (plans.value.length > 0 && libraryOptions.value.length > 0)
                              ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_13$1, [
                                  _cache[43] || (_cache[43] = _createElementVNode$2("span", {
                                    class: "plan-toolbar-label",
                                    style: {"flex-shrink":"0","width":"52px","height":"24px","line-height":"24px"}
                                  }, "媒体库：", -1)),
                                  _createVNode$2(_component_v_btn, {
                                    size: "x-small",
                                    rounded: "lg",
                                    variant: libFilter.value === '' ? 'elevated' : 'outlined',
                                    color: libFilter.value === '' ? 'primary' : undefined,
                                    class: _normalizeClass$2(libFilter.value === '' ? 'lib-pill lib-pill--on' : 'lib-pill'),
                                    onClick: _cache[17] || (_cache[17] = _withModifiers$1($event => (setLibFilter('')), ["stop"]))
                                  }, {
                                    default: _withCtx$2(() => [
                                      _createTextVNode$2("全部库（" + _toDisplayString$2(baseFilteredPlans.value.length) + " 部）", 1)
                                    ]),
                                    _: 1
                                  }, 8, ["variant", "color", "class"]),
                                  _createElementVNode$2("div", _hoisted_14$1, [
                                    (_openBlock$4(true), _createElementBlock$2(_Fragment$2, null, _renderList$2(libraryOptions.value, (lib) => {
                                      return (_openBlock$4(), _createBlock$4(_component_v_btn, {
                                        key: lib.name,
                                        size: "x-small",
                                        rounded: "lg",
                                        variant: libFilter.value === lib.name ? 'elevated' : 'outlined',
                                        color: libFilter.value === lib.name ? 'primary' : undefined,
                                        class: _normalizeClass$2(libFilter.value === lib.name ? 'lib-pill lib-pill--on' : 'lib-pill'),
                                        onClick: _withModifiers$1($event => (setLibFilter(libFilter.value === lib.name ? '' : lib.name)), ["stop"])
                                      }, {
                                        default: _withCtx$2(() => [
                                          _createTextVNode$2(_toDisplayString$2(lib.name) + "（" + _toDisplayString$2(lib.count) + " 部）", 1)
                                        ]),
                                        _: 2
                                      }, 1032, ["variant", "color", "class", "onClick"]))
                                    }), 128))
                                  ])
                                ]))
                              : _createCommentVNode$2("", true),
                            (plans.value.length > 0)
                              ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_15$1, [
                                  _createVNode$2(_component_v_table, {
                                    density: "compact",
                                    class: "gapfill-table"
                                  }, {
                                    default: _withCtx$2(() => [
                                      _cache[64] || (_cache[64] = _createElementVNode$2("colgroup", null, [
                                        _createElementVNode$2("col", { style: {"width":"28%"} }),
                                        _createElementVNode$2("col", { style: {"width":"25%"} }),
                                        _createElementVNode$2("col", { style: {"width":"23%"} }),
                                        _createElementVNode$2("col", { style: {"width":"24%"} })
                                      ], -1)),
                                      _createElementVNode$2("thead", null, [
                                        _createElementVNode$2("tr", null, [
                                          _createElementVNode$2("th", _hoisted_16$1, _toDisplayString$2(__props.mode === 'wash' ? '可洗版的资源' : '缺少的资源'), 1),
                                          _cache[44] || (_cache[44] = _createElementVNode$2("th", { class: "text-start" }, "MP 资源", -1)),
                                          _cache[45] || (_cache[45] = _createElementVNode$2("th", { class: "text-start" }, "TTD 资源", -1)),
                                          _cache[46] || (_cache[46] = _createElementVNode$2("th", { class: "text-center" }, "推荐方式", -1))
                                        ])
                                      ]),
                                      _createElementVNode$2("tbody", null, [
                                        (filteredPlans.value.length === 0)
                                          ? (_openBlock$4(), _createElementBlock$2("tr", _hoisted_17$1, [
                                              _createElementVNode$2("td", _hoisted_18$1, _toDisplayString$2(emptyText.value), 1)
                                            ]))
                                          : _createCommentVNode$2("", true),
                                        (_openBlock$4(true), _createElementBlock$2(_Fragment$2, null, _renderList$2(visiblePlans.value, (plan) => {
                                          return (_openBlock$4(), _createElementBlock$2("tr", {
                                            key: plan.key
                                          }, [
                                            _createElementVNode$2("td", null, [
                                              _createElementVNode$2("div", _hoisted_19$1, [
                                                (posterFor(plan))
                                                  ? (_openBlock$4(), _createElementBlock$2("img", {
                                                      key: 0,
                                                      src: posterFor(plan),
                                                      alt: "",
                                                      loading: "lazy",
                                                      decoding: "async",
                                                      title: "点击海报看详情",
                                                      style: {"width":"42px","height":"63px","object-fit":"cover","border-radius":"6px","flex-shrink":"0","cursor":"pointer"},
                                                      onClick: _withModifiers$1($event => (openDetail(plan)), ["stop"]),
                                                      onError: _cache[18] || (_cache[18] = $event => ($event.target.style.display = 'none'))
                                                    }, null, 40, _hoisted_20$1))
                                                  : (_openBlock$4(), _createElementBlock$2("div", {
                                                      key: 1,
                                                      title: "暂无海报，重新扫描后有；点击看详情",
                                                      style: {"width":"42px","height":"63px","border-radius":"6px","flex-shrink":"0","background":"var(--mpt-w-008)","color":"var(--mpt-text-3)","display":"flex","align-items":"center","justify-content":"center","font-size":"20px","font-weight":"700","cursor":"pointer"},
                                                      onClick: _withModifiers$1($event => (openDetail(plan)), ["stop"])
                                                    }, _toDisplayString$2(String(plan.title || '?').charAt(0)), 9, _hoisted_21$1)),
                                                _createElementVNode$2("div", _hoisted_22$1, [
                                                  _createElementVNode$2("div", _hoisted_23$1, [
                                                    _createElementVNode$2("span", _hoisted_24$1, [
                                                      _createTextVNode$2("《" + _toDisplayString$2(fullTitle(plan)) + "》", 1),
                                                      _createVNode$2(_component_v_tooltip, {
                                                        activator: "parent",
                                                        location: "top",
                                                        "max-width": 480
                                                      }, {
                                                        default: _withCtx$2(() => [
                                                          _createElementVNode$2("div", _hoisted_25$1, [
                                                            _createVNode$2(_sfc_main$5, {
                                                              nodes: leftTipNodes(plan)
                                                            }, null, 8, ["nodes"])
                                                          ])
                                                        ]),
                                                        _: 2
                                                      }, 1024)
                                                    ]),
                                                    _createVNode$2(_component_v_chip, {
                                                      size: "x-small",
                                                      variant: "tonal",
                                                      color: "info",
                                                      class: "gapfill-pack-chip",
                                                      style: {"margin-right":"20px"}
                                                    }, {
                                                      default: _withCtx$2(() => [
                                                        _createTextVNode$2("共 " + _toDisplayString$2(plan.missing_count) + " 集", 1)
                                                      ]),
                                                      _: 2
                                                    }, 1024)
                                                  ]),
                                                  _createElementVNode$2("div", _hoisted_26$1, [
                                                    _createElementVNode$2("span", null, _toDisplayString$2(leftEpsDisplay(plan)), 1),
                                                    (leftEpsLong(plan))
                                                      ? (_openBlock$4(), _createElementBlock$2("button", {
                                                          key: 0,
                                                          style: {"background":"transparent","border":"none","color":"var(--mpt-blue-sub)","font-size":"12px","font-weight":"700","text-decoration":"underline","text-underline-offset":"3px","padding":"0","margin-left":"6px","cursor":"pointer"},
                                                          onClick: _withModifiers$1($event => (toggleExpand(plan.key + ':eps')), ["stop"])
                                                        }, _toDisplayString$2(expanded.value.has(plan.key + ':eps') ? '收起' : '展开全部'), 9, _hoisted_27$1))
                                                      : _createCommentVNode$2("", true)
                                                  ]),
                                                  (metaParts(plan))
                                                    ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_28$1, [
                                                        (metaParts(plan).st)
                                                          ? (_openBlock$4(), _createElementBlock$2("span", {
                                                              key: 0,
                                                              style: _normalizeStyle$1({ color: metaParts(plan).stColor || 'inherit', fontWeight: 600 })
                                                            }, _toDisplayString$2(metaParts(plan).st), 5))
                                                          : _createCommentVNode$2("", true),
                                                        _createTextVNode$2(_toDisplayString$2(metaParts(plan).rest ? (metaParts(plan).st ? ' · ' : '') + metaParts(plan).rest : ''), 1)
                                                      ]))
                                                    : _createCommentVNode$2("", true),
                                                  (__props.mode === 'wash' && washReasonLines(plan).length)
                                                    ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_29$1, [
                                                        (_openBlock$4(true), _createElementBlock$2(_Fragment$2, null, _renderList$2(washReasonLines(plan), (ln) => {
                                                          return (_openBlock$4(), _createElementBlock$2("div", {
                                                            key: ln.ch,
                                                            class: "text-caption text-medium-emphasis",
                                                            style: {"font-size":"12px","line-height":"1.7","word-break":"break-word"}
                                                          }, [
                                                            _createElementVNode$2("span", {
                                                              style: _normalizeStyle$1({ color: ln.color, fontWeight: 700 })
                                                            }, _toDisplayString$2(ln.ch) + "：", 5),
                                                            _createTextVNode$2(_toDisplayString$2(reasonDisplay(plan, ln)), 1),
                                                            (ln.text.length > 180)
                                                              ? (_openBlock$4(), _createElementBlock$2("button", {
                                                                  key: 0,
                                                                  style: {"background":"transparent","border":"none","color":"var(--mpt-blue-sub)","font-size":"12px","font-weight":"700","text-decoration":"underline","text-underline-offset":"3px","padding":"0","margin-left":"6px","cursor":"pointer"},
                                                                  onClick: _withModifiers$1($event => (toggleExpand(plan.key + ':reason')), ["stop"])
                                                                }, _toDisplayString$2(expanded.value.has(plan.key + ':reason') ? '收起' : '展开全部'), 9, _hoisted_30$1))
                                                              : _createCommentVNode$2("", true)
                                                          ]))
                                                        }), 128))
                                                      ]))
                                                    : _createCommentVNode$2("", true),
                                                  (plan.organized_not_in_emby_count)
                                                    ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_31$1, "已整理未入库 · 疑似 Emby 入库故障：已整理 " + _toDisplayString$2(plan.organized_not_in_emby_count) + " 集" + _toDisplayString$2(organizedRangesText(plan)) + "，Emby 还没登记。已默认跳过，请先核查 Emby，再决定要不要继续补。", 1))
                                                    : _createCommentVNode$2("", true),
                                                  ((plan.notes || []).length)
                                                    ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_32$1, [
                                                        (_openBlock$4(true), _createElementBlock$2(_Fragment$2, null, _renderList$2(plan.notes, (nt, ni) => {
                                                          return (_openBlock$4(), _createElementBlock$2("div", {
                                                            key: ni,
                                                            class: "text-caption text-medium-emphasis",
                                                            style: {"font-size":"12px","line-height":"1.7","word-break":"break-word","display":"flex","align-items":"center","gap":"8px"}
                                                          }, [
                                                            _createElementVNode$2("span", _hoisted_33$1, _toDisplayString$2(nt), 1),
                                                            (__props.mode === 'wash' && isLibraryNote(nt))
                                                              ? (_openBlock$4(), _createBlock$4(_component_v_btn, {
                                                                  key: 0,
                                                                  size: "x-small",
                                                                  rounded: "lg",
                                                                  variant: isProtectedPlan(plan) ? 'elevated' : 'outlined',
                                                                  color: isProtectedPlan(plan) ? 'success' : undefined,
                                                                  "prepend-icon": isProtectedPlan(plan) ? 'mdi-shield-check' : 'mdi-shield-outline',
                                                                  loading: protectBusyKey.value === plan.key,
                                                                  style: _normalizeStyle$1(`margin-left: auto; margin-right: 20px; flex-shrink: 0; height: 20px; min-height: 20px; font-size: 11px; padding: 0 8px; ${isProtectedPlan(plan) ? '' : 'color: var(--mpt-text-3); border-color: rgba(var(--v-theme-on-surface), 0.28)'}`),
                                                                  title: isProtectedPlan(plan) ? '已归入洗版排除·洗版保护类，点击取消保护' : '点一下归入洗版排除·洗版保护类（同剧多季一并），全部列表显示、默认跳过',
                                                                  onClick: _withModifiers$1($event => (toggleProtectPlan(plan)), ["stop"])
                                                                }, {
                                                                  default: _withCtx$2(() => [...(_cache[47] || (_cache[47] = [
                                                                    _createTextVNode$2("洗版保护", -1)
                                                                  ]))]),
                                                                  _: 1
                                                                }, 8, ["variant", "color", "prepend-icon", "loading", "style", "title", "onClick"]))
                                                              : _createCommentVNode$2("", true)
                                                          ]))
                                                        }), 128))
                                                      ]))
                                                    : _createCommentVNode$2("", true),
                                                  (__props.mode === 'wash' && ((plan.exclude_tags || []).length || !hasLibraryNote(plan)))
                                                    ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_34$1, [
                                                        ((plan.exclude_tags || []).includes('iso'))
                                                          ? (_openBlock$4(), _createBlock$4(_component_v_chip, {
                                                              key: 0,
                                                              size: "x-small",
                                                              variant: "tonal",
                                                              color: "warning",
                                                              title: "现有文件为 ISO，已归入洗版排除·ISO 类"
                                                            }, {
                                                              default: _withCtx$2(() => [...(_cache[48] || (_cache[48] = [
                                                                _createTextVNode$2("ISO", -1)
                                                              ]))]),
                                                              _: 1
                                                            }))
                                                          : _createCommentVNode$2("", true),
                                                        ((plan.exclude_tags || []).includes('bdmv'))
                                                          ? (_openBlock$4(), _createBlock$4(_component_v_chip, {
                                                              key: 1,
                                                              size: "x-small",
                                                              variant: "tonal",
                                                              color: "warning",
                                                              title: "原盘 BDMV，已归入洗版排除·原盘类"
                                                            }, {
                                                              default: _withCtx$2(() => [...(_cache[49] || (_cache[49] = [
                                                                _createTextVNode$2("原盘", -1)
                                                              ]))]),
                                                              _: 1
                                                            }))
                                                          : _createCommentVNode$2("", true),
                                                        ((plan.exclude_tags || []).includes('strm_no_info'))
                                                          ? (_openBlock$4(), _createBlock$4(_component_v_chip, {
                                                              key: 2,
                                                              size: "x-small",
                                                              variant: "tonal",
                                                              color: "warning",
                                                              title: "信息缺失的 STRM，已归入洗版排除·无信息STRM类"
                                                            }, {
                                                              default: _withCtx$2(() => [...(_cache[50] || (_cache[50] = [
                                                                _createTextVNode$2("无信息STRM", -1)
                                                              ]))]),
                                                              _: 1
                                                            }))
                                                          : _createCommentVNode$2("", true),
                                                        (!hasLibraryNote(plan))
                                                          ? (_openBlock$4(), _createBlock$4(_component_v_btn, {
                                                              key: 3,
                                                              size: "x-small",
                                                              rounded: "lg",
                                                              variant: isProtectedPlan(plan) ? 'elevated' : 'outlined',
                                                              color: isProtectedPlan(plan) ? 'success' : undefined,
                                                              style: _normalizeStyle$1(`height: 20px; min-height: 20px; font-size: 11px; padding: 0 8px; ${isProtectedPlan(plan) ? '' : 'color: var(--mpt-text-3); border-color: rgba(var(--v-theme-on-surface), 0.28)'}`),
                                                              "prepend-icon": isProtectedPlan(plan) ? 'mdi-shield-check' : 'mdi-shield-outline',
                                                              loading: protectBusyKey.value === plan.key,
                                                              title: isProtectedPlan(plan) ? '已归入洗版排除·洗版保护类，点击取消保护' : '点一下归入洗版排除·洗版保护类（同剧多季一并），全部列表显示、默认跳过',
                                                              onClick: _withModifiers$1($event => (toggleProtectPlan(plan)), ["stop"])
                                                            }, {
                                                              default: _withCtx$2(() => [...(_cache[51] || (_cache[51] = [
                                                                _createTextVNode$2("洗版保护", -1)
                                                              ]))]),
                                                              _: 1
                                                            }, 8, ["variant", "color", "style", "prepend-icon", "loading", "title", "onClick"]))
                                                          : _createCommentVNode$2("", true)
                                                      ]))
                                                    : _createCommentVNode$2("", true)
                                                ])
                                              ])
                                            ]),
                                            _createElementVNode$2("td", null, [
                                              (plan.mp_plan && plan.mp_plan.covered_count > 0)
                                                ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 0 }, [
                                                    _createElementVNode$2("div", _hoisted_35$1, [
                                                      _createElementVNode$2("span", null, [
                                                        _createElementVNode$2("a", {
                                                          href: mpResUrl(plan, (plan.mp_plan.resources || [])[0] || {}),
                                                          target: "_blank",
                                                          rel: "noopener noreferrer",
                                                          title: "点击跳 MP 搜索结果",
                                                          style: {"color":"inherit","text-decoration":"none","cursor":"pointer"},
                                                          onClick: _cache[19] || (_cache[19] = _withModifiers$1(() => {}, ["stop"]))
                                                        }, _toDisplayString$2(sideKindLabel(plan, plan.mp_plan, 'MP')) + " · 覆盖 " + _toDisplayString$2(plan.mp_plan.covered_count) + " 集 · " + _toDisplayString$2(plan.mp_plan.resource_count) + " 个资源", 9, _hoisted_36$1),
                                                        _createVNode$2(_component_v_tooltip, {
                                                          activator: "parent",
                                                          location: "top",
                                                          "max-width": 480
                                                        }, {
                                                          default: _withCtx$2(() => [
                                                            _createElementVNode$2("div", _hoisted_37$1, [
                                                              _createVNode$2(_sfc_main$5, {
                                                                nodes: planSideTipNodes(plan, plan.mp_plan, 'MP')
                                                              }, null, 8, ["nodes"])
                                                            ])
                                                          ]),
                                                          _: 2
                                                        }, 1024)
                                                      ])
                                                    ]),
                                                    _createElementVNode$2("div", _hoisted_38$1, _toDisplayString$2(sizeLineText(plan.mp_plan)) + _toDisplayString$2(_unref(stripWebDl)(plan.mp_plan.quality_summary) ? ` · ${_unref(stripWebDl)(plan.mp_plan.quality_summary)}` : ''), 1),
                                                    _createElementVNode$2("button", {
                                                      style: _normalizeStyle$1(expanded.value.has(plan.key + ':mp') ? 'background: transparent; border: none; color: var(--mpt-gold, #fbbf24); font-size: 12px; font-weight: 700; text-decoration: underline; text-underline-offset: 3px; padding: 0; margin-top: 2px; cursor: pointer' : 'background: transparent; border: none; color: var(--mpt-blue-sub); font-size: 12px; font-weight: 700; text-decoration: underline; text-underline-offset: 3px; padding: 0; margin-top: 2px; cursor: pointer'),
                                                      onClick: _withModifiers$1($event => (toggleExpand(plan.key + ':mp')), ["stop"])
                                                    }, _toDisplayString$2(expanded.value.has(plan.key + ':mp') ? '收起明细' : '展开明细'), 13, _hoisted_39$1),
                                                    (expanded.value.has(plan.key + ':mp'))
                                                      ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_40$1, [
                                                          (_openBlock$4(true), _createElementBlock$2(_Fragment$2, null, _renderList$2(sortedResources(plan, plan.mp_plan), (res, i) => {
                                                            return (_openBlock$4(), _createElementBlock$2("div", {
                                                              key: i,
                                                              class: "text-caption",
                                                              style: {"color":"var(--mpt-text-2)","margin-bottom":"10px","padding-bottom":"8px","border-bottom":"1px dashed var(--mpt-w-008)","line-height":"1.7"}
                                                            }, [
                                                              _createElementVNode$2("span", _hoisted_41$1, _toDisplayString$2(i + 1) + ". ", 1),
                                                              _createElementVNode$2("span", _hoisted_42$1, _toDisplayString$2(resKindLabel(plan, res, 'MP')) + " · ", 1),
                                                              _createElementVNode$2("span", null, [
                                                                (res.title && mpTorrentUrl(res))
                                                                  ? (_openBlock$4(), _createElementBlock$2("a", {
                                                                      key: 0,
                                                                      href: mpTorrentUrl(res),
                                                                      title: "点击跳种子页面",
                                                                      target: "_blank",
                                                                      rel: "noopener noreferrer",
                                                                      style: {"color":"var(--mpt-blue)","text-decoration":"none","word-break":"break-all"},
                                                                      onClick: _cache[20] || (_cache[20] = _withModifiers$1(() => {}, ["stop"]))
                                                                    }, _toDisplayString$2(res.title), 9, _hoisted_43$1))
                                                                  : (res.title)
                                                                    ? (_openBlock$4(), _createElementBlock$2("span", _hoisted_44$1, _toDisplayString$2(res.title), 1))
                                                                    : _createCommentVNode$2("", true),
                                                                _createVNode$2(_component_v_tooltip, {
                                                                  activator: "parent",
                                                                  location: "top",
                                                                  "max-width": 480
                                                                }, {
                                                                  default: _withCtx$2(() => [
                                                                    _createElementVNode$2("div", _hoisted_45$1, [
                                                                      _createVNode$2(_sfc_main$5, {
                                                                        nodes: mpTipNodes(plan, res)
                                                                      }, null, 8, ["nodes"])
                                                                    ])
                                                                  ]),
                                                                  _: 2
                                                                }, 1024)
                                                              ]),
                                                              _createElementVNode$2("div", _hoisted_46$1, [
                                                                _createTextVNode$2(_toDisplayString$2(res.site_name || '未知站点'), 1),
                                                                (promoText(res))
                                                                  ? (_openBlock$4(), _createBlock$4(_component_v_chip, {
                                                                      key: 0,
                                                                      size: "x-small",
                                                                      variant: "tonal",
                                                                      color: "success",
                                                                      class: "ml-1"
                                                                    }, {
                                                                      default: _withCtx$2(() => [
                                                                        _createTextVNode$2(_toDisplayString$2(promoText(res)), 1)
                                                                      ]),
                                                                      _: 2
                                                                    }, 1024))
                                                                  : _createCommentVNode$2("", true),
                                                                _createTextVNode$2(" · " + _toDisplayString$2(_unref(stripWebDl)(_unref(qualityWithTags)(res)) || '画质未知') + " · " + _toDisplayString$2(res.size_str || fmtSize(res.size_bytes)) + _toDisplayString$2(packLabel(plan, res) ? '（整包大小）' : '') + _toDisplayString$2(avgPerEpText(res) ? ` · 平均 ${avgPerEpText(res)}/集` : '') + " · 做种 " + _toDisplayString$2(res.seeders ?? '—') + " · " + _toDisplayString$2(priText(res.pri, res.priority)), 1)
                                                              ]),
                                                              _createElementVNode$2("div", _hoisted_47$1, [
                                                                _cache[52] || (_cache[52] = _createTextVNode$2("覆盖 ", -1)),
                                                                _createElementVNode$2("span", _hoisted_48$1, [
                                                                  _createTextVNode$2(_toDisplayString$2(coversLabel(plan, res)), 1),
                                                                  (plan.kind !== 'movie')
                                                                    ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 0 }, [
                                                                        _createTextVNode$2("（共 " + _toDisplayString$2(coversCount(res)) + " 集）", 1)
                                                                      ], 64))
                                                                    : _createCommentVNode$2("", true)
                                                                ]),
                                                                (packParts(plan, res))
                                                                  ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 0 }, [
                                                                      _createTextVNode$2(" · " + _toDisplayString$2(packParts(plan, res).head) + "，本次只" + _toDisplayString$2(packParts(plan, res).verb) + " ", 1),
                                                                      _createElementVNode$2("span", _hoisted_49$1, _toDisplayString$2(packParts(plan, res).eps) + "（共 " + _toDisplayString$2(packParts(plan, res).count) + " 集）", 1)
                                                                    ], 64))
                                                                  : _createCommentVNode$2("", true)
                                                              ]),
                                                              (res.season_status === 'unknown' && plan.kind !== 'movie')
                                                                ? (_openBlock$4(), _createBlock$4(_component_v_chip, {
                                                                    key: 0,
                                                                    size: "x-small",
                                                                    variant: "tonal",
                                                                    color: "warning",
                                                                    class: "ml-1",
                                                                    title: "季号未知：标题没写季号，无法确认是不是这一季"
                                                                  }, {
                                                                    default: _withCtx$2(() => [...(_cache[53] || (_cache[53] = [
                                                                      _createTextVNode$2("季数待判断", -1)
                                                                    ]))]),
                                                                    _: 1
                                                                  }))
                                                                : _createCommentVNode$2("", true),
                                                              (res.year_status === 'unknown' && plan.kind === 'movie')
                                                                ? (_openBlock$4(), _createBlock$4(_component_v_chip, {
                                                                    key: 1,
                                                                    size: "x-small",
                                                                    variant: "tonal",
                                                                    color: "warning",
                                                                    class: "ml-1",
                                                                    title: "年份待判断：标题未写年份，无法确认是不是这部片"
                                                                  }, {
                                                                    default: _withCtx$2(() => [...(_cache[54] || (_cache[54] = [
                                                                      _createTextVNode$2("年份待判断", -1)
                                                                    ]))]),
                                                                    _: 1
                                                                  }))
                                                                : _createCommentVNode$2("", true)
                                                            ]))
                                                          }), 128))
                                                        ]))
                                                      : _createCommentVNode$2("", true)
                                                  ], 64))
                                                : (_openBlock$4(), _createElementBlock$2("div", _hoisted_50, [...(_cache[55] || (_cache[55] = [
                                                    _createElementVNode$2("div", { style: {"color":"var(--mpt-text-3)","font-size":"13px"} }, "暂无 MP 资源", -1),
                                                    _createElementVNode$2("div", { style: {"color":"var(--mpt-text-4)","font-size":"12px","margin-top":"2px"} }, "未找到匹配的 PT 资源", -1)
                                                  ]))]))
                                            ]),
                                            _createElementVNode$2("td", null, [
                                              (plan.ttd_plan && plan.ttd_plan.covered_count > 0)
                                                ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 0 }, [
                                                    _createElementVNode$2("div", _hoisted_51, [
                                                      _createElementVNode$2("span", null, [
                                                        (ttdSideUrl(plan))
                                                          ? (_openBlock$4(), _createElementBlock$2("a", {
                                                              key: 0,
                                                              href: ttdSideUrl(plan),
                                                              target: "_blank",
                                                              rel: "noopener noreferrer",
                                                              title: "点击跳 TTD 搜索结果",
                                                              style: {"color":"inherit","text-decoration":"none","cursor":"pointer"},
                                                              onClick: _cache[21] || (_cache[21] = _withModifiers$1(() => {}, ["stop"]))
                                                            }, _toDisplayString$2(sideKindLabel(plan, plan.ttd_plan, 'TTD')) + " · 覆盖 " + _toDisplayString$2(plan.ttd_plan.covered_count) + " 集 · " + _toDisplayString$2(plan.ttd_plan.resource_count) + " 个资源", 9, _hoisted_52))
                                                          : (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 1 }, [
                                                              _createTextVNode$2(_toDisplayString$2(sideKindLabel(plan, plan.ttd_plan, 'TTD')) + " · 覆盖 " + _toDisplayString$2(plan.ttd_plan.covered_count) + " 集 · " + _toDisplayString$2(plan.ttd_plan.resource_count) + " 个资源", 1)
                                                            ], 64)),
                                                        _createVNode$2(_component_v_tooltip, {
                                                          activator: "parent",
                                                          location: "top",
                                                          "max-width": 480
                                                        }, {
                                                          default: _withCtx$2(() => [
                                                            _createElementVNode$2("div", _hoisted_53, [
                                                              _createVNode$2(_sfc_main$5, {
                                                                nodes: planSideTipNodes(plan, plan.ttd_plan, 'TTD')
                                                              }, null, 8, ["nodes"])
                                                            ])
                                                          ]),
                                                          _: 2
                                                        }, 1024)
                                                      ])
                                                    ]),
                                                    _createElementVNode$2("div", _hoisted_54, [
                                                      _createTextVNode$2(_toDisplayString$2(sizeLineText(plan.ttd_plan)) + _toDisplayString$2(_unref(stripWebDl)(plan.ttd_plan.quality_summary) ? ` · ${_unref(stripWebDl)(plan.ttd_plan.quality_summary)}` : '') + " · ", 1),
                                                      _createElementVNode$2("span", {
                                                        style: _normalizeStyle$1(plan.ttd_plan.total_points > 0 ? 'color: var(--mpt-gold); font-weight: 600;' : ''),
                                                        title: planPointsUnknown(plan) ? 'TTD 未提供积分信息，此处按 0 分预估。实际是否扣分以转存时 TTD 响应为准。' : ''
                                                      }, _toDisplayString$2(plan.ttd_plan.total_points) + " 分", 13, _hoisted_55),
                                                      (planPointsUnknown(plan))
                                                        ? (_openBlock$4(), _createElementBlock$2("span", _hoisted_56, "（积分未知，按 0 分预估）"))
                                                        : _createCommentVNode$2("", true)
                                                    ]),
                                                    _createElementVNode$2("button", {
                                                      style: _normalizeStyle$1(expanded.value.has(plan.key + ':ttd') ? 'background: transparent; border: none; color: var(--mpt-gold, #fbbf24); font-size: 12px; font-weight: 700; text-decoration: underline; text-underline-offset: 3px; padding: 0; margin-top: 2px; cursor: pointer' : 'background: transparent; border: none; color: var(--mpt-blue-sub); font-size: 12px; font-weight: 700; text-decoration: underline; text-underline-offset: 3px; padding: 0; margin-top: 2px; cursor: pointer'),
                                                      onClick: _withModifiers$1($event => (toggleExpand(plan.key + ':ttd')), ["stop"])
                                                    }, _toDisplayString$2(expanded.value.has(plan.key + ':ttd') ? '收起明细' : '展开明细'), 13, _hoisted_57),
                                                    (expanded.value.has(plan.key + ':ttd'))
                                                      ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_58, [
                                                          (_openBlock$4(true), _createElementBlock$2(_Fragment$2, null, _renderList$2(sortedResources(plan, plan.ttd_plan), (res, i) => {
                                                            return (_openBlock$4(), _createElementBlock$2("div", {
                                                              key: i,
                                                              class: "text-caption",
                                                              style: {"color":"var(--mpt-text-2)","margin-bottom":"10px","padding-bottom":"8px","border-bottom":"1px dashed var(--mpt-w-008)","line-height":"1.7"}
                                                            }, [
                                                              _createElementVNode$2("span", _hoisted_59, _toDisplayString$2(i + 1) + ". ", 1),
                                                              _createElementVNode$2("span", _hoisted_60, _toDisplayString$2(resKindLabel(plan, res, 'TTD')) + " · ", 1),
                                                              _createElementVNode$2("span", null, [
                                                                (res.source_title)
                                                                  ? (_openBlock$4(), _createElementBlock$2("span", _hoisted_61, _toDisplayString$2(res.source_title), 1))
                                                                  : _createCommentVNode$2("", true),
                                                                (ttdTipNodes(res).length)
                                                                  ? (_openBlock$4(), _createBlock$4(_component_v_tooltip, {
                                                                      key: 1,
                                                                      activator: "parent",
                                                                      location: "top",
                                                                      "max-width": 480
                                                                    }, {
                                                                      default: _withCtx$2(() => [
                                                                        _createElementVNode$2("div", _hoisted_62, [
                                                                          _createVNode$2(_sfc_main$5, {
                                                                            nodes: ttdTipNodes(res)
                                                                          }, null, 8, ["nodes"])
                                                                        ])
                                                                      ]),
                                                                      _: 2
                                                                    }, 1024))
                                                                  : _createCommentVNode$2("", true)
                                                              ]),
                                                              _createElementVNode$2("div", _hoisted_63, [
                                                                _createElementVNode$2("span", {
                                                                  style: _normalizeStyle$1(isRe0Points(res) ? 'color: var(--mpt-gold); font-weight: 600;' : '')
                                                                }, _toDisplayString$2(sourceText(res.source)), 5),
                                                                (promoText(res))
                                                                  ? (_openBlock$4(), _createBlock$4(_component_v_chip, {
                                                                      key: 0,
                                                                      size: "x-small",
                                                                      variant: "tonal",
                                                                      color: "success",
                                                                      class: "ml-1"
                                                                    }, {
                                                                      default: _withCtx$2(() => [
                                                                        _createTextVNode$2(_toDisplayString$2(promoText(res)), 1)
                                                                      ]),
                                                                      _: 2
                                                                    }, 1024))
                                                                  : _createCommentVNode$2("", true),
                                                                _createTextVNode$2(" · " + _toDisplayString$2(_unref(stripWebDl)(_unref(qualityWithTags)(res)) || '画质未知') + " · " + _toDisplayString$2(res.size || fmtSize(res.size_bytes)) + _toDisplayString$2(packLabel(plan, res) ? '（整包大小）' : '') + _toDisplayString$2(avgPerEpText(res) ? ` · 平均 ${avgPerEpText(res)}/集` : '') + " · " + _toDisplayString$2(priText(res.mp_pri, res.priority)), 1),
                                                                (isRe0Points(res))
                                                                  ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 1 }, [
                                                                      _cache[56] || (_cache[56] = _createTextVNode$2(" · ", -1)),
                                                                      _createElementVNode$2("span", {
                                                                        style: _normalizeStyle$1(res.points_known === false ? 'color: var(--mpt-warn, #f59e0b); font-weight: 600;' : (effectivePoints(res) > 0 ? 'color: var(--mpt-gold); font-weight: 600;' : '')),
                                                                        title: res.points_known === false ? 'TTD 未提供积分信息，此处按 0 分预估。实际是否扣分以转存时 TTD 响应为准。' : ''
                                                                      }, _toDisplayString$2(pointsText(res)), 13, _hoisted_64),
                                                                      (res.points_known === false)
                                                                        ? (_openBlock$4(), _createElementBlock$2("span", _hoisted_65, "（积分未知，按 0 分预估）"))
                                                                        : _createCommentVNode$2("", true)
                                                                    ], 64))
                                                                  : _createCommentVNode$2("", true)
                                                              ]),
                                                              _createElementVNode$2("div", _hoisted_66, [
                                                                _cache[57] || (_cache[57] = _createTextVNode$2("覆盖 ", -1)),
                                                                _createElementVNode$2("span", _hoisted_67, [
                                                                  _createTextVNode$2(_toDisplayString$2(coversLabel(plan, res)), 1),
                                                                  (plan.kind !== 'movie')
                                                                    ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 0 }, [
                                                                        _createTextVNode$2("（共 " + _toDisplayString$2(coversCount(res)) + " 集）", 1)
                                                                      ], 64))
                                                                    : _createCommentVNode$2("", true)
                                                                ]),
                                                                (packParts(plan, res))
                                                                  ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 0 }, [
                                                                      _createTextVNode$2(" · " + _toDisplayString$2(packParts(plan, res).head) + "，本次只" + _toDisplayString$2(packParts(plan, res).verb) + " ", 1),
                                                                      _createElementVNode$2("span", _hoisted_68, _toDisplayString$2(packParts(plan, res).eps) + "（共 " + _toDisplayString$2(packParts(plan, res).count) + " 集）", 1)
                                                                    ], 64))
                                                                  : _createCommentVNode$2("", true)
                                                              ]),
                                                              (res.year_status === 'unknown')
                                                                ? (_openBlock$4(), _createBlock$4(_component_v_chip, {
                                                                    key: 0,
                                                                    size: "x-small",
                                                                    variant: "tonal",
                                                                    color: "warning",
                                                                    class: "ml-1",
                                                                    title: "年份待判断：标题未写年份，无法确认是不是这部片，可能是其他年份的同名资源"
                                                                  }, {
                                                                    default: _withCtx$2(() => [...(_cache[58] || (_cache[58] = [
                                                                      _createTextVNode$2("年份待判断", -1)
                                                                    ]))]),
                                                                    _: 1
                                                                  }))
                                                                : _createCommentVNode$2("", true),
                                                              (res.season_status === 'unknown' && plan.kind !== 'movie')
                                                                ? (_openBlock$4(), _createBlock$4(_component_v_chip, {
                                                                    key: 1,
                                                                    size: "x-small",
                                                                    variant: "tonal",
                                                                    color: "warning",
                                                                    class: "ml-1",
                                                                    title: "季号未知：标题/备注没写季号，无法确认是不是这一季"
                                                                  }, {
                                                                    default: _withCtx$2(() => [...(_cache[59] || (_cache[59] = [
                                                                      _createTextVNode$2("季数待判断", -1)
                                                                    ]))]),
                                                                    _: 1
                                                                  }))
                                                                : _createCommentVNode$2("", true),
                                                              (res.source_msg)
                                                                ? (_openBlock$4(), _createElementBlock$2("div", {
                                                                    key: 2,
                                                                    style: {"color":"var(--mpt-text-3)","max-width":"340px","overflow":"hidden","text-overflow":"ellipsis","white-space":"nowrap"},
                                                                    title: res.source_msg
                                                                  }, _toDisplayString$2(res.source_msg), 9, _hoisted_69))
                                                                : _createCommentVNode$2("", true)
                                                            ]))
                                                          }), 128))
                                                        ]))
                                                      : _createCommentVNode$2("", true)
                                                  ], 64))
                                                : (_openBlock$4(), _createElementBlock$2("div", _hoisted_70, [...(_cache[60] || (_cache[60] = [
                                                    _createElementVNode$2("div", { style: {"color":"var(--mpt-text-3)","font-size":"13px"} }, "暂无 TTD 资源", -1),
                                                    _createElementVNode$2("div", { style: {"color":"var(--mpt-text-4)","font-size":"12px","margin-top":"2px"} }, "未找到匹配的网盘资源", -1)
                                                  ]))]))
                                            ]),
                                            _createElementVNode$2("td", null, [
                                              _createElementVNode$2("div", _hoisted_71, [
                                                _createVNode$2(_component_v_btn, _mergeProps$2({ size: "small" }, { ref_for: true }, choiceBtnProps(choiceOf(plan), 'mp', '68px'), {
                                                  disabled: !(plan.mp_plan && plan.mp_plan.covered_count > 0) || pendingKey.value === plan.key,
                                                  onClick: _withModifiers$1($event => (setChoice(plan, 'mp')), ["stop"])
                                                }), {
                                                  default: _withCtx$2(() => [...(_cache[61] || (_cache[61] = [
                                                    _createTextVNode$2(" MP ", -1)
                                                  ]))]),
                                                  _: 1
                                                }, 16, ["disabled", "onClick"]),
                                                _createVNode$2(_component_v_btn, _mergeProps$2({ size: "small" }, { ref_for: true }, choiceBtnProps(choiceOf(plan), 'ttd', '68px'), {
                                                  title: ttdChoiceTip(plan),
                                                  disabled: !(plan.ttd_plan && plan.ttd_plan.covered_count > 0) || pendingKey.value === plan.key,
                                                  onClick: _withModifiers$1($event => (setChoice(plan, 'ttd')), ["stop"])
                                                }), {
                                                  default: _withCtx$2(() => [...(_cache[62] || (_cache[62] = [
                                                    _createTextVNode$2(" TTD ", -1)
                                                  ]))]),
                                                  _: 1
                                                }, 16, ["title", "disabled", "onClick"]),
                                                _createVNode$2(_component_v_btn, _mergeProps$2({ size: "small" }, { ref_for: true }, choiceBtnProps(choiceOf(plan), 'skip', '60px'), {
                                                  disabled: pendingKey.value === plan.key,
                                                  onClick: _withModifiers$1($event => (setChoice(plan, 'skip')), ["stop"])
                                                }), {
                                                  default: _withCtx$2(() => [...(_cache[63] || (_cache[63] = [
                                                    _createTextVNode$2(" 跳过 ", -1)
                                                  ]))]),
                                                  _: 1
                                                }, 16, ["disabled", "onClick"])
                                              ])
                                            ])
                                          ]))
                                        }), 128))
                                      ])
                                    ]),
                                    _: 1
                                  })
                                ]))
                              : _createCommentVNode$2("", true),
                            (filteredPlans.value.length > visibleCount.value)
                              ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_72, [
                                  _createElementVNode$2("span", _hoisted_73, "已显示 " + _toDisplayString$2(visiblePlans.value.length) + " / " + _toDisplayString$2(filteredPlans.value.length) + " 部（分页渲染防卡死，批量选择对当前筛选全部生效）", 1),
                                  _createVNode$2(_component_v_btn, {
                                    size: "small",
                                    rounded: "lg",
                                    variant: "outlined",
                                    onClick: _cache[22] || (_cache[22] = _withModifiers$1($event => (visibleCount.value += 30), ["stop"]))
                                  }, {
                                    default: _withCtx$2(() => [...(_cache[65] || (_cache[65] = [
                                      _createTextVNode$2("加载更多 30 部", -1)
                                    ]))]),
                                    _: 1
                                  }),
                                  _createVNode$2(_component_v_btn, {
                                    size: "small",
                                    rounded: "lg",
                                    variant: "outlined",
                                    onClick: _cache[23] || (_cache[23] = _withModifiers$1($event => (visibleCount.value = filteredPlans.value.length), ["stop"]))
                                  }, {
                                    default: _withCtx$2(() => [...(_cache[66] || (_cache[66] = [
                                      _createTextVNode$2("全部显示", -1)
                                    ]))]),
                                    _: 1
                                  })
                                ]))
                              : _createCommentVNode$2("", true),
                            (plans.value.length > 0)
                              ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_74, [
                                  _createElementVNode$2("div", _hoisted_75, _toDisplayString$2(__props.mode === 'wash' ? 'MP洗' : 'MP补') + " " + _toDisplayString$2(selMpEps.value) + " 集 · " + _toDisplayString$2(__props.mode === 'wash' ? 'TTD洗' : 'TTD补') + " " + _toDisplayString$2(selTtdEps.value) + " 集", 1),
                                  _createElementVNode$2("div", _hoisted_76, _toDisplayString$2(sumMpRes.value) + " 个PT资源 · 已选合计 " + _toDisplayString$2(dualSizeText(selMpResources.value)) + _toDisplayString$2(sumMpBytes.value > 0 ? ' · 整包' : ''), 1),
                                  _createElementVNode$2("div", _hoisted_77, _toDisplayString$2(sumTtdRes.value) + " 个网盘资源 · 已选合计 " + _toDisplayString$2(dualSizeText(selTtdResources.value)) + _toDisplayString$2(sumTtdBytes.value > 0 ? ' · 整包' : '') + " · " + _toDisplayString$2(needPts.value) + " 分", 1),
                                  _cache[67] || (_cache[67] = _createElementVNode$2("div", null, null, -1))
                                ]))
                              : _createCommentVNode$2("", true),
                            (overLimit.value && plans.value.length > 0)
                              ? (_openBlock$4(), _createBlock$4(_component_v_alert, {
                                  key: 6,
                                  type: "warning",
                                  variant: "tonal",
                                  density: "compact",
                                  class: "mt-3"
                                }, {
                                  default: _withCtx$2(() => [
                                    _createTextVNode$2(" 所选 TTD 方案需 " + _toDisplayString$2(needPts.value) + " 分，超出今日剩余额度 " + _toDisplayString$2(remain.value) + " 分；超出上限的将在执行时自动跳过，可先改选 MP 或跳过。 ", 1)
                                  ]),
                                  _: 1
                                }))
                              : _createCommentVNode$2("", true)
                          ], 64))
                  ]),
                  _: 1
                }),
                (execArmed.value)
                  ? (_openBlock$4(), _createElementBlock$2("div", {
                      key: 0,
                      style: _normalizeStyle$1(`display: flex; flex-wrap: wrap; align-items: center; gap: 10px; padding: 10px 20px; border-top: 1px solid var(--mpt-w-007); border-left: 3px solid ${__props.mode === 'wash' ? '#22c55e' : 'rgb(var(--v-theme-primary))'}; background: ${__props.mode === 'wash' ? 'rgba(22, 163, 74, 0.10)' : 'rgba(var(--v-theme-primary), 0.10)'}`)
                    }, [
                      _createElementVNode$2("span", _hoisted_78, "确认" + _toDisplayString$2(__props.mode === 'wash' ? '洗版' : '补全') + "：MP " + _toDisplayString$2(selMp.value) + " 部 " + _toDisplayString$2(selMpEps.value) + " 集 · TTD " + _toDisplayString$2(selTtd.value) + " 部 " + _toDisplayString$2(selTtdEps.value) + " 集 · 共 " + _toDisplayString$2(execEps.value) + " 集 · 需积分 " + _toDisplayString$2(needPts.value) + " 分 · 已选合计 " + _toDisplayString$2(dualSizeText([...selMpResources.value, ...selTtdResources.value])) + _toDisplayString$2((sumMpBytes.value + sumTtdBytes.value) > 0 ? ' · 整包' : ''), 1),
                      _createVNode$2(_component_v_btn, {
                        size: "small",
                        rounded: "lg",
                        variant: "elevated",
                        "prepend-icon": "mdi-check-circle-outline",
                        color: __props.mode === 'wash' ? 'success' : 'primary',
                        style: _normalizeStyle$1(__props.mode === 'wash' ? 'background: #16a34a; color: #fff; font-weight: 700' : ''),
                        loading: executing.value,
                        onClick: execute
                      }, {
                        default: _withCtx$2(() => [
                          _createTextVNode$2("确认" + _toDisplayString$2(__props.mode === 'wash' ? '洗版' : '补全'), 1)
                        ]),
                        _: 1
                      }, 8, ["color", "style", "loading"]),
                      _createVNode$2(_component_v_btn, {
                        size: "small",
                        rounded: "lg",
                        variant: "outlined",
                        onClick: _cache[24] || (_cache[24] = $event => (execArmed.value = false))
                      }, {
                        default: _withCtx$2(() => [...(_cache[68] || (_cache[68] = [
                          _createTextVNode$2("取消", -1)
                        ]))]),
                        _: 1
                      })
                    ], 4))
                  : _createCommentVNode$2("", true),
                (!loadFailed.value && plans.value.length > 0)
                  ? (_openBlock$4(), _createElementBlock$2("div", _hoisted_79, [
                      _createElementVNode$2("div", _hoisted_80, [
                        _createVNode$2(_component_v_chip, {
                          size: "small",
                          variant: "tonal"
                        }, {
                          default: _withCtx$2(() => [
                            _createTextVNode$2("总" + _toDisplayString$2(__props.mode === 'wash' ? '可洗版' : '缺集') + " " + _toDisplayString$2(totalEps.value) + " 集", 1)
                          ]),
                          _: 1
                        }),
                        _createVNode$2(_component_v_chip, {
                          size: "small",
                          variant: "tonal",
                          color: "primary"
                        }, {
                          default: _withCtx$2(() => [
                            _createTextVNode$2("已选 MP " + _toDisplayString$2(selMp.value) + " 部 · TTD " + _toDisplayString$2(selTtd.value) + " 部 · 跳过 " + _toDisplayString$2(selSkip.value) + " 部", 1)
                          ]),
                          _: 1
                        }),
                        _createVNode$2(_component_v_chip, {
                          size: "small",
                          variant: "tonal",
                          color: needPtsColor.value
                        }, {
                          default: _withCtx$2(() => [
                            _createTextVNode$2("需积分 " + _toDisplayString$2(needPts.value) + " 分", 1)
                          ]),
                          _: 1
                        }, 8, ["color"])
                      ]),
                      _createElementVNode$2("div", _hoisted_81, [
                        (__props.mode === 'wash' && autoActive.value && !clearArmed.value)
                          ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 0 }, [
                              (restartArmed.value)
                                ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 0 }, [
                                    _cache[71] || (_cache[71] = _createElementVNode$2("span", { style: {"font-size":"13px","color":"var(--mpt-text-1)"} }, "确认重新开始？断点归零、候选清空。", -1)),
                                    _createVNode$2(_component_v_btn, {
                                      size: "small",
                                      rounded: "lg",
                                      variant: "elevated",
                                      color: "warning",
                                      "prepend-icon": "mdi-restart",
                                      loading: clearing.value,
                                      onClick: _cache[25] || (_cache[25] = $event => (clearAll(true)))
                                    }, {
                                      default: _withCtx$2(() => [...(_cache[69] || (_cache[69] = [
                                        _createTextVNode$2("确认重新开始", -1)
                                      ]))]),
                                      _: 1
                                    }, 8, ["loading"]),
                                    _createVNode$2(_component_v_btn, {
                                      size: "small",
                                      rounded: "lg",
                                      variant: "outlined",
                                      onClick: _cache[26] || (_cache[26] = $event => (restartArmed.value = false))
                                    }, {
                                      default: _withCtx$2(() => [...(_cache[70] || (_cache[70] = [
                                        _createTextVNode$2("取消", -1)
                                      ]))]),
                                      _: 1
                                    })
                                  ], 64))
                                : (_openBlock$4(), _createBlock$4(_component_v_btn, {
                                    key: 1,
                                    size: "small",
                                    rounded: "lg",
                                    variant: "outlined",
                                    "prepend-icon": "mdi-restart",
                                    title: "断点归零、清空候选，从头扫全库；不点则从断点续扫",
                                    onClick: _cache[27] || (_cache[27] = $event => (restartArmed.value = true))
                                  }, {
                                    default: _withCtx$2(() => [...(_cache[72] || (_cache[72] = [
                                      _createTextVNode$2("重新开始扫描", -1)
                                    ]))]),
                                    _: 1
                                  }))
                            ], 64))
                          : _createCommentVNode$2("", true),
                        (__props.mode === 'wash' && clearArmed.value)
                          ? (_openBlock$4(), _createElementBlock$2(_Fragment$2, { key: 1 }, [
                              _createVNode$2(_component_v_btn, {
                                size: "small",
                                rounded: "lg",
                                variant: "elevated",
                                color: "warning",
                                "prepend-icon": "mdi-restart",
                                loading: clearing.value,
                                title: "清空候选、断点归零，从头扫全库",
                                onClick: _cache[28] || (_cache[28] = $event => (clearAll(true)))
                              }, {
                                default: _withCtx$2(() => [...(_cache[73] || (_cache[73] = [
                                  _createTextVNode$2("清空并重新开始扫描", -1)
                                ]))]),
                                _: 1
                              }, 8, ["loading"]),
                              _createVNode$2(_component_v_btn, {
                                size: "small",
                                rounded: "lg",
                                variant: "outlined",
                                "prepend-icon": "mdi-delete-sweep-outline",
                                loading: clearing.value,
                                title: "只清空候选，断点保留续扫剩余",
                                onClick: _cache[29] || (_cache[29] = $event => (clearAll(false)))
                              }, {
                                default: _withCtx$2(() => [...(_cache[74] || (_cache[74] = [
                                  _createTextVNode$2("仅清空保留断点", -1)
                                ]))]),
                                _: 1
                              }, 8, ["loading"]),
                              _createVNode$2(_component_v_btn, {
                                size: "small",
                                rounded: "lg",
                                variant: "outlined",
                                onClick: _cache[30] || (_cache[30] = $event => (clearArmed.value = false))
                              }, {
                                default: _withCtx$2(() => [...(_cache[75] || (_cache[75] = [
                                  _createTextVNode$2("取消", -1)
                                ]))]),
                                _: 1
                              })
                            ], 64))
                          : (_openBlock$4(), _createBlock$4(_component_v_btn, {
                              key: 2,
                              size: "small",
                              rounded: "lg",
                              variant: "outlined",
                              "prepend-icon": "mdi-delete-sweep-outline",
                              color: clearArmed.value ? 'warning' : undefined,
                              loading: clearing.value,
                              onClick: _cache[31] || (_cache[31] = $event => (clearAll()))
                            }, {
                              default: _withCtx$2(() => [
                                _createTextVNode$2(_toDisplayString$2(clearArmed.value ? '确认清空' : '清空候选表'), 1)
                              ]),
                              _: 1
                            }, 8, ["color", "loading"])),
                        _createVNode$2(_component_v_btn, {
                          size: "small",
                          rounded: "lg",
                          color: "primary",
                          variant: "elevated",
                          "prepend-icon": "mdi-play-circle-outline",
                          disabled: execEps.value === 0 || jobRunning.value,
                          title: jobRunning.value ? '扫描/收集未完成，完成后再执行' : '',
                          loading: executing.value,
                          onClick: _cache[32] || (_cache[32] = $event => (execArmed.value = true))
                        }, {
                          default: _withCtx$2(() => [
                            _createTextVNode$2(_toDisplayString$2(jobRunning.value ? (__props.mode === 'wash' ? '扫描中…' : '收集中…') : (__props.mode === 'wash' ? '执行洗版' : '执行补全')) + "（" + _toDisplayString$2(execEps.value) + " 集）", 1)
                          ]),
                          _: 1
                        }, 8, ["disabled", "title", "loading"])
                      ])
                    ]))
                  : _createCommentVNode$2("", true)
              ], 64))
            : _createCommentVNode$2("", true)
        ]),
        _: 1
      }, 8, ["class"]))
    : _createCommentVNode$2("", true)
}
}

};
const PlanCard = /*#__PURE__*/_export_sfc(_sfc_main$4, [['__scopeId',"data-v-0449979e"]]);

const {mergeProps:_mergeProps$1,openBlock:_openBlock$3,createBlock:_createBlock$3} = await importShared('vue');


const {ref: ref$3} = await importShared('vue');

const _sfc_main$3 = {
  __name: 'GapfillCard',
  props: { api: { type: Object, required: true }, pluginId: { type: String, required: true }, todaySpent: { type: Number, default: 0 }, dailyCap: { type: Number, default: 0 }, washExcludes: { type: Object, default: null }, snapshot: { type: Object, default: () => ({}) }, onShow: { type: Function } },
  setup(__props, { expose: __expose }) {


const inner = ref$3(null);
__expose({ reload: () => inner.value?.reload(), setCollapsed: (v) => inner.value?.setCollapsed(v), isCollapsed: () => inner.value?.isCollapsed() });

return (_ctx, _cache) => {
  return (_openBlock$3(), _createBlock$3(PlanCard, _mergeProps$1({
    ref_key: "inner",
    ref: inner,
    mode: "gapfill"
  }, _ctx.$props), null, 16))
}
}

};

const {mergeProps:_mergeProps,openBlock:_openBlock$2,createBlock:_createBlock$2} = await importShared('vue');


const {ref: ref$2} = await importShared('vue');

const _sfc_main$2 = {
  __name: 'WashCard',
  props: { api: { type: Object, required: true }, pluginId: { type: String, required: true }, todaySpent: { type: Number, default: 0 }, dailyCap: { type: Number, default: 0 }, washExcludes: { type: Object, default: null }, snapshot: { type: Object, default: () => ({}) }, onShow: { type: Function } },
  setup(__props, { expose: __expose }) {


const inner = ref$2(null);
__expose({ reload: () => inner.value?.reload(), setCollapsed: (v) => inner.value?.setCollapsed(v), isCollapsed: () => inner.value?.isCollapsed() });

return (_ctx, _cache) => {
  return (_openBlock$2(), _createBlock$2(PlanCard, _mergeProps({
    ref_key: "inner",
    ref: inner,
    mode: "wash"
  }, _ctx.$props), null, 16))
}
}

};

const {createTextVNode:_createTextVNode$1,resolveComponent:_resolveComponent$1,withCtx:_withCtx$1,createVNode:_createVNode$1,createElementVNode:_createElementVNode$1,toDisplayString:_toDisplayString$1,withKeys:_withKeys,openBlock:_openBlock$1,createBlock:_createBlock$1,createCommentVNode:_createCommentVNode$1,createElementBlock:_createElementBlock$1,renderList:_renderList$1,Fragment:_Fragment$1,normalizeClass:_normalizeClass$1} = await importShared('vue');


const _hoisted_1$1 = { class: "log-filter-bar" };
const _hoisted_2$1 = { class: "log-filter-group" };
const _hoisted_3$1 = { class: "log-filter-actions" };
const _hoisted_4$1 = { class: "log-list" };
const _hoisted_5$1 = {
  key: 0,
  class: "text-body-2 text-medium-emphasis text-center pa-4"
};
const _hoisted_6$1 = ["onClick"];
const _hoisted_7$1 = ["title"];
const _hoisted_8$1 = { class: "log-msg" };
const _hoisted_9$1 = {
  key: 0,
  style: {"opacity":"0.6"}
};
const _hoisted_10$1 = {
  key: 1,
  class: "text-caption text-medium-emphasis text-center py-2"
};

const {ref: ref$1,computed: computed$1,onMounted: onMounted$1,onUnmounted: onUnmounted$1,watch} = await importShared('vue');

const LOG_LIMIT = 1000;
const LOG_RENDER_LIMIT = 200;
// v2.3.19：来源徽标配色（学 TTD 日志中心：按模块名哈希取色，同名同色）。
const LOG_SRC_COLORS = 6;

const _sfc_main$1 = {
  __name: 'LogCard',
  props: {
  api: { type: Object, required: true },
  pluginId: { type: String, required: true }
},
  setup(__props) {

const props = __props;

const mptApi = createApi(props.api, props.pluginId);
const logs = ref$1([]);
const logsTotal = ref$1(0);
// 2.4.26（U-S3）：点日志时间展开完整时间戳（手机无 hover，title 不可达）；按行 key 记录展开态，load 换代后 key 变、自动收起。
const tsOpen = ref$1({});
// 模板里对 ref 做成员赋值（tsOpen[key] = ...）编译语义不稳妥，走显式方法读写 .value。
function isTsOpen(key) { return !!tsOpen.value[key] }
function toggleTs(key) { tsOpen.value[key] = !tsOpen.value[key]; }
// 2.4.87：稳定 key = 时间+来源+级别+消息哈希（同内容重复行加序号），
// 自动刷新新日志插入时旧行 DOM/展开态不串位；筛选变化内容不同 key 自然不同。
const renderedLogs = computed$1(() => {
  const seen = new Map();
  return logs.value.slice(0, LOG_RENDER_LIMIT).map((lg) => {
    const msg = String(lg.msg || '');
    let h = 0;
    for (let i = 0; i < msg.length; i++) h = (h * 31 + msg.charCodeAt(i)) >>> 0;
    const base = `${lg.ts || ''}|${lg.source || ''}|${lg.level || ''}|${h}`;
    const dup = seen.get(base) || 0;
    seen.set(base, dup + 1);
    return { ...lg, _key: dup ? `${base}#${dup}` : base }
  })
});
const level = ref$1('all');
const source = ref$1('plugin');
const keyword = ref$1('');
const loading = ref$1(false);
const loadFailed = ref$1(false);
const autoRefresh = ref$1(true);
let timer = null;
const levelItems = [
  { title: '全部', value: 'all' },
  { title: '信息', value: 'info' },
  { title: '警告', value: 'warning' },
  { title: '错误', value: 'error' }
];
const sourceItems = [
  { title: '联动插件', value: 'plugin' },
  { title: 'MP 主程序', value: 'core' }
];
// v2.2.75：把方括号里的连续数字合并成区间，如 [533, 534, 535, 573] → [533-535, 573]
// 只处理纯数字列表（逗号/空格分隔），不改动其他内容，避免误伤。
function compactNumLists(text) {
  const s = String(text == null ? '' : text);
  return s.replace(/\[\s*\d+(?:\s*[,，]\s*\d+)+\s*\]/g, (m) => {
    const nums = m.slice(1, -1).split(/[,，]/).map((x) => parseInt(String(x).trim(), 10)).filter((n) => Number.isFinite(n));
    if (nums.length < 3) return m
    const sorted = Array.from(new Set(nums)).sort((a, b) => a - b);
    const parts = mergeRanges(sorted).map(([a, b]) => a === b ? String(a) : (b - a >= 2 ? a + '-' + b : a + ', ' + b));
    return '[' + parts.join(', ') + ']'
  })
}
// 日志消息按第一个中文冒号分层：冒号前（含冒号）是事件标题、颜色不变；冒号后是详情、亮度 0.6（与“标题：内容”冒号后暗一级同一规则）；无冒号整条原样。
function msgTitle(msg) {
  const s = compactNumLists(msg || '');
  const i = s.indexOf('：');
  return i < 0 ? s : s.slice(0, i + 1)
}
function msgDetail(msg) {
  const s = compactNumLists(msg || '');
  const i = s.indexOf('：');
  return i < 0 ? '' : s.slice(i + 1)
}
function logSrcClass(src) {
  const s = String(src || '');
  if (!s) return 'log-src-cx'
  let h = 0;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
  return 'log-src-c' + (h % LOG_SRC_COLORS)
}
// 时间只显示时分秒（学 TTD），点时间展开完整时间戳（2.4.26 U-S3：手机无 hover，title 不可达）。
function logTime(ts) {
  const s = String(ts || '');
  return s.length >= 19 ? s.slice(11, 19) : (s || '—')
}
// 下载日志：把当前已加载的日志拼成文本下载（前端本地生成，不新增后端接口）。
function downloadLogs() {
  const lines = logs.value.map((lg) => `${lg.ts || ''} [${String(lg.level || '').toUpperCase()}] [${lg.source || ''}] ${lg.msg || ''}`);
  const blob = new Blob([lines.join('\n') + '\n'], { type: 'text/plain;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  const d = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  a.href = url;
  a.download = `mpttdlink-logs-${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}-${pad(d.getHours())}${pad(d.getMinutes())}${pad(d.getSeconds())}.txt`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
let loadSeq = 0;
async function load() {
  const seq = ++loadSeq;
  loading.value = true;
  loadFailed.value = false;
  try {
    const data = await mptApi.post('/logs', { level: level.value, log: source.value, q: keyword.value, days: 7, limit: LOG_LIMIT });
    if (seq !== loadSeq) return
    const arr = Array.isArray(data?.logs) ? data.logs : [];
    logs.value = arr;
    logsTotal.value = Number(data?.total_in_window || arr.length || 0);
  } catch {
    if (seq !== loadSeq) return
    // 保留上次成功列表，只置失败标记显示警告条，不清空丢上下文。
    loadFailed.value = true;
  } finally {
    if (seq === loadSeq) loading.value = false;
  }
}
function stopTimer() {
  if (timer) {
    clearInterval(timer);
    timer = null;
  }
}
function startTimer() {
  stopTimer();
  if (autoRefresh.value) {
    timer = setInterval(() => {
      load();
    }, 30000);
  }
}
function onVisChange() {
  if (document.hidden) stopTimer();
  else {
    load();
    startTimer();
  }
}
onMounted$1(() => {
  load();
  startTimer();
  document.addEventListener('visibilitychange', onVisChange);
});
onUnmounted$1(() => {
  stopTimer();
  document.removeEventListener('visibilitychange', onVisChange);
});
watch([level, source], () => {
  load();
});
watch(autoRefresh, () => {
  startTimer();
});

return (_ctx, _cache) => {
  const _component_v_icon = _resolveComponent$1("v-icon");
  const _component_v_spacer = _resolveComponent$1("v-spacer");
  const _component_v_chip = _resolveComponent$1("v-chip");
  const _component_v_card_title = _resolveComponent$1("v-card-title");
  const _component_v_select = _resolveComponent$1("v-select");
  const _component_v_text_field = _resolveComponent$1("v-text-field");
  const _component_v_btn = _resolveComponent$1("v-btn");
  const _component_v_alert = _resolveComponent$1("v-alert");
  const _component_v_card_text = _resolveComponent$1("v-card-text");
  const _component_v_card = _resolveComponent$1("v-card");

  return (_openBlock$1(), _createBlock$1(_component_v_card, { class: "mb-4 plugin-card" }, {
    default: _withCtx$1(() => [
      _createVNode$1(_component_v_card_title, { class: "d-flex align-center" }, {
        default: _withCtx$1(() => [
          _createVNode$1(_component_v_icon, {
            size: "18",
            class: "mr-2 card-title-icon"
          }, {
            default: _withCtx$1(() => [...(_cache[4] || (_cache[4] = [
              _createTextVNode$1("mdi-text-box-outline", -1)
            ]))]),
            _: 1
          }),
          _cache[5] || (_cache[5] = _createElementVNode$1("span", { class: "card-title-text" }, "运行日志", -1)),
          _createVNode$1(_component_v_spacer),
          _createVNode$1(_component_v_chip, {
            size: "small",
            variant: "tonal"
          }, {
            default: _withCtx$1(() => [
              _createTextVNode$1(_toDisplayString$1(logsTotal.value > renderedLogs.value.length ? `近 7 日共 ${logsTotal.value} 条 · 显示最新 ${renderedLogs.value.length} 条` : `近 7 日 · 共 ${logsTotal.value} 条`), 1)
            ]),
            _: 1
          })
        ]),
        _: 1
      }),
      _createVNode$1(_component_v_card_text, null, {
        default: _withCtx$1(() => [
          _createElementVNode$1("div", _hoisted_1$1, [
            _createElementVNode$1("div", _hoisted_2$1, [
              _createVNode$1(_component_v_select, {
                modelValue: level.value,
                "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((level).value = $event)),
                items: levelItems,
                label: "级别",
                density: "comfortable",
                variant: "outlined",
                "hide-details": "",
                "prepend-inner-icon": "mdi-filter-variant",
                class: "log-filter-item log-filter-select"
              }, null, 8, ["modelValue"]),
              _createVNode$1(_component_v_select, {
                modelValue: source.value,
                "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((source).value = $event)),
                items: sourceItems,
                label: "来源",
                density: "comfortable",
                variant: "outlined",
                "hide-details": "",
                "prepend-inner-icon": "mdi-source-branch",
                class: "log-filter-item log-filter-select"
              }, null, 8, ["modelValue"]),
              _createVNode$1(_component_v_text_field, {
                modelValue: keyword.value,
                "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((keyword).value = $event)),
                label: "关键词",
                placeholder: "搜索日志内容或来源，回车立即查询",
                density: "comfortable",
                variant: "outlined",
                "hide-details": "",
                clearable: "",
                "prepend-inner-icon": "mdi-magnify",
                class: "log-filter-item log-filter-keyword",
                onKeyup: _withKeys(load, ["enter"])
              }, null, 8, ["modelValue"])
            ]),
            _createElementVNode$1("div", _hoisted_3$1, [
              _createVNode$1(_component_v_btn, {
                variant: "outlined",
                "prepend-icon": autoRefresh.value ? 'mdi-pause' : 'mdi-play',
                class: "log-auto-btn",
                onClick: _cache[3] || (_cache[3] = $event => (autoRefresh.value = !autoRefresh.value))
              }, {
                default: _withCtx$1(() => [
                  _createTextVNode$1(_toDisplayString$1(autoRefresh.value ? '暂停自动刷新' : '继续自动刷新'), 1)
                ]),
                _: 1
              }, 8, ["prepend-icon"]),
              _createVNode$1(_component_v_btn, {
                variant: "outlined",
                "prepend-icon": "mdi-download",
                class: "log-download-btn",
                onClick: downloadLogs
              }, {
                default: _withCtx$1(() => [...(_cache[6] || (_cache[6] = [
                  _createTextVNode$1(" 下载日志 ", -1)
                ]))]),
                _: 1
              }),
              _createVNode$1(_component_v_btn, {
                color: "primary",
                variant: "elevated",
                loading: loading.value,
                "prepend-icon": "mdi-refresh",
                class: "log-refresh-btn",
                onClick: load
              }, {
                default: _withCtx$1(() => [...(_cache[7] || (_cache[7] = [
                  _createTextVNode$1(" 刷新 ", -1)
                ]))]),
                _: 1
              }, 8, ["loading"])
            ])
          ]),
          (loadFailed.value)
            ? (_openBlock$1(), _createBlock$1(_component_v_alert, {
                key: 0,
                type: "error",
                variant: "tonal",
                density: "compact",
                class: "mb-3"
              }, {
                default: _withCtx$1(() => [...(_cache[8] || (_cache[8] = [
                  _createTextVNode$1(" 日志加载失败，请稍后重试。 ", -1)
                ]))]),
                _: 1
              }))
            : _createCommentVNode$1("", true),
          _createElementVNode$1("div", _hoisted_4$1, [
            (logs.value.length === 0)
              ? (_openBlock$1(), _createElementBlock$1("div", _hoisted_5$1, _toDisplayString$1(loading.value ? '正在加载日志…' : '该筛选下暂无日志，换个级别/来源或清空关键词'), 1))
              : _createCommentVNode$1("", true),
            (_openBlock$1(true), _createElementBlock$1(_Fragment$1, null, _renderList$1(renderedLogs.value, (lg) => {
              return (_openBlock$1(), _createElementBlock$1("div", {
                key: lg._key,
                class: "log-row"
              }, [
                _createElementVNode$1("span", {
                  class: _normalizeClass$1(['log-ts', isTsOpen(lg._key) ? 'log-ts-open' : '']),
                  style: {"cursor":"pointer"},
                  onClick: $event => (toggleTs(lg._key))
                }, _toDisplayString$1(isTsOpen(lg._key) ? String(lg.ts || '') : logTime(lg.ts)), 11, _hoisted_6$1),
                _createElementVNode$1("span", {
                  class: _normalizeClass$1('log-src ' + logSrcClass(lg.source)),
                  title: String(lg.source || '')
                }, _toDisplayString$1(lg.source || '—'), 11, _hoisted_7$1),
                _createElementVNode$1("span", {
                  class: _normalizeClass$1('log-lv log-lv-' + String(lg.level || 'unknown').toLowerCase())
                }, _toDisplayString$1(String(lg.level || '').toUpperCase()), 3),
                _createElementVNode$1("span", _hoisted_8$1, [
                  _createTextVNode$1(_toDisplayString$1(msgTitle(lg.msg || '')), 1),
                  (msgDetail(lg.msg || ''))
                    ? (_openBlock$1(), _createElementBlock$1("span", _hoisted_9$1, _toDisplayString$1(msgDetail(lg.msg || '')), 1))
                    : _createCommentVNode$1("", true)
                ])
              ]))
            }), 128))
          ]),
          (logs.value.length > LOG_RENDER_LIMIT)
            ? (_openBlock$1(), _createElementBlock$1("div", _hoisted_10$1, " 已加载 " + _toDisplayString$1(logs.value.length) + " 条，页面仅显示最新 " + _toDisplayString$1(LOG_RENDER_LIMIT) + " 条，请用级别 / 来源 / 关键词筛选缩小范围。 ", 1))
            : _createCommentVNode$1("", true)
        ]),
        _: 1
      })
    ]),
    _: 1
  }))
}
}

};

// main.js 只进调试入口 index-*.js，宿主加载 remote 时不走它，在 main.js 里 import 无用；
// 不引这里，重建的 AppPage CSS 只有 var(--mpt-*) 引用、没有 :root 定义，令牌全部失效。
const {computed,createElementVNode,createTextVNode,defineComponent,h,onMounted,onUnmounted,ref,resolveComponent} = await importShared('vue');

// 承载 richSpans / flowCard / flowGridAligned 的 VNode 数组输出（VNodes 见 ./components/VNodes.vue）。
const _sfc_main = defineComponent({
  name: 'AppPage',
  components: { KpiBox, StatusTile, PosterWall: _sfc_main$8, RecordsCard: _sfc_main$7, ShowDetail: _sfc_main$6, GapfillCard: _sfc_main$3, WashCard: _sfc_main$2, LogCard: _sfc_main$1, VNodes: _sfc_main$5 },
  props: {
    api: { type: Object, default: () => ({}) },
    pluginId: { type: String, default: 'MpTtdLink' },
    sourcePluginId: { type: String, default: '' }
  },
  setup(props) {
    const mptApi = createApi(props.api, props.pluginId);
    const apiProp = computed(() => props.api);
    const loading = ref(true);
    const snapshot = ref(null);
    const snapshotMissing = ref(false);
    const snapshotLoadFailed = ref(false);
    const pluginVersion = computed(() => String(snapshot.value?.version || ''));
    const progressInfo = ref(null);
    // 2.4.51（老板 22:35）：暂停/继续乐观锁——点继续后后端要等下一批 tick 才翻
    // running，期间轮询拿到的旧 paused 会把界面打回「继续」。锁定期内（15 秒）
    // 轮询结果保留目标状态，后端对齐或到期自动释放；双向一致。
    let pauseOptimistic = null;
    function mergeProgress(p) {
      // 2.4.52：乐观锁按作业匹配，双栏时只锁点过的那一栏。
      if (pauseOptimistic && p) {
        const list = Array.isArray(p.action_progresses) ? p.action_progresses : (p.action_progress ? [p.action_progress] : []);
        const hit = list.find(x => String(x?.action || '') === pauseOptimistic.action);
        if (!hit || hit.status === pauseOptimistic.status || Date.now() > pauseOptimistic.until) {
          pauseOptimistic = null;
        } else if (['running', 'paused'].includes(hit.status)) {
          const fix = x => String(x?.action || '') === pauseOptimistic.action ? { ...x, status: pauseOptimistic.status } : x;
          return { ...p, action_progress: p.action_progress ? fix(p.action_progress) : p.action_progress, action_progresses: list.map(fix) }
        }
      }
      return p
    }
    const progressLoaded = ref(false);
    const notice = ref(null);
    const selectedSid = ref(null);
    // 折叠指示符（P2-26）：联动规则 <details> 展开时 summary 文字同步变 ▾。
    const rulesOpen = ref(false);
    function onRulesToggle(e) {
      rulesOpen.value = e.target.open;
    }
    const gapfillConfirmUntil = ref(0);
    const washConfirmUntil = ref(0);
    const gapfillCardRef = ref(null);
    const washCardRef = ref(null);
    // 2.4.48（老板 20:58/20:59）：扫描/收集运行时提示条 X 左边「展开查看」，
    // 展开下方候选表看已累积候选（每批自动追加），扫描继续不受影响；
    // 收起只折叠。补全洗版一致（按当前作业选卡）。
    const candidatesExpanded = ref(false);
    async function toggleCandidates() {
      const action = String(runningProgress.value?.action || watchedAction.value || '');
      const card = action.includes('补全') ? gapfillCardRef.value : washCardRef.value;
      candidatesExpanded.value = !candidatesExpanded.value;
      if (card?.setCollapsed) card.setCollapsed(!candidatesExpanded.value);
      if (candidatesExpanded.value) {
        await card?.reload();
        const el = document.querySelector(
          action.includes('补全') ? '.plan-card-gapfill' : '.plan-card-wash');
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
    const busy = ref({});
    let noticeTimer = null;
    let progressTimer = null;
    let gapfillTimer = null;
    let washTimer = null;
    let actionWatchTimer = null;
    let actionWatchTimeout = null;
    let actionWatchInFlight = false;
    const watchedAction = ref(null);
    // v2.3.20：状态栏三态——进行中（蓝色，不自动消失）/ 完成（绿色，8 秒后消失）/ 出错（红色，8 秒后消失）。
    // 进行中的动作用 action_progress 驱动：每 3 秒查一次 /progress，翻到 done/error 就把栏变绿/变红。
    function showNotice(message, ok, state) {
      const st = state || (ok ? 'success' : 'error');
      notice.value = { text: message, ok, state: st };
      if (noticeTimer) clearTimeout(noticeTimer);
      if (st !== 'running') {
        noticeTimer = setTimeout(() => {
          notice.value = null;
        }, 8e3);
      }
    }
    function stopActionWatch() {
      if (actionWatchTimer) { clearInterval(actionWatchTimer); actionWatchTimer = null; }
      if (actionWatchTimeout) { clearTimeout(actionWatchTimeout); actionWatchTimeout = null; }
      watchedAction.value = null;
    }
    async function watchActionProgress() {
      if (!watchedAction.value || actionWatchInFlight || document.hidden) return
      actionWatchInFlight = true;
      try {
        const p = await mptApi.get('/progress');
        progressInfo.value = mergeProgress(p);
        const ap = (Array.isArray(p?.action_progresses) ? p.action_progresses : [p?.action_progress]).find(x => String(x?.action || '') === watchedAction.value);
        if (!ap) return
        if (ap.status === 'done') {
          stopActionWatch();
          showNotice(String(ap.message || '操作完成'), true, 'success');
        } else if (ap.status === 'error') {
          stopActionWatch();
          showNotice(String(ap.message || '操作出错'), false, 'error');
        }
      } catch { /* 下轮重试 */ } finally { actionWatchInFlight = false; }
    }
    function showActionStart(action, message) {
      stopActionWatch();
      watchedAction.value = String(action || '');
      showNotice(message, true, 'running');
      actionWatchTimer = setInterval(() => { watchActionProgress(); }, 3e3);
      actionWatchTimeout = setTimeout(() => {
        stopActionWatch();
        showNotice('操作状态未知（等待超时），请刷新页面确认结果', false);
      }, 10 * 60 * 1e3);
    }
    async function loadSnapshot() {
      try {
        const snap = await mptApi.get('/snapshot', { timeoutMs: 240000 });
        if (snap && typeof snap === 'object' && snap.totals) {
          snapshot.value = snap;
          snapshotMissing.value = false;
          snapshotLoadFailed.value = false;
          return true
        }
        snapshotMissing.value = true;
        snapshotLoadFailed.value = false;
        return false
      } catch {
        snapshotMissing.value = false;
        snapshotLoadFailed.value = true;
        return false
      }
    }
    async function loadProgress() {
      try {
        const p = await mptApi.get('/progress');
        progressInfo.value = mergeProgress(p);
        progressLoaded.value = true;
      } catch {
        // 已有进度数据时保留旧表，不因一次失败整表消失。
        if (!progressInfo.value) progressLoaded.value = false;
      }
    }
    async function loadAll() {
      loading.value = true;
      await Promise.all([loadSnapshot(), loadProgress()]);
      loading.value = false;
    }
    let snapPollDead = false;
    let snapPolling = false;
    async function pollSnapshotUntilFresh() {
      if (snapPolling) return
      snapPolling = true;
      try {
        const before = snapshot.value?.generated_at || '';
        const deadline = Date.now() + 3e5; // 2.5.9：快照后端预算240秒，轮询60秒必误报超时
        while (!snapPollDead && Date.now() < deadline) {
          await new Promise((r) => setTimeout(r, 5e3));
          if (snapPollDead) return
          const ok = await loadSnapshot();
          if (snapPollDead) return
          if (ok && snapshot.value && snapshot.value.generated_at !== before) return
          await loadProgress();
        }
        if (!snapPollDead) showNotice('快照生成超时，请稍后点重试', false);
      } finally {
        snapPolling = false;
      }
    }
    onMounted(() => {
      loadAll();
      document.addEventListener('visibilitychange', onVisChange);
      // 2.4.90（老板 14:40）：切页回来进度条恢复——定时查进度不再以
      // 已有 running 为前提，首次加载失败/执行后返回都能补上进度栏。
      progressTimer = setInterval(() => {
        if (!document.hidden) loadProgress();
      }, 1e4);
    });
    onUnmounted(() => {
      snapPollDead = true;
      document.removeEventListener('visibilitychange', onVisChange);
      if (progressTimer) clearInterval(progressTimer);
      if (noticeTimer) clearTimeout(noticeTimer);
      if (gapfillTimer) clearTimeout(gapfillTimer);
      if (washTimer) clearTimeout(washTimer);
      stopActionWatch();
    });
    // v2.2.84：快捷配置（前端渲染——插件是 Vue 联邦模式，get_page() 的 JSON 不显示）。
    // v2.2.94：乐观更新。点击后立即翻转药丸，不等接口返回；
    // 成功后清除覆盖层并刷新快照，失败则回滚。
    // 修复前必须等 POST + GET /snapshot 全部完成才有视觉反应，中间任一步慢就表现为「点了没反应」。
    const qcLocal = ref({});
    const quickCfg = computed(() => ({
      auto_wash_scan: true,
      ...((snapshot.value && snapshot.value.quick_config) || {}),
      ...qcLocal.value
    }));
    const qcSavingKey = ref('');
    function _qcApplyOptimistic(payload) {
      const next = { ...qcLocal.value };
      if ('max_sel_points' in payload) next.max_sel_points = Number(payload.max_sel_points);
      if ('daily_points_cap' in payload) next.daily_points_cap = Number(payload.daily_points_cap);
      if ('pack_text_fallback' in payload) next.pack_text_fallback = !!payload.pack_text_fallback;
      if ('auto_wash_scan' in payload) next.auto_wash_scan = !!payload.auto_wash_scan;
      if ('wash_exclude_iso' in payload) next.wash_exclude_iso = !!payload.wash_exclude_iso;
      if ('wash_exclude_bdmv' in payload) next.wash_exclude_bdmv = !!payload.wash_exclude_bdmv;
      if ('wash_exclude_strm_no_info' in payload) next.wash_exclude_strm_no_info = !!payload.wash_exclude_strm_no_info;
      if ('wash_exclude_sensitive' in payload) next.wash_exclude_sensitive = !!payload.wash_exclude_sensitive;
      if ('wash_exclude_protect' in payload) next.wash_exclude_protect = !!payload.wash_exclude_protect;
      const base = String(next.allowed_providers != null ? next.allowed_providers : ((snapshot.value && snapshot.value.quick_config) || {}).allowed_providers || '115,offline');
      let touched = false;
      const cur = new Set(base.split(',').map((x) => x.trim().toLowerCase()).filter(Boolean));
      for (const k of ['use_115', 'use_123', 'use_guangya', 'use_offline']) {
        if (k in payload) {
          touched = true;
          const prov = k.replace('use_', '');
          if (payload[k]) cur.add(prov); else cur.delete(prov);
        }
      }
      if (touched) next.allowed_providers = Array.from(cur).sort().join(',');
      qcLocal.value = next;
    }
    const qcProviders = computed(() => {
      const allow = String(quickCfg.value.allowed_providers || '115,offline').split(',').map((x) => x.trim().toLowerCase()).filter(Boolean);
      const conf = (quickCfg.value.ttd_configured || []).map((x) => String(x).toLowerCase());
      return [
        { key: '115', label: '115', on: allow.includes('115'), ok: conf.includes('115') },
        { key: '123', label: '123', on: allow.includes('123'), ok: conf.includes('123') },
        { key: 'guangya', label: '光鸭', on: allow.includes('guangya'), ok: conf.includes('guangya') },
        { key: 'offline', label: '磁力', on: allow.includes('offline'), ok: true }
      ]
    });
    async function saveQuickCfg(payload, label) {
      const prevLocal = { ...qcLocal.value };
      _qcApplyOptimistic(payload);
      const touchedKeys = Object.keys(payload || {});
      const hasProv = touchedKeys.some((k) => ['use_115', 'use_123', 'use_guangya', 'use_offline'].includes(k));
      const saveKey = touchedKeys[0] || '';
      qcSavingKey.value = saveKey;
      try {
        await mptApi.post('/save_config', payload);
        showNotice(`已保存：${label}（即时生效，无需重启）`, true);
        await loadSnapshot();
      } catch (e) {
        const next = { ...qcLocal.value };
        for (const k of touchedKeys) {
          if (k in prevLocal) next[k] = prevLocal[k];
          else delete next[k];
        }
        if (hasProv) {
          if ('allowed_providers' in prevLocal) next.allowed_providers = prevLocal.allowed_providers;
          else delete next.allowed_providers;
        }
        qcLocal.value = next;
        showNotice(e instanceof Error ? e.message : '保存失败', false);
      } finally {
        qcSavingKey.value = '';
      }
    }
    function toggleProvider(p) {
      if (!p.ok) return
      saveQuickCfg({ ['use_' + p.key]: !p.on }, `${p.label} ${p.on ? '弃用' : '启用'}`);
    }
    // v2.2.86：四行统一为同一套药丸样式。
    // 选中 = 有框 + 主色 + 加粗；未选中 = 白字无框；未配置 = 置灰禁点。
    async function doReconcile() {
      busy.value.reconcile = true;
      try {
        await mptApi.post('/reconcile', {});
        showActionStart('全量对账', '已开始全量对账（后台执行），完成后发通知');
        loadProgress();
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '全量对账失败', false);
      } finally {
        busy.value.reconcile = false;
      }
    }
    async function doConfirmTransferred() {
      busy.value.confirm = true;
      try {
        await mptApi.post('/confirm_transferred', { subscribe_id: '' });
        showActionStart('确认回写', '已开始确认回写（后台执行），完成后发通知');
        loadProgress();
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '确认回写失败', false);
      } finally {
        busy.value.confirm = false;
      }
    }
    const washConfirmPending = computed(() => washConfirmUntil.value > Date.now());
    async function doCancelWashConfirm() {
      try {
        await mptApi.post('/cancel_wash_confirm', {});
        washConfirmUntil.value = 0;
        showNotice('已取消一键洗版确认', true);
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '取消失败', false);
      }
    }
    async function waitWashDoneAndReload(watchAction) {
      const deadline = Date.now() + 15 * 60 * 1e3;
      while (!snapPollDead && Date.now() < deadline) {
        await new Promise((r) => setTimeout(r, 5e3));
        if (snapPollDead) return
        try {
          const p = await mptApi.get('/progress');
          if (snapPollDead) return
          const list = Array.isArray(p?.action_progresses) && p.action_progresses.length
            ? p.action_progresses : [p?.action_progress];
          const ap = list.find((x) => x && String(x.action || '') === watchAction);
          if (!ap || ap.status !== 'running') break
        } catch { break }
      }
      if (snapPollDead) return
      await washCardRef.value?.reload();
      await loadProgress();
    }
    async function doWash() {
      busy.value.wash = true;
      try {
        const data = await mptApi.post('/wash_collect', {});
        if (data.confirm_pending) {
          washConfirmUntil.value = Date.now() + 6e4;
          if (washTimer) clearTimeout(washTimer);
          washTimer = setTimeout(() => { washConfirmUntil.value = 0; }, 6e4);
          showNotice(data.message || '一键洗版将扫描 Emby 全库已有资源、找出优先级明确更高的升级候选（只读收集，暂不下载/扣分），请在 60 秒内再次点击确认', true);
          return
        }
        washConfirmUntil.value = 0;
        const watchAction = data.resumed ? '自动扫库' : '一键洗版';
        showActionStart(watchAction, data.resumed ? '已从断点继续一键洗版扫描（候选保留，只读收集，暂不下载/扣分），完成后发通知' : '已开始一键洗版扫描（只读收集，暂不下载/扣分），完成后发通知');
        loadProgress();
        void waitWashDoneAndReload(watchAction);
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '一键洗版失败', false);
      } finally {
        busy.value.wash = false;
      }
    }
    async function doTestConnection() {
      busy.value.test = true;
      try {
        await mptApi.post('/test_connection', {});
        showNotice('连接测试完成', true);
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '连接测试失败', false);
      } finally {
        busy.value.test = false;
      }
    }
    const gapfillConfirmPending = computed(() => gapfillConfirmUntil.value > Date.now());
    async function waitGapfillDoneAndReload() {
      const deadline = Date.now() + 10 * 60 * 1e3;
      while (!snapPollDead && Date.now() < deadline) {
        await new Promise((r) => setTimeout(r, 5e3));
        if (snapPollDead) return
        try {
          const p = await mptApi.get('/progress');
          if (snapPollDead) return
          const list = Array.isArray(p?.action_progresses) && p.action_progresses.length
            ? p.action_progresses : [p?.action_progress];
          const stillRunning = list.some((ap) => ap && ap.status === 'running'
            && String(ap.action || '').includes('补全'));
          if (!stillRunning) break
        } catch {
          break
        }
      }
      if (snapPollDead) return
      await gapfillCardRef.value?.reload();
      await loadProgress();
    }
    async function doGapfillCollect() {
      busy.value.gapfill = true;
      try {
        const data = await mptApi.post('/gapfill_collect', {});
        if (data.confirm_pending) {
          gapfillConfirmUntil.value = Date.now() + 6e4;
          if (gapfillTimer) clearTimeout(gapfillTimer);
          gapfillTimer = setTimeout(() => {
            gapfillConfirmUntil.value = 0;
          }, 6e4);
          showNotice('一键补全将统计全部已播缺集、按剧并行搜索 MP 与 TTD 并各出一个最优方案（只读收集，暂不下载/扣分），请在 60 秒内再次点击确认', true);
        } else if (data.started) {
          gapfillConfirmUntil.value = 0;
          showNotice('已开始收集一键补全双方案候选表（后台按剧搜索 MP 与 TTD），完成后在页面提示', true);
          loadProgress();
          void waitGapfillDoneAndReload();
        }
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '一键补全失败', false);
      } finally {
        busy.value.gapfill = false;
      }
    }
    async function doCancelGapfill() {
      try {
        await mptApi.post('/cancel_gapfill', {});
        gapfillConfirmUntil.value = 0;
        showNotice('已取消一键补全确认', true);
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '取消失败', false);
      }
    }
    async function doRefreshSnapshot() {
      busy.value.refresh = true;
      try {
        await mptApi.post('/refresh_snapshot', {}, { timeoutMs: 120000 });
        showActionStart('刷新快照', '已开始刷新显示快照（后台聚合，约 40–60 秒完成），稍后自动更新');
        await pollSnapshotUntilFresh();
      } catch (e) {
        showNotice(e instanceof Error ? e.message : '刷新快照失败', false);
      } finally {
        busy.value.refresh = false;
      }
    }
    const selectedShow = computed(() => {
      if (selectedSid.value === null || !snapshot.value) return null
      return (snapshot.value.shows || []).find((s) => String(s.sid) === String(selectedSid.value)) || null
    });
    // 2.4.47（老板 19:28/19:29）：详情返回回到点击前位置（全局所有入口一致，
    // 含订阅中心海报墙/候选表/记录卡片），不再回订阅中心顶部。
    // 进详情前记滚动位置（window 与实际滚动容器都记），返回时恢复；
    // 列表重渲染高度变化时多次重试对齐。
    let savedScroll = null;
    function captureScroll() {
      const els = [];
      document.querySelectorAll('*').forEach((el) => {
        if (el.scrollTop > 0 && el.scrollHeight > el.clientHeight + 4) els.push(el);
      });
      savedScroll = { y: window.scrollY || 0, els: els.map((el) => ({ el, top: el.scrollTop })) };
    }
    function restoreScroll() {
      if (!savedScroll) return
      const { y, els } = savedScroll;
      const apply = () => {
        window.scrollTo({ top: y });
        els.forEach(({ el, top }) => { if (el.isConnected) el.scrollTop = top; });
      };
      apply()
      ;[50, 150, 350, 700].forEach((ms) => setTimeout(apply, ms));
    }
    async function goDetail(sid) {
      captureScroll();
      selectedSid.value = sid;
      try {
        await mptApi.post('/select_show', { subscribe_id: String(sid) });
      } catch {
      }
      window.scrollTo({ top: 0 });
    }
    async function goOverview() {
      selectedSid.value = null;
      try {
        await mptApi.post('/select_show', { subscribe_id: '' });
      } catch {
      }
      setTimeout(restoreScroll, 80);
    }
    function onProtectChange(list) {
      if (snapshot.value && Array.isArray(list)) {
        snapshot.value = { ...snapshot.value, wash_protected: list };
      }
    }
    const totals = computed(() => snapshot.value?.totals || {});
    const shows = computed(() => snapshot.value?.shows || []);
    const activeShows = computed(() => shows.value.filter((b) => b.state === 'R'));
    const pausedShows = computed(() => shows.value.filter((b) => b.state !== 'R'));
    const actRangeEps = computed(() => Number(totals.value.active_range_eps ?? activeShows.value.reduce((s, b) => s + Number(b.range_eps || 0), 0)));
    const actHaveEps = computed(() => Number(totals.value.active_have_eps ?? activeShows.value.reduce((s, b) => s + Number(b.have_eps || 0), 0)));
    const actMissEps = computed(() => Number(totals.value.active_missing_eps ?? activeShows.value.reduce((s, b) => s + Number(b.missing_eps || 0), 0)));
    const actMissSubs = computed(() => Number(totals.value.active_missing_subs ?? activeShows.value.filter((b) => Number(b.missing_eps || 0) > 0).length));
    const actUnairedEps = computed(() => Number(totals.value.active_unaired_eps ?? activeShows.value.reduce((s, b) => s + Number(b.unaired_eps || 0), 0)));
    const pausedMissEps = computed(() => Number(totals.value.paused_missing_eps ?? pausedShows.value.reduce((s, b) => s + Number(b.missing_eps || 0), 0)));
    const actPct = computed(
      () => actRangeEps.value > 0 ? Math.max(0, Math.min(actMissEps.value > 0 ? 99 : 100, Math.floor(actHaveEps.value * 100 / actRangeEps.value))) : 100
    );
    const missSub = computed(() => {
      let s = actMissEps.value ? `${actMissSubs.value} 部有已播缺集` : `${activeShows.value.length} 部已播全部追齐`;
      if (actUnairedEps.value) s += ` · 待播 ${actUnairedEps.value} 集`;
      if (pausedMissEps.value) s += ` · 非在追缺 ${pausedMissEps.value} 集`;
      return s
    });
    const monEn = computed(() => Number(totals.value.monitor_enabled || 0));
    const monTot = computed(() => Number(totals.value.mp_total || totals.value.monitor_total || 0));
    const overdueN = computed(() => Number(totals.value.monitor_overdue || 0));
    const unlN = computed(() => Number(totals.value.unlinked || 0));
    const orgToday = computed(() => Number(totals.value.organized_today_eps || 0));
    const trToday = computed(() => Number(totals.value.transferred_today_eps || 0));
    const wbRounds = computed(() => Number(snapshot.value?.writeback_daily?.rounds || 0));
    const wbWritten = computed(() => Number(snapshot.value?.writeback_daily?.written || 0));
    const re0 = computed(() => snapshot.value?.re0_status || {});
    const ptsVal = computed(() => {
      const p = re0.value.points;
      return p !== null && p !== void 0 ? `${p} 分` : '余额未知'
    });
    const todaySpent = computed(() => Number(totals.value.today_points_spent || 0));
    const checkedIn = computed(() => re0.value.checked_in_today);
    const signinDays = computed(() => re0.value.signin_days_total);
    const chkVal = computed(() => {
      if (checkedIn.value === true) {
        const earned = re0.value.today_earned_points;
        return earned !== null && earned !== void 0 ? `已签到（+${earned} 分）` : '已签到'
      }
      if (checkedIn.value === false) return '未签到'
      return '签到状态未知'
    });
    const chkIcon = computed(
      () => checkedIn.value === true ? 'mdi-calendar-check-outline' : checkedIn.value === false ? 'mdi-calendar-alert' : 'mdi-calendar-question'
    );
    const chkSub = computed(() => `累计签到 ${signinDays.value !== null && signinDays.value !== void 0 ? String(signinDays.value) : '—'} 天`);
    const ttdLiveOk = computed(() => !!re0.value.ok);
    const embyOk = computed(() => !!snapshot.value?.emby_ok);
    const connVal = computed(() => ttdLiveOk.value && embyOk.value ? '连接正常' : ttdLiveOk.value || embyOk.value ? '部分异常' : '连接异常');
    const connIcon = computed(
      () => ttdLiveOk.value && embyOk.value ? 'mdi-lan-connect' : ttdLiveOk.value || embyOk.value ? 'mdi-lan-pending' : 'mdi-lan-disconnect'
    );
    const connAccent = computed(
      () => ttdLiveOk.value && embyOk.value ? 'var(--mpt-green)' : ttdLiveOk.value || embyOk.value ? 'var(--mpt-orange)' : 'var(--mpt-red)'
    );
    const embyReason = computed(() => String(snapshot.value?.emby_error || ''));
    const ttdReason = computed(() => String(snapshot.value?.re0_status?.error || ''));
    const escHtml = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    const connSub = computed(() => {
      const t = ttdLiveOk.value ? '正常' : `异常：${(ttdReason.value || '原因未知').slice(0, 18)}`;
      const e = embyOk.value ? '正常' : `异常：${(embyReason.value || '原因未知').slice(0, 18)}`;
      return `TTD ${t} · Emby ${e}`
    });
    const connSubHtml = computed(() => {
      const ttdWord = ttdLiveOk.value ? `<span style="color:var(--mpt-green)">正常</span>` : `<span style="color:var(--mpt-red)">异常：${escHtml((ttdReason.value || '原因未知').slice(0, 18))}</span>`;
      const embyWord = embyOk.value ? `<span style="color:var(--mpt-green)">正常</span>` : `<span style="color:var(--mpt-red)">异常：${escHtml((embyReason.value || '原因未知').slice(0, 18))}</span>`;
      return `TTD ${ttdWord} · Emby ${embyWord}`
    });
    const connSubFull = computed(() => {
      const ttdDetail = ttdLiveOk.value ? 'TTD 正常（HTTP 200）' : `TTD 异常：${ttdReason.value || '原因未知'}`;
      const embyDetail = embyOk.value ? 'Emby 正常' : `Emby 异常：${embyReason.value || '原因未知'}`;
      return `${ttdDetail} · ${embyDetail}`
    });
    const hdrDotColor = computed(() => connAccent.value);
    const genHhmm = computed(() => {
      const g = snapshot.value?.generated_at || '';
      const m = g.match(/T(\d{2}):(\d{2})/);
      return m ? `${m[1]}:${m[2]}` : ''
    });
    const genDateTime = computed(() => {
      const g = snapshot.value?.generated_at || '';
      const m = g.match(/(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/);
      return m ? `${m[2]}-${m[3]} ${m[4]}:${m[5]}` : '时间未知'
    });
    const snapshotAgeMin = computed(() => {
      const g = snapshot.value?.generated_at || '';
      if (!g) return null
      const t = new Date(g).getTime();
      if (Number.isNaN(t)) return null
      return (Date.now() - t) / 6e4
    });
    const snapshotWarn = computed(() => {
      if (!snapshot.value) return ''
      const parts = [];
      if (snapshot.value.ok !== true) parts.push(snapshot.value.partial ? '快照部分失败' : '快照生成失败');
      if (snapshotAgeMin.value !== null && snapshotAgeMin.value > 60) parts.push(`快照已过期 ${Math.floor(snapshotAgeMin.value)} 分钟`);
      return parts.join(' · ')
    });
    // P1-11（a）：切回页面时，若快照已过期（generated_at 超过 SNAP_STALE_MIN 分钟）
    // 才重新加载快照；不轮询、不新增指纹接口。只调 GET /snapshot（读已建好的快照，
    // 不触发后端重建）。loading / snapVisRefreshing / snapPolling 三重 guard 防止
    // 与初始加载、手动刷新重建、重复触发互相干扰；visibilitychange 只在可见切换时
    // 触发一次，重载本身不产生新的 visibility 事件，不会形成刷新循环。
    const SNAP_STALE_MIN = 5;
    let snapVisRefreshing = false;
    async function onVisChange() {
      if (document.hidden) return
      void loadProgress(); // 2.4.90：切回页面立即恢复进度条，不等定时器
      if (loading.value || snapVisRefreshing || snapPolling) return
      const age = snapshotAgeMin.value;
      if (snapshot.value && age === null) return
      if (snapshot.value && age !== null && age <= SNAP_STALE_MIN) return
      snapVisRefreshing = true;
      try {
        await loadSnapshot();
      } finally {
        snapVisRefreshing = false;
      }
    }
    // 2.4.52（老板 22:56）：双作业状态栏——洗版/补全各一栏，标题/进度/暂停继续/副文各自独立。
    const runningProgresses = computed(() => {
      const raw = progressInfo.value?.action_progresses;
      const list = Array.isArray(raw) && raw.length ? raw : (progressInfo.value?.action_progress ? [progressInfo.value.action_progress] : []);
      return list
        .filter(p => p && typeof p === 'object' && (p.status === 'running' || p.status === 'paused'))
        .map(p => {
          const action = String(p.action || '操作');
          const current = Number(p.current || 0);
          const total = Number(p.total || 0);
          const message = String(p.message || '');
          const paused = p.status === 'paused';
          const pct = total > 0 ? Math.round(current * 100 / total) : 0;
          // 2.4.52（老板 22:54）：自动扫库标题「一键洗版·自动扫库中」，暂停态同口径。
          const title = action === '自动扫库'
            ? (paused ? '一键洗版·自动扫库暂停中' : '一键洗版·自动扫库中')
            : action + (paused ? '暂停中' : '进行中…');
          // 2.4.49（老板 21:57）：暂停后副文改暂停中口径，不再显示「正在扫描」。
          let msg = message || '正在处理，点更新进度';
          if (paused) {
            const t = (message.match(/《([^》]+)》/) || [])[1];
            msg = `${t ? `已暂停在《${t}》` : '已暂停'}（${current}/${total}，${pct}%）· 断点与候选保留`;
          }
          return { action, current, total, message, paused, pct, title, msg }
        })
    });
    const runningProgress = computed(() => runningProgresses.value[0] || null);
    // 2.4.48（老板 21:41）：进度区暂停/继续，断点保留候选不丢，补全洗版一致。
    async function togglePause(p) {
      if (!p) p = runningProgress.value;
      if (!p) return
      const base = p.action.includes('补全') ? '/gapfill' : '/wash';
      // 2.4.50（老板 22:23）：点击立即乐观更新（按钮/标题/副文即时切换），
      // 后端确认后 loadProgress 对齐，失败回滚并提示。补全洗版一致。
      const prev = progressInfo.value;
      pauseOptimistic = { action: p.action, status: p.paused ? 'running' : 'paused', until: Date.now() + 15000 };
      if (prev) {
        const fix = x => String(x?.action || '') === p.action ? { ...x, status: p.paused ? 'running' : 'paused' } : x;
        progressInfo.value = {
          ...prev,
          action_progress: prev.action_progress ? fix(prev.action_progress) : prev.action_progress,
          action_progresses: Array.isArray(prev.action_progresses) ? prev.action_progresses.map(fix) : prev.action_progresses
        };
      }
      showNotice(p.paused ? '已继续（从断点续扫）' : '已暂停（断点与候选保留）', p.paused, p.paused ? 'success' : 'warning');
      try {
        await mptApi.post(base + (p.paused ? '_resume' : '_pause'), {});
        await loadProgress();
      } catch (e) {
        pauseOptimistic = null;
        progressInfo.value = prev;
        showNotice(e instanceof Error ? e.message : '暂停/继续失败', false);
      }
    }
    const bgTaskDefs = [
      { id: 'wash', name: '一键洗版', cycle: '手动', interval: null, api: '/wash_collect', btn: '立即洗版', params: {} },
      { id: 'wash_auto', name: '洗版自动扫库', cycle: '每月', interval: null, api: '/wash_auto_trigger', btn: '立即扫库', params: {} },
      { id: 'gapfill', name: '一键补全', cycle: '手动', interval: null, api: '/gapfill_collect', btn: '立即补全', params: {} },
      { id: 'writeback_now', name: '立即回写', cycle: '手动', interval: null, api: '/confirm_transferred', btn: '立即回写', params: {} },
      { id: 'writeback', name: '回写轮询', cycle: '1 小时', interval: 3600, api: '/confirm_transferred', btn: '立即回写', params: {} },
      { id: 'reconcile', name: '全量对账', cycle: '24 小时', interval: 86400, api: '/reconcile', btn: '立即对账', params: {} },
      { id: 'snapshot', name: '刷新', cycle: '每轮回写', interval: 3600, api: '/refresh_snapshot', btn: '立即刷新', params: {} }
    ];
    const bgTasks = computed(() => bgTaskDefs);
    const progTaskId = computed(() => {
      const p = runningProgress.value;
      if (!p) return null
      const map = { 确认回写: 'writeback', 全量对账: 'reconcile', 一键洗版: 'wash', 一键补全缺集: 'gapfill', 自动扫库: 'wash_auto' };
      return map[p.action] || null
    });
    // 2.4.26（F-S7）：上海日期/时间走 helpers fmtCstDate/fmtCstHm（与 RecordsCard isTodayRec 同一入口）。
    function fmtBgTime(ts) {
      if (!ts) return '—'
      try {
        const d = new Date(ts * 1e3);
        const today = todayCst();
        const ds = fmtCstDate(d);
        const hm = fmtCstHm(d);
        if (ds === today) return hm
        return `${ds.slice(5, 7)}-${ds.slice(8, 10)} ${hm}`
      } catch {
        return '—'
      }
    }
    function bgRec(id) {
      if (id === 'writeback_now') id = 'writeback';
      const ts = progressInfo.value?.task_status;
      if (ts && typeof ts === 'object') {
        const rec = ts[id];
        if (rec && typeof rec === 'object') return rec
      }
      return null
    }
    function bgStatus(id) {
      if (id === 'wash_auto') {
        const aw = progressInfo.value?.wash_auto;
        if (aw && aw.enabled === false) return { text: '已关闭', cls: 'text-center text-no-wrap text-medium-emphasis', err: '' }
        if (aw && aw.status === 'running') return { text: '运行中', cls: 'text-center text-no-wrap text-info font-weight-bold', err: '' }
        if (aw && aw.status === 'paused') return { text: '让路暂停', cls: 'text-center text-no-wrap text-warning', err: String(aw.pause_reason || '') }
        if (aw && aw.status === 'waiting') return { text: '待下轮', cls: 'text-center text-no-wrap text-success', err: '' }
      }
      const rec = bgRec(id);
      const lastResult = rec?.result ? String(rec.result) : '';
      const lastErr = rec?.error ? String(rec.error) : '';
      if (progTaskId.value === id || (id === 'writeback_now' && progTaskId.value === 'writeback')) return { text: '运行中', cls: 'text-center text-no-wrap text-info font-weight-bold', err: '' }
      if (lastResult === 'ok') return { text: '正常', cls: 'text-center text-no-wrap text-success', err: lastErr }
      if (lastResult === 'error') return { text: '异常', cls: 'text-center text-no-wrap text-error font-weight-bold', err: lastErr }
      return { text: '未运行', cls: 'text-center text-no-wrap text-medium-emphasis', err: '' }
    }
    function bgLast(t) {
      const rec = bgRec(t.id);
      const last = rec?.last_at ? Number(rec.last_at) : null;
      return fmtBgTime(last)
    }
    function bgNext(t) {
      if (t.id === 'wash_auto') {
        const aw = progressInfo.value?.wash_auto;
        if (aw && aw.next_due_at) return fmtBgTime(Number(aw.next_due_at))
        return '静默时推进'
      }
      const rec = bgRec(t.id);
      const last = rec?.last_at ? Number(rec.last_at) : null;
      if (t.interval && last) return fmtBgTime(last + t.interval)
      if (t.id === 'gapfill' || t.id === 'wash' || t.id === 'writeback_now') return '手动触发'
      return '—'
    }
    async function runBgTask(t) {
      if (busy.value['bg_' + t.id]) return
      // 2.4.87：立即洗版/补全走主按钮同一入口，处理 confirm_pending
      // 二次确认，不再把「待确认」误报成「已开始」。
      if (t.id === 'wash') return doWash()
      if (t.id === 'gapfill') return doGapfillCollect()
      busy.value['bg_' + t.id] = true;
      try {
        const data = await mptApi.post(t.api, t.params);
        if (data?.confirm_pending) {
          showNotice(data.message || `${t.name}需要再次点击确认`, true);
          return
        }
        showNotice(`已开始${t.name}（后台执行），完成后发通知`, true);
        loadProgress();
      } catch (e) {
        showNotice(e instanceof Error ? e.message : `${t.name}失败`, false);
      } finally {
        busy.value['bg_' + t.id] = false;
      }
    }
    const ruleItems = [
      { title: '监控与主动搜索', pts: ['监控只剩频道监控（推）：115 免费线和 Re0 线（免费直接转、付费按缺集解锁），频道一有新帖就推过来，不用轮询。', '主动搜索（拉）只有三种触发：新订阅添加时搜一次、手动点补搜、每周定时缺集搜索（每 **10080 分钟**一次）。', '推负责实时上新，拉负责补缺，分工明确。'], icon: 'mdi-access-point', accent: 'var(--mpt-pink)' },
      { title: '115 整包照转', pts: ['115 频道监控免费：白名单命中即整包照转，不挑集、不比画质，先整包拿下来。', '洗版不在转存时做，留到整理侧做：按片源 → 动态范围 → 分辨率 → 高码 → 单集平均大小的顺序比，只保留更好的。', '整包照转保证不漏集，洗版保证不占多余空间。'], icon: 'mdi-package-variant', accent: 'var(--mpt-blue)' },
      { title: '主动补搜与选片', pts: ['选片按 MP 规则组 pri_order 评分，与 PT 种子用同一标尺打分，网盘资源和 PT 种子可比。', '与洗版共用同一升级守卫：严禁画质/动态范围/分辨率降级，同档仅差体积须大 **30%** 以上，现有片源未知→WEB-DL 不算提升；持平或更差的不转。', '已解锁的 **0 分**候选优先（不花积分）；要花积分的，单集上限默认 **10 分**（以当前配置为准），超过直接跳过。'], icon: 'mdi-magnify', accent: 'var(--mpt-purple)' },
      { title: '洗版顺序', pts: ['洗版按固定顺序比：片源 → 动态范围（杜比视界 / HDR10 / SDR）→ 分辨率 → 高码（HQ 等标记）→ 单集平均大小。', '音频不比（Atmos/DDP 不影响判断）；同画质只差体积须大 **30%** 以上才算大小提升；现有片源未知不作为洗版理由，未知→WEB-DL 不算片源提升。', '只比库里已有的更好才换——“更好才换、不要瞎换”，持平不换。'], icon: 'mdi-swap-horizontal-bold', accent: 'var(--mpt-pink)' },
      { title: '画质定档回写', pts: ['已转存且已整理入库的集，按 MP 洗版规则组定档，回写 episode_priority（**0–100**）。', '用 MP 自己的过滤器算优先级，与 PT 种子的 pri_order 同标尺，网盘和 PT 的画质定档可比。', '过滤器算不到时回退旧映射：2160p 原盘→**100**、WEB-DL→**96**、1080p WEB-DL→**91**、720p→**86**。', '回写后以 TTD 已入库画质为基准：MP 的 PT 资源 pri_order 严格高于它才下载洗版替换，不优于 TTD 的不下载。'], icon: 'mdi-check-decagram-outline', accent: 'var(--mpt-green)' },
      { title: '网盘入库 MP 完成标记', pts: ['网盘已主动搜索并整理入库（A∧B 确认）后，立即按 MP 规则组 pri_order 与 MP 站点资源比对：MP 没有资源、或没有比网盘已入库严格更好且有做种的资源，MP 订阅自动标记完成并清理联动，不再等 pri_order=100 或洗版窗口到期。', 'MP 仍有更好资源时不完成，触发 MP 重搜下载更好版本；同一已入库档位 **24 小时**内不重复搜站比对，网盘档位提升后立即重比。', '转存完成但整理未入库（未识别等）不标记完成，仍按入库口径等整理成功；暂停/待定订阅不自动完成，剧集未播完被订阅助手否决时恢复原档位继续追更。'], icon: 'mdi-check-circle', accent: 'var(--mpt-green)' },
      { title: '一键补全', pts: ['全量已播缺集统计（E1~最新已播 − Emby 在库，不截断），按剧搜 MP 与 TTD（整剧搜 + 缺口段补搜，绝不逐集搜），各出一个集合覆盖最优方案。', '一部剧一行：选 MP 方案、TTD 方案或跳过整剧；覆盖相同比质量，质量相同 TTD 免费优先、要积分 MP 优先，推荐方案高亮。', '年份/季数不确定资源保留并打“年份待判断/季数待判断”药丸，由你判断；执行前明示总大小总积分，付费 fresh 复核、单项上限默认 **10 分**（以当前配置为准）。', '首次订阅自动补全（默认开）：联动后自动补本季全部已播缺集含最新集，匹配从严（年份/季号/集数明确、兼容 TMDB 英文/原名，合集大包哪怕只补 1 集单集成本超 **2GB/集**也拦截），免费 TTD → 扣积分 TTD（单次上限 **30 分**）→ MP 兜底均要求 ≥1080p、WEB-DL 及以上，补不上的自动进候选表。', '一键洗版（手动）：扫 Emby 全库已有资源，候选优先级明确更高才进候选，宽松度同手动补全，扣积分资源进候选并标明积分、同优先级选免费/低积分；执行前按最新规则重检，原选渠道被剔空时自动降级跳过，不擅自切付费渠道。', '执行失败只重采一次；**60 秒**内重复点不会重复收集。'], icon: 'mdi-playlist-check', accent: 'var(--mpt-blue)' },
      { title: '回写三层', pts: ['回写分三层兜底，双向：MP 下载入库与 TTD 转存入库都及时回写；电影与剧集同样遵循 A∧B 确认，必须整理进媒体库目录才算入库。', '第一层立即回写：事件监视每 **15 秒**查新转存，整理监视每 **30 秒**扫增量（A 侧逐订阅兜底每 **2 分钟**），确认入库后回写 MP 账本与订阅优先级；MP 整理入库事件立即记账本，选片现查 MP 已有画质防重复扣积分。', '第二层 **1 小时**间隔回写：每小时兜底扫一轮，补上第一层漏掉的。', '第三层 **24 小时**对账：每天深查一次，把账本、Emby、TTD 三边对齐，并补一轮回写。', '以成功入库为准：下载/转存完成不算，必须整理进媒体库目录才算入库。'], icon: 'mdi-history', accent: 'var(--mpt-green)' },
      { title: '白名单单向同步', pts: ['白名单由 MP 订阅单向同步给 TTD：新增/删除 MP 订阅时立即异步触发同步，回写轮询每 **1 小时**兜底；同剧多季只删一季时保留共享 TTD 订阅与未删季账本。', '电影与剧集按类型 + TMDB 分键隔离，避免同 TMDB 编号互相覆盖；MP 订阅完成后仍保留洗版窗口，不立即移出白名单。', 'TTD 里手动加的、MP 里没有的，下次同步自动删除——MP 是唯一事实来源；想加白名单，在 MP 里加订阅即可。'], icon: 'mdi-format-list-checks', accent: 'var(--mpt-purple)' },
      { title: '状态同步与未联动', pts: ['在 MP 订阅里改状态（R 进行中 / S 已暂停 / P 待定）会自动同步到 TTD，不用两边各改一次。', '全部状态与全部类型（电视剧/电影）都在 TTD 建启用态，一样做主动搜索和监控，不会因为停了就漏掉。', '停用/暂停的订阅也回写、也参与补齐——暂停只是不追新集，已有的缺集照样补。'], icon: 'mdi-sync', accent: 'var(--mpt-blue)' },
      { title: 'Re0 监控解锁', pts: ['ttd-toolbox（MP-TTD联动工具箱）每 **5 分钟**拉取 Re0 频道新帖，gate（解锁门控）按固定顺序判断：', '① 拉新帖提取链接 → ② 认剧（未订阅不认，P/R/S 都认）→ ③ 查积分是否免费。', '④ 免费/0 分直接转存（不看状态/已有/下载转存中，同链接也转）。', '⑤ 付费仅没资源+没下载+没转存中+最先到才解锁（P 不付费），绝不为洗版花积分。', '⑥ 付费上限（单条/每日/积压）→ ⑦ 转存记账整理。单条阈值跟随 TTD 设置「REO 频道积分阈值」（TTD 设置项原名），每日与订阅共享上限（默认 **100 分**，以当前配置为准），超了当天不再解锁。', '页面上显示的阈值是快照生成时从 TTD 读的，带 **5 分钟**缓存，可能滞后；真正解锁判断以 TTD 侧实时值为准。'], icon: 'mdi-radar', accent: 'var(--mpt-gold)' },
      { title: '积分红线', pts: ['单集上限默认 **10 分**（以当前配置为准），超过上限的资源直接跳过不解锁。', '每日上限默认 **100 分**、以当前配置为准（订阅 + Re0 监控共享），当天花满上限就停用全部订阅并 TG 通知，次日自动恢复。', '主动订阅花积分前先判值不值：TTD 的资源必须严格好于 MP 已有那集才值得花，同等或更差的不花；Re0 免费/0 分直接转存，付费只在确实缺集时解锁、绝不为洗版花积分。', '今日剩余额度在状态区可见；余额和今日花费在 TTD 工具箱里看。'], icon: 'mdi-coins', accent: 'var(--mpt-gold)' },
      { title: '删除≠失败', pts: ['115/分享整理显示“已删除”多数是已入库成功：文件整理进媒体库后，115 网盘里的源文件被清理掉，系统记为“已删除”，其实是成功。', '只有库里已有更好版本、洗版被刷下来的才是真删除，理由会显示在记录卡上（比如“保留现有版本，删除新文件：动态范围优先级(HDR10>SDR)”）。', '看到“已删除”先看理由，别当成失败。'], icon: 'mdi-check-circle-outline', accent: 'var(--mpt-green)' },
      { title: '来源两级显示', pts: ['来源拆两级显示：大类 / 具体来源。', '大类只有三种：115频道监控、主动订阅、MP-PT。', '具体来源：主动订阅取括号里的站点（Re0 / 观影 / SeedHub），115 频道监控取频道名，MP-PT 取 PT 站名；取不到时具体来源为空。', '来源颜色定稿：Re0 金色、主动订阅蓝色，其余暗色；115/分享整理为最终状态，悬停显示最初来源。'], icon: 'mdi-tag', accent: 'var(--mpt-purple)' },
      { title: '自动扫库', pts: ['开关在快捷配置（默认开）：全库纳入（含情色）**每月一轮**，完整扫完后下一次 = 完成 +**30 天**，首次开启即开始首轮。', '静默时才推进（让路规则见下条「静默让路」）：分批扫（每批 **10 部**、批间休息 **15 秒**），断点持久化、重启后续扫不从头。', '智能优先序：失败重扫 → 新入库插队小扫/最近入库 → 在追剧集 → 现有画质低 → 其余；已判定最优本轮跳过，下一月轮再看；同剧多库只扫一次。', '洗版执行失败下一静默批次重扫，不等月轮；新入库静默时插队小扫，只扫新增。', '自动扫只产候选进同一候选表，不自动执行、不花积分，执行仍由你确认；本轮完成在页面提示汇总（扫了多少、可洗多少、积分与大小双口径、失败重扫数），不推 TG。', '洗版排除：快捷配置逐类开关（ISO、原盘、情色、洗版保护、无信息 STRM；ISO/原盘/情色/洗版保护默认排除）；排除资源（含整部 ISO/原盘/无信息 STRM）仍保留在候选表并打标签，默认跳过不执行，点「全部候选」可切绿色「全部可洗版」隐藏排除项，手动改选 MP/TTD 后才参与。候选行或详情页点「洗版保护」药丸即归入洗版保护类（同剧多季一并），再点取消。'], icon: 'mdi-auto-fix', accent: 'var(--mpt-green)' },
      { title: '静默让路', pts: ['自动扫库优先级最低：MP 主程序资源订阅与老板手动作业优先，忙时让路暂停、断点保留，静默后自动续扫，不从头、不影响主程序订阅。', 'MP 主程序重作业让路：订阅搜索补全、新增订阅搜索、搜索队列、RSS 订阅刷新、下载文件整理、同步媒体服务器、订阅元数据更新、订阅刷新/关注、站点数据刷新、数据库备份、数据表清理、订阅助手巡检（下载检查/通用巡检/元数据检查/洗版检查/自动纠错）、刷流、自动备份——调度器里正在运行就让路。', 'MP 手动作业让路：手动搜索资源、手动整理入库、批量重命名/刮削改名，按搜索/整理/重命名进度信号探测。', '下载转存让路：qB 有下载中种子（每 **60 秒**复查，批内也覆盖）；TTD 近 **5 分钟**有整理记录视为转存整理中（频道监控内部队列无接口，以整理记录新近程度近似）。', 'Emby 让路：扫库任务运行中、有人播放中（不分直放/转码）。', '本插件手动作业让路：手动一键洗版扫描、洗版执行、一键补全收集/执行、首次订阅自动补全、回写确认。', '轻量作业不让路：骰子、站点签到、壁纸/推荐缓存、CookieCloud 同步、插件市场、更新检查、内存回收等高频小作业不挡扫库，否则扫库长期停摆。', '防停扫：同一外部让路原因连续超上限放行推进并记日志（进度信号 **30 分钟**、其余 **3 小时**），只放行扫库、不打断对方作业；某一路探测失败只跳过该路、不误判忙。MP AI 智能体、工作流、单条手动刮削无可靠信号，未纳入让路。'], icon: 'mdi-volume-off', accent: 'var(--mpt-green)' },
      { title: '缺集判定口径', pts: ['缺集以 Emby 追更库为准，不以磁盘文件为准：文件已整理入库、但 Emby 还没登记上，仍算缺集（比如斗破 E208，文件在库里、Emby 没登记，候选表照样列它）。', 'Emby 重复条目按 TMDB 并集：只要 Emby 库里确实有，就不算缺集。', 'Emby 账本逐集记录在库状态（一行一集），是缺集判定的依据；Emby 查不到时回退到订阅范围口径。', '电影只看整部是否入库（“已入库 / 未入库”），不按集算；电视剧按集算。'], icon: 'mdi-database-search', accent: 'var(--mpt-pink)' }
    ];
    const richSpans = (text, accent) => {
      const out = [];
      text.split('**').forEach((seg, i) => {
        if (!seg) return
        if (i % 2 === 1) {
          out.push(createElementVNode('span', { style: { 'font-weight': '700', color: accent } }, seg));
        } else {
          out.push(createTextVNode(seg));
        }
      });
      return out
    };
    const flowDiagrams = [
      { title: '电影添加流程', sub: '含时间间隔', desc: '从播放器添加电影的完整链路', icon: 'mdi-movie', accent: 'var(--mpt-purple)', steps: [
        { t: '播放器添加电影', d: '你在播放器里点添加，生成一条电影订阅。MP 是唯一的事实来源。', time: '⏱ **立即** · 你点添加就生成', tag: '播放器' },
        { t: 'MP → TTD 白名单同步', d: '订阅单向同步给 TTD 白名单（电影/剧集分键隔离）。新增/删除订阅立即异步同步，MP 订阅完成后保留洗版窗口不立刻移出。', time: '⏱ 新增/删除**立即**同步 · 回写轮询每 **1 小时**顺带更新', tag: 'MP → TTD' },
        { t: '新订阅触发主动搜索', d: '新订阅添加时，TTD 主动搜一次这部电影。另两种触发：手动补搜、每周定时缺集搜索（每 **10080 分钟**）。', time: '⏱ 新订阅**立即**触发 · 每周定时 **10080 分钟**（7 天）', tag: 'TTD' },
        { t: '找资源、选片', d: '来源分两级，大类只有三种：115频道监控（免费）· 主动订阅：Re0（花积分）· 观影 · SeedHub · MP-PT。打分：片源 → 动态范围 → 分辨率 → 高码 → 单集平均大小。电影整部算，不按集。', time: '⏱ 随搜索同步进行 · 无额外等待', tag: 'TTD' },
        { t: '转存 / 下载', d: '115：白名单命中整包照转，先拿下来，洗版留到整理侧。MP-PT：MP 下载。Re0：免费/0 分直接转存；付费仅确实缺集才解锁，单条上限跟随 TTD 设置「REO 频道积分阈值」（TTD 设置项原名）。TTD 先拿到时 **2 分钟内**回写 MP，MP 看到已有且够好就不下载，不够好才用 PT 洗版替换；**2 分钟**窗口内 MP 已开始下载的可能撞上。', time: '⏱ 115 转存几分钟 · MP-PT 下载看种子速度', tag: 'TTD' },
        { t: '整理入库', d: '资源整理进媒体库目录，才算入库。下载 / 转存完成不算。', time: '⏱ 转存/下载完成后**立即**整理', tag: '整理' },
        { t: '双向回写', d: 'TTD 整理入库（电影同需 A∧B 确认）→ 回写 MP 优先级，MP 资源不优于已入库的不下载、优于才洗版。MP 入库 → 记账本，选片现查已有画质防重复扣积分。', time: '⏱ 事件监视每 **15 秒** · 整理监视每 **30 秒**（A 侧兜底 **2 分钟**）· **1 小时**轮询 · **24 小时**对账', tag: '回写' },
        { t: 'Emby 扫库、上架、通知', d: 'Emby 扫到新文件，电影上架；你收到“已入库”通知。', time: '⏱ 看 Emby 扫库设置；入库事件会触发 Emby 刷新', tag: 'Emby' }
      ] },
      { title: '电视剧添加流程', sub: '含时间间隔', desc: '以 100 多集、现更新到 80 集为例，从播放器添加订阅的完整链路', icon: 'mdi-television', accent: 'var(--mpt-pink)', steps: [
        { t: '播放器添加订阅', d: '你在播放器里点添加，生成一条电视剧订阅。MP 是唯一的事实来源。', time: '⏱ **立即**', tag: '播放器' },
        { t: '定起始集：MP 端按规则来，TTD 端不受限制', d: 'MP 端：start_episode = 最新已播 − **3**。现播到 80 集，联动从 **77 集**开始追（77–80 集是这次要拿的）。TTD 端：**不受 start_episode 限制**。TTD 可以拿 77 集之前的集（比如 1–76 集），不被这个起始集约束。· 想补 1–76 集，TTD 可以拿，或者用一键补全手动选。', time: '⏱ 订阅创建时立即确定', tag: '关键' },
        { t: 'MP → TTD 白名单同步', d: '订阅单向同步给 TTD 白名单（电影/剧集分键隔离；多季删单季保留共享订阅）。MP 是唯一事实来源。', time: '⏱ 新增/删除**立即**同步 · 回写轮询每 **1 小时**顺带更新', tag: 'MP → TTD' },
        { t: '新订阅触发主动搜索 · 逐集找', d: '新订阅添加时，TTD 主动搜 77–80 集（以及 Emby 里缺的集）。另两种触发：手动补搜、每周定时缺集搜索（每 **10080 分钟**）。来源分两级，大类只有三种：115频道监控（免费）· 主动订阅（Re0 / 观影 / SeedHub）· MP-PT。', time: '⏱ 新订阅**立即**触发 · 每周定时 **10080 分钟**（7 天）', tag: 'TTD' },
        { t: '逐集选片', d: '每集单独按 pri_order 打分：片源 → 动态范围 → 分辨率 → 高码 → 单集平均大小。Re0 免费/0 分直接转存；付费仅某集确实缺才解锁，单条上限跟随 TTD 设置「REO 频道积分阈值」（TTD 设置项原名）。', time: '⏱ 现状：逐集顺序调 TTD，**20 集约 8 分钟**，80 集全缺要**半小时以上** · 优化：先搜包再补单集', tag: 'TTD' },
        { t: '逐集转存 / 下载、逐集整理入库', d: '每集独立；115 整包照转；MP-PT 下载；TTD 先拿到某集时 **2 分钟内**回写 MP，MP 看到已有且够好就不下载，不够好才用 PT 洗版替换。', time: '⏱ 115 转存几分钟 · MP-PT 下载看种子速度', tag: 'TTD' },
        { t: '逐集双向回写', d: 'TTD 入库 → 回写 MP 优先级，MP 资源不优于 TTD 已入库的不下载、优于才洗版。MP 入库 → 记账本，选片现查已有画质防主动订阅重复扣积分。', time: '⏱ 事件监视每 **15 秒** · 整理监视每 **30 秒**（A 侧兜底 **2 分钟**）· **1 小时**轮询 · **24 小时**对账', tag: '回写' },
        { t: '持续追更', d: '81、82、83 集播出即推；每周 **10080 分钟**扫一次漏集；缺的集进一键补全候选表。', time: '⏱ 新集播出即推 · 每周 **10080 分钟**扫漏集', tag: '追更' },
        { t: 'Emby 扫库、上架、通知', d: 'Emby 扫到新文件，剧集上架；缺集判定以 Emby 为准。', time: '⏱ 看 Emby 扫库设置；入库事件会触发 Emby 刷新', tag: 'Emby' }
      ] }
    ];
    // 2.4.45 新增四张流程图（用户 2026-12-12 确认图片后入页面）：排在电影/电视剧
    // 两图下面，每行两个并列等高——第一行（矮）首次订阅自动补全｜一键洗版，
    // 第二行（高）日常追更与回写｜一键补全。双/多渠道步骤用 cols 一行并列子框
    // （MP 紫 #c084fc、TTD 蓝 #38bdf8，沿用渠道色），共同口径放 note 一行。
    const extraFlowDiagrams = [
      { title: '首次订阅自动补全', sub: '添加即补 · 匹配从严', desc: '不用等确认，补不上自动进候选表', icon: 'mdi-playlist-plus', accent: 'var(--mpt-blue)', steps: [
        { t: '订阅添加触发', d: 'SubscribeAdded 联动建 TTD 订阅后，只补本季已播缺集含最新集，未播不补；电影未入库同理。', time: '⏱ 添加当时自动跑', tag: '触发' },
        { t: '执行前三查去重', d: '账本已得、Emby 在库、在途下载/转存任一命中跳过；MP 起始集在下的不重复拿。', time: '⏱ 执行前逐集核对', tag: '去重' },
        { t: '匹配从严', d: '年份（含片名自带年份容差）、季号（屏蔽 DTS5.1 等音轨误判）、集数范围三项明确匹配，标题兼容 TMDB 英文/原名，疑似假包过滤；任一不确定进候选表。', time: '⏱ 不确定的绝不自动拿', tag: '从严' },
        { t: '三档选源', d: '', colsArrow: true, cols: [
          { label: '① 免费 TTD', text: '**≥1080p**、WEB-DL 及以上。', color: '#38bdf8' },
          { label: '② 扣积分 TTD', text: '同底线。', color: '#fbbf24' },
          { label: '③ MP 兜底', text: '同底线，前两档没有才用。', color: '#c084fc' }
        ], note: '免费 1080p 与付费 2160p 并存选免费。', time: '⏱ 先补齐，洗版后升级', tag: '选源' },
        { t: '积分护栏与分批执行', d: '单项默认 **10 分**、单次自动补全总计 **30 分**、每日默认 **100 分**（以当前配置为准）；合集大包哪怕只补 1 集，单集成本超 **2GB/集**同样跳过；转存分批核对入库。', time: '⏱ 超限进候选表', tag: '护栏' },
        { t: '补不上进候选表', d: '未补上缺集自动进候选表双方案，不用手动收集；失败分类记录，只重采一次。开关默认开。', time: '⏱ 结果记日志与记录', tag: '衔接' }
      ] },
      { title: '一键洗版流程', sub: '手动 + 自动扫库 · 扫全库', desc: '补全看缺不缺，洗版看优先级是不是更高', icon: 'mdi-swap-horizontal-bold', accent: 'var(--mpt-purple)', steps: [
        { t: '触发：手动 / 自动扫库', d: '扫描 Emby 追更实例全部媒体库（含情色，候选全部列表显示、默认跳过、筛选可见），同剧多库只扫一次。', cols: [
          { label: '手动一键洗版', text: '点一次扫全库，分批、进度可见、可取消。', color: '#c084fc' },
          { label: '自动扫库（默认开）', text: '**每月一轮**，静默时分批推进、断点续扫；新入库插队小扫、失败下一静默批次重扫。', color: '#34d399' }
        ], note: '每批 **10 部**、批间休息 **15 秒**；老板手动作业优先，自动扫让路暂停。', time: '⏱ 自动轮完成 +**30 天**下一轮，首次开启即首轮', tag: '扫描' },
        { t: '读现有质量', d: '逐部/逐集从 Emby 文件信息读分辨率、编码、大小、动态范围；读不到不臆测。', time: '⏱ 以库里实际文件为准', tag: '现有' },
        { t: '双渠道搜资源', d: '', cols: [
          { label: 'MP 渠道', text: '每部 **1 搜**；无订阅的用 TMDB ID / 剧名搜。', color: '#c084fc' },
          { label: 'TTD 渠道', text: '整剧/缺口段搜；无订阅的用 TMDB ID / 剧名搜。', color: '#38bdf8' }
        ], note: '宽松度同手动补全，不确定打药丸保留。', time: '⏱ 每部 MP **1 搜** + TTD 整剧/缺口段搜', tag: '双渠道' },
        { t: '比优先级找升级', d: '完全按 MP 优先级规则组 pri_order 比，候选明确高于现有才进候选；同画质只差体积须大 **30%** 以上。智能优先序：失败重扫 → 新入库/最近入库 → 在追 → 现有画质低 → 其余。', time: '⏱ 已判定最优本轮跳过，下一月轮再看', tag: '判定' },
        { t: '用户确认执行', d: '自动扫只产候选进同一候选表，点「全部候选」可切绿色「全部可洗版」隐藏排除项；扣积分 TTD 标明积分、同优先级选免费/低积分；执行前按最新规则复检，原选渠道被剔空时自动降级跳过，不擅自切付费渠道。', time: '⏱ 执行仍由你确认', tag: '确认' },
        { t: '替换并记录', d: '', cols: [
          { label: 'MP 下载', text: '下载后整理替换。', color: '#c084fc' },
          { label: 'TTD 转存', text: '转存后整理替换。', color: '#38bdf8' }
        ], note: '记录已洗版/洗版入库带原因；无订阅不新建订阅，只替换文件更新记录。执行失败下一静默批次自动重扫；自动轮完成在页面提示汇总，不推 TG。', time: '⏱ 失败不等月轮', tag: '执行' }
      ] },
      { title: '日常追更与回写', sub: '双渠道盯 · 自动升级', desc: '新集播出到入库回写的日常链路', icon: 'mdi-sync', accent: 'var(--mpt-green)', steps: [
        { t: '新集播出', d: '新集一播出就进入追更范围，缺集判定以 Emby 在库为准。', time: '⏱ 播出即盯', tag: '追更' },
        { t: 'MP / TTD 双渠道盯', d: '', cols: [
          { label: 'MP-PT 渠道', text: 'MP-PT 找资源。', color: '#c084fc' },
          { label: 'TTD 网盘渠道', text: '115 频道监控推、主动搜索拉。', color: '#38bdf8' }
        ], note: '双渠道并行找资源。', time: '⏱ 推负责实时，拉负责补缺', tag: '双渠道' },
        { t: '选片打分', d: '片源 → 动态范围 → 分辨率 → 高码 → 单集大小，同档免费优先。', time: '⏱ 与 PT 种子同一标尺', tag: '选片' },
        { t: '守卫校验', d: '季数、集数、年份对不上不下；已得不重复，只缺才解锁。', time: '⏱ 单项上限默认 **10 分**（以当前配置为准）、每日上限默认 **100 分**（以当前配置为准）', tag: '守卫' },
        { t: '提交下载 / 转存', d: '', cols: [
          { label: 'MP 下载', text: '提交下载。', color: '#c084fc' },
          { label: 'TTD 转存', text: '提交转存。', color: '#38bdf8' }
        ], note: '下载中事件同步状态。', time: '⏱ 状态按阶段显示', tag: '提交' },
        { t: '整理入库', d: '整理进媒体库目录才算已入库；整理失败单独标记。', time: '⏱ 下载完成不算入库', tag: '入库' },
        { t: '回写账本与 MP', d: '回写账本与 MP 优先级，Emby 确认在库后才算数。', time: '⏱ 立即回写 + 轮询兜底', tag: '回写' },
        { t: '洗版窗口自动升级', d: '窗口内比质量自动升级，已洗版写明原因；日常自动洗版不花积分。', time: '⏱ 更好才换，持平不换', tag: '洗版' }
      ] },
      { title: '一键补全流程', sub: '手动触发 · 双方案', desc: '全量缺集统计 → 双渠道搜 → 双方案 → 确认执行', icon: 'mdi-playlist-check', accent: 'var(--mpt-blue)', steps: [
        { t: '全量缺集统计', d: 'E1~最新已播 − Emby 在库，不截断；炼气十万年缺 **398 集**也全量算。', time: '⏱ 点一键补全、二次确认后开始', tag: '缺集' },
        { t: 'MP / TTD 分别按剧搜', d: '', cols: [
          { label: 'MP 渠道', text: '每剧搜 **1 次**。', color: '#c084fc' },
          { label: 'TTD 渠道', text: '整剧搜 **1 次** + 缺口段补搜（每剧上限约 **10 次**），绝不逐集搜。', color: '#38bdf8' }
        ], time: '⏱ 只读收集，暂不下载、不扣分', tag: '双渠道' },
        { t: '资源-缺集匹配', d: '每资源算覆盖缺集数、质量分（pri_order→片源→动态范围→分辨率→高码→单集大小）与积分成本；年份/季数不确定保留打药丸。', time: '⏱ 随搜索同步分析', tag: '匹配' },
        { t: '双方案优选', d: '', cols: [
          { label: 'MP 方案', text: '集合覆盖最优方案。', color: '#c084fc' },
          { label: 'TTD 方案', text: '集合覆盖最优方案。', color: '#38bdf8' }
        ], note: 'MP 与 TTD 各出一个：覆盖最多 → 质量档位一致 → 总积分最少 → 总大小最小。', time: '⏱ 方案含资源清单、覆盖/未覆盖、总积分、总大小', tag: '方案' },
        { t: '用户逐剧确认', d: '', cols: [
          { label: '选 MP 方案', text: '按 MP 方案执行。', color: '#c084fc' },
          { label: '选 TTD 方案', text: '按 TTD 方案执行。', color: '#38bdf8' },
          { label: '跳过整剧', text: '本剧不补。', color: '#94a3b8' }
        ], note: '一部剧一行，共 N 集徽标悬浮看缺集清单，推荐方案高亮。', time: '⏱ 覆盖相同比质量；质量相同 TTD 免费优先、要积分 MP 优先', tag: '确认' },
        { t: '执行补全', d: '', cols: [
          { label: 'MP 下载', text: '按方案逐个下载。', color: '#c084fc' },
          { label: 'TTD 转存', text: '按方案逐个转存。', color: '#38bdf8' }
        ], note: '去重、付费 fresh 复核、单项上限默认 **10 分**（以当前配置为准）、每日上限不变；失败只重采一次。', time: '⏱ 执行前明示总大小总积分', tag: '执行' }
      ] }
    ];
    // 联动规则条数（2.4.45 用户定图片计入）：文字规则 + 流程图（电影/电视剧 2 张
    // + 新增 4 张）。2.4.48 新增自动扫库文字条目：15 + 6 = 21 条。
    // 后端 JSON 备份 render 同步同一口径（len(rule_items) + 6）。
    const ruleTotal = ruleItems.length + flowDiagrams.length + extraFlowDiagrams.length;
    // 备份里 flowCard / flowStepCard / flowGridAligned 定义在 render 函数内；
    // 此处移到 setup 内，用 h()/createElementVNode 实现，经 VNodes 组件在模板里渲染。
    const flowPalette = [
      { bg: 'rgba(167,139,250,0.12)', border: 'rgba(167,139,250,0.45)', solid: '#a78bfa' },
      { bg: 'rgba(251,191,36,0.10)', border: 'rgba(251,191,36,0.45)', solid: '#fbbf24' },
      { bg: 'rgba(96,165,250,0.12)', border: 'rgba(96,165,250,0.45)', solid: '#60a5fa' },
      { bg: 'rgba(244,114,182,0.12)', border: 'rgba(244,114,182,0.45)', solid: '#f472b6' }
    ];
    function flowStepCard(s, i) {
      const c = flowPalette[i % 4];
      const kids = [
        createElementVNode('div', { style: { display: 'flex', 'align-items': 'center', 'justify-content': 'space-between' } }, [
          createElementVNode('div', { style: { display: 'flex', 'align-items': 'center', 'min-width': '0' } }, [
            createElementVNode('span', { style: { width: '24px', height: '24px', 'border-radius': '50%', background: c.solid, color: '#1c1c1e', 'font-size': '13px', 'font-weight': '700', display: 'flex', 'align-items': 'center', 'justify-content': 'center', 'flex-shrink': '0', 'margin-right': '8px' } }, String(i + 1)),
            createElementVNode('span', { style: { 'font-size': '15px', 'font-weight': '700', color: 'var(--mpt-text-1)' } }, s.t)
          ]),
          createElementVNode('span', { style: { 'font-size': '12px', color: c.solid, border: '1px solid ' + c.solid, 'border-radius': '999px', padding: '2px 8px', 'flex-shrink': '0', 'margin-left': '8px' } }, s.tag)
        ])
      ];
      if (s.d) kids.push(createElementVNode('div', { style: { 'font-size': '13px', color: 'var(--mpt-text-2)', 'line-height': '1.65', 'margin-top': '6px' } }, richSpans(s.d, c.solid)));
      // 双/多渠道并列子框（2.4.45）：一行排开等宽，框间可选优先箭头（三档选源）。
      if (s.cols && s.cols.length) {
        const boxes = [];
        s.cols.forEach((col, ci) => {
          if (ci > 0 && s.colsArrow) boxes.push(createElementVNode('div', { style: { 'align-self': 'center', color: 'var(--mpt-text-4)', 'font-size': '14px', 'flex-shrink': '0' } }, '→'));
          boxes.push(createElementVNode('div', { style: { flex: '1', 'min-width': '0', background: 'var(--mpt-w-0045)', border: '1px solid ' + col.color, 'border-radius': '10px', padding: '10px 12px' } }, [
            createElementVNode('div', { style: { 'font-size': '13px', 'font-weight': '700', color: col.color } }, col.label),
            createElementVNode('div', { style: { 'font-size': '13px', color: 'var(--mpt-text-2)', 'line-height': '1.65', 'margin-top': '4px' } }, richSpans(col.text, col.color))
          ]));
        });
        kids.push(createElementVNode('div', { style: { display: 'flex', gap: '10px', 'margin-top': '8px', 'align-items': 'stretch' } }, boxes));
      }
      if (s.note) kids.push(createElementVNode('div', { style: { 'font-size': '13px', color: 'var(--mpt-text-2)', 'line-height': '1.65', 'margin-top': '8px' } }, richSpans(s.note, c.solid)));
      kids.push(createElementVNode('div', { style: { 'font-size': '12px', color: c.solid, 'line-height': '1.6', 'margin-top': '4px' } }, richSpans(s.time, c.solid)));
      return createElementVNode('div', { style: { background: c.bg, border: '1px solid ' + c.border, 'border-radius': '12px', padding: '12px 14px', flex: '1' } }, kids)
    }
    function flowCard(f) {
      const kids = [
        createElementVNode('div', { style: { 'font-size': '16px', 'font-weight': '700', color: 'var(--mpt-text-1)' } }, f.title + ' · ' + f.sub),
        createElementVNode('div', { style: { 'font-size': '13px', color: 'var(--mpt-text-2)', 'margin-top': '2px', 'margin-bottom': '12px' } }, f.desc)
      ];
      f.steps.forEach((s, i) => {
        kids.push(flowStepCard(s, i));
        if (i < f.steps.length - 1) kids.push(createElementVNode('div', { style: { 'text-align': 'center', color: 'var(--mpt-text-4)', 'font-size': '14px', 'line-height': '1.6' } }, '↓'));
      });
      // 步骤卡片复用 flowStepCard（外层多一个 flex:1，在块级上下堆叠布局中无视觉差异，用户 2.4.15 已确认视觉）。
      // 2.4.45：内层卡片改纵向 flex，并列等高时多余高度由步骤框均分（与确认图一致）；
      // 窄屏上下堆叠时卡片高度随内容，flex 分布无视觉差异。
      return h(resolveComponent('v-col'), { key: f.title, class: 'd-flex', cols: '12', md: '6', style: { 'box-sizing': 'border-box' } }, {
        default: () => [
          createElementVNode('div', { class: 'pa-4 rounded-lg', style: { height: '100%', width: '100%', 'box-sizing': 'border-box', display: 'flex', 'flex-direction': 'column', background: 'var(--mpt-w-0025)', border: '1px solid var(--mpt-w-007)' } }, kids)
        ]
      })
    }
    // 桌面端左右对齐版流程图（v2.3.13）：电影/电视剧第 i 步同行等高、箭头对齐；
    // 窄屏（<=960px）仍用 flowCard 上下堆叠（.flow-desk/.flow-mob 切换）。
    function flowGridAligned() {
      const maxSteps = Math.max.apply(null, flowDiagrams.map((f) => f.steps.length));
      const cells = [];
      flowDiagrams.forEach((f) => {
        cells.push(createElementVNode('div', { style: { 'padding-bottom': '12px' } }, [
          createElementVNode('div', { style: { 'font-size': '16px', 'font-weight': '700', color: 'var(--mpt-text-1)' } }, f.title + ' · ' + f.sub),
          createElementVNode('div', { style: { 'font-size': '13px', color: 'var(--mpt-text-2)', 'margin-top': '2px' } }, f.desc)
        ]));
      });
      for (let i = 0; i < maxSteps; i++) {
        flowDiagrams.forEach((f) => {
          const s = f.steps[i];
          if (!s) { cells.push(createElementVNode('div', null, null)); return }
          const hasNext = i < f.steps.length - 1;
          cells.push(createElementVNode('div', { style: { display: 'flex', 'flex-direction': 'column' } }, [
            flowStepCard(s, i),
            createElementVNode('div', { style: { 'text-align': 'center', color: 'var(--mpt-text-4)', 'font-size': '14px', 'line-height': '1.6', visibility: hasNext ? 'visible' : 'hidden' } }, '↓')
          ]));
        });
      }
      return createElementVNode('div', { class: 'pa-4 rounded-lg', style: { display: 'grid', 'grid-template-columns': '1fr 1fr', gap: '0 12px', background: 'var(--mpt-w-0025)', border: '1px solid var(--mpt-w-007)' } }, cells)
    }

    return {
      mptApi, apiProp, loading, snapshot, snapshotMissing, snapshotLoadFailed, pluginVersion,
      progressLoaded, notice, selectedSid, selectedShow,
      rulesOpen, onRulesToggle, gapfillConfirmPending, washConfirmPending, doCancelWashConfirm, gapfillCardRef, washCardRef, busy, candidatesExpanded, toggleCandidates,
      showNotice, showActionStart, pollSnapshotUntilFresh,
      quickCfg, qcSavingKey, qcProviders, saveQuickCfg, toggleProvider,
      doReconcile, doConfirmTransferred, doWash, doTestConnection, doGapfillCollect, doCancelGapfill, doRefreshSnapshot,
      goDetail, goOverview, onProtectChange,
      actRangeEps, actHaveEps, actMissEps, actPct, missSub,
      monEn, monTot, overdueN, unlN, orgToday, trToday, wbRounds, wbWritten, ptsVal,
      todaySpent, checkedIn, chkVal, chkIcon, chkSub,
      ttdLiveOk, embyOk, connVal, connIcon, connAccent,
      connSub, connSubHtml, connSubFull, hdrDotColor, genHhmm, genDateTime, snapshotWarn,
      runningProgress, runningProgresses, togglePause,
      bgTasks, bgStatus, bgLast, bgNext, runBgTask,
      ruleItems, richSpans, flowDiagrams, extraFlowDiagrams, ruleTotal, flowCard, flowGridAligned
    }
  }
});

const {createTextVNode:_createTextVNode,resolveComponent:_resolveComponent,withCtx:_withCtx,createVNode:_createVNode,createElementVNode:_createElementVNode,toDisplayString:_toDisplayString,openBlock:_openBlock,createElementBlock:_createElementBlock,createCommentVNode:_createCommentVNode,normalizeStyle:_normalizeStyle,Fragment:_Fragment,renderList:_renderList,createBlock:_createBlock,withModifiers:_withModifiers,createSlots:_createSlots,normalizeClass:_normalizeClass} = await importShared('vue');


const _hoisted_1 = { class: "mpttd-page" };
const _hoisted_2 = { class: "site-header" };
const _hoisted_3 = { class: "d-flex flex-wrap align-center ga-3" };
const _hoisted_4 = { class: "d-flex align-center justify-center rounded-lg site-logo" };
const _hoisted_5 = { class: "d-flex align-center ga-2" };
const _hoisted_6 = {
  key: 0,
  class: "version-badge"
};
const _hoisted_7 = { class: "d-flex flex-wrap align-center ga-2 mt-1" };
const _hoisted_8 = {
  key: 1,
  style: {"font-size":"12px","color":"var(--mpt-text-4)"}
};
const _hoisted_9 = {
  class: "d-flex flex-wrap align-center",
  style: {"gap":"8px"}
};
const _hoisted_10 = { class: "d-inline-flex" };
const _hoisted_11 = {
  key: 1,
  class: "d-inline-flex"
};
const _hoisted_12 = {
  key: 3,
  class: "d-inline-flex"
};
const _hoisted_13 = { class: "d-inline-flex" };
const _hoisted_14 = { class: "d-inline-flex" };
const _hoisted_15 = { class: "d-inline-flex" };
const _hoisted_16 = {
  key: 0,
  style: {"padding":"12px 20px 0"}
};
const _hoisted_17 = { class: "d-flex justify-space-between align-center mb-2" };
const _hoisted_18 = { class: "d-flex align-center ga-2" };
const _hoisted_19 = { class: "text-caption text-medium-emphasis mt-2" };
const _hoisted_20 = {
  key: 1,
  style: {"padding":"16px 20px 0"}
};
const _hoisted_21 = {
  key: 2,
  style: {"padding":"16px 20px"}
};
const _hoisted_22 = { class: "d-flex align-center ga-2 mt-3 px-3 py-2 rounded-lg last-status-row" };
const _hoisted_23 = {
  class: "text-body-2 text-medium-emphasis",
  style: {"line-height":"1.5"}
};
const _hoisted_24 = { class: "text-h6 font-weight-bold mb-2" };
const _hoisted_25 = { class: "text-body-2 text-medium-emphasis mb-4" };
const _hoisted_26 = {
  class: "qc-td-opts",
  style: {"padding":"0 6px"}
};
const _hoisted_27 = ["title", "tabindex", "onClick", "onKeydown"];
const _hoisted_28 = {
  class: "qc-td-opts",
  style: {"padding":"0 6px"}
};
const _hoisted_29 = {
  class: "qc-td-opts",
  style: {"padding":"0 6px"}
};
const _hoisted_30 = {
  class: "qc-td-opts",
  style: {"padding":"0 6px"}
};
const _hoisted_31 = {
  class: "qc-td-opts",
  style: {"padding":"0 6px"}
};
const _hoisted_32 = {
  class: "qc-td-opts",
  style: {"padding":"0 6px"}
};
const _hoisted_33 = ["title"];
const _hoisted_34 = {
  class: "qc-td-opts",
  style: {"padding":"0 6px"}
};
const _hoisted_35 = {
  class: "font-weight-medium text-no-wrap",
  style: {"width":"20%","padding":"0 6px 0 26px"}
};
const _hoisted_36 = {
  class: "text-center text-no-wrap text-medium-emphasis",
  style: {"width":"12%","padding":"0 6px"}
};
const _hoisted_37 = ["title"];
const _hoisted_38 = {
  class: "text-center text-no-wrap",
  style: {"width":"16%","padding":"0 6px"}
};
const _hoisted_39 = {
  class: "text-center text-no-wrap text-medium-emphasis",
  style: {"width":"16%","padding":"0 6px"}
};
const _hoisted_40 = {
  class: "text-center text-no-wrap",
  style: {"width":"24%","padding":"0 6px"}
};
const _hoisted_41 = {
  class: "fold-summary",
  style: {"font-size":"13.5px"}
};
const _hoisted_42 = { style: {"width":"100%","padding":"12px 14px","border-top":"1px solid var(--mpt-w-006)"} };
const _hoisted_43 = {
  class: "flow-desk",
  style: {"width":"100%"}
};
const _hoisted_44 = {
  class: "flow-mob",
  style: {"width":"100%"}
};
const _hoisted_45 = { class: "flow-desk" };
const _hoisted_46 = {
  class: "pa-4 rounded-lg",
  style: {"height":"100%","background":"var(--mpt-w-0025)","border":"1px solid var(--mpt-w-007)"}
};
const _hoisted_47 = { class: "d-flex align-center mb-2" };
const _hoisted_48 = { style: {"font-size":"15px","font-weight":"600","color":"var(--mpt-text-1b)","letter-spacing":"0.01em"} };
const _hoisted_49 = { style: {"flex":"1","min-width":"0","color":"var(--mpt-text-2)","font-size":"13.5px"} };

function _sfc_render(_ctx, _cache, $props, $setup, $data, $options) {
  const _component_v_icon = _resolveComponent("v-icon");
  const _component_v_btn = _resolveComponent("v-btn");
  const _component_v_tooltip = _resolveComponent("v-tooltip");
  const _component_v_progress_linear = _resolveComponent("v-progress-linear");
  const _component_v_card = _resolveComponent("v-card");
  const _component_v_alert = _resolveComponent("v-alert");
  const _component_KpiBox = _resolveComponent("KpiBox");
  const _component_v_col = _resolveComponent("v-col");
  const _component_v_row = _resolveComponent("v-row");
  const _component_StatusTile = _resolveComponent("StatusTile");
  const _component_v_card_text = _resolveComponent("v-card-text");
  const _component_v_progress_circular = _resolveComponent("v-progress-circular");
  const _component_ShowDetail = _resolveComponent("ShowDetail");
  const _component_GapfillCard = _resolveComponent("GapfillCard");
  const _component_WashCard = _resolveComponent("WashCard");
  const _component_PosterWall = _resolveComponent("PosterWall");
  const _component_RecordsCard = _resolveComponent("RecordsCard");
  const _component_v_card_title = _resolveComponent("v-card-title");
  const _component_v_table = _resolveComponent("v-table");
  const _component_v_spacer = _resolveComponent("v-spacer");
  const _component_v_chip = _resolveComponent("v-chip");
  const _component_VNodes = _resolveComponent("VNodes");
  const _component_LogCard = _resolveComponent("LogCard");

  return (_openBlock(), _createElementBlock("div", _hoisted_1, [
    _createVNode(_component_v_card, { class: "mb-4 plugin-card" }, {
      default: _withCtx(() => [
        _createElementVNode("div", _hoisted_2, [
          _createElementVNode("div", _hoisted_3, [
            _createElementVNode("div", _hoisted_4, [
              _createVNode(_component_v_icon, {
                size: "20",
                style: {"color":"var(--mpt-gold)"}
              }, {
                default: _withCtx(() => [...(_cache[13] || (_cache[13] = [
                  _createTextVNode("mdi-television-play", -1)
                ]))]),
                _: 1
              })
            ]),
            _createElementVNode("div", null, [
              _createElementVNode("div", _hoisted_5, [
                _cache[14] || (_cache[14] = _createElementVNode("span", { style: {"font-size":"17px","font-weight":"700","color":"var(--mpt-text-1)","letter-spacing":"0.01em"} }, "MP-TTD联动控制台", -1)),
                (_ctx.pluginVersion)
                  ? (_openBlock(), _createElementBlock("span", _hoisted_6, "v" + _toDisplayString(_ctx.pluginVersion), 1))
                  : _createCommentVNode("", true)
              ]),
              _createElementVNode("div", _hoisted_7, [
                _cache[15] || (_cache[15] = _createElementVNode("span", { style: {"font-size":"12px","color":"var(--mpt-text-3)"} }, "MpTtdLink 插件（MP-TTD联动）× ttd-toolbox（MP-TTD联动工具箱）", -1)),
                (_ctx.snapshot)
                  ? (_openBlock(), _createElementBlock("span", {
                      key: 0,
                      class: "hdr-badge",
                      style: _normalizeStyle({ color: _ctx.hdrDotColor })
                    }, [
                      _createElementVNode("span", {
                        class: "hdr-dot",
                        style: _normalizeStyle({ background: _ctx.hdrDotColor })
                      }, null, 4),
                      _createTextVNode(" " + _toDisplayString(_ctx.connVal), 1)
                    ], 4))
                  : _createCommentVNode("", true),
                (_ctx.snapshot)
                  ? (_openBlock(), _createElementBlock("span", _hoisted_8, "截至 " + _toDisplayString(_ctx.genDateTime), 1))
                  : _createCommentVNode("", true)
              ])
            ])
          ]),
          _createElementVNode("div", _hoisted_9, [
            _createElementVNode("span", _hoisted_10, [
              _createVNode(_component_v_btn, {
                size: "small",
                variant: "outlined",
                rounded: "lg",
                class: "text-no-wrap",
                "prepend-icon": "mdi-lan-connect",
                loading: _ctx.busy.test,
                onClick: _ctx.doTestConnection
              }, {
                default: _withCtx(() => [...(_cache[16] || (_cache[16] = [
                  _createTextVNode("测试连接", -1)
                ]))]),
                _: 1
              }, 8, ["loading", "onClick"]),
              _createVNode(_component_v_tooltip, {
                activator: "parent",
                text: "测一下到 MP、TTD、Emby、115 这些服务的连接通不通。"
              })
            ]),
            (_ctx.washConfirmPending)
              ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                  _createVNode(_component_v_btn, {
                    size: "small",
                    variant: "elevated",
                    color: "success",
                    rounded: "lg",
                    class: "text-no-wrap",
                    "prepend-icon": "mdi-auto-fix",
                    style: {"background":"#16a34a","color":"#fff","font-weight":"700"},
                    loading: _ctx.busy.wash,
                    onClick: _ctx.doWash
                  }, {
                    default: _withCtx(() => [...(_cache[17] || (_cache[17] = [
                      _createTextVNode("确认洗版", -1)
                    ]))]),
                    _: 1
                  }, 8, ["loading", "onClick"]),
                  _createVNode(_component_v_btn, {
                    size: "small",
                    variant: "outlined",
                    rounded: "lg",
                    class: "text-no-wrap",
                    onClick: _ctx.doCancelWashConfirm
                  }, {
                    default: _withCtx(() => [...(_cache[18] || (_cache[18] = [
                      _createTextVNode("取消", -1)
                    ]))]),
                    _: 1
                  }, 8, ["onClick"])
                ], 64))
              : (_openBlock(), _createElementBlock("span", _hoisted_11, [
                  _createVNode(_component_v_btn, {
                    size: "small",
                    variant: "outlined",
                    rounded: "lg",
                    class: "text-no-wrap",
                    "prepend-icon": "mdi-auto-fix",
                    loading: _ctx.busy.wash,
                    onClick: _ctx.doWash
                  }, {
                    default: _withCtx(() => [...(_cache[19] || (_cache[19] = [
                      _createTextVNode("一键洗版", -1)
                    ]))]),
                    _: 1
                  }, 8, ["loading", "onClick"]),
                  _createVNode(_component_v_tooltip, {
                    activator: "parent",
                    text: "扫描 Emby 全库已有资源，找出优先级明确更高的升级候选，逐剧确认后执行；扣积分资源会标明积分。"
                  })
                ])),
            (_ctx.gapfillConfirmPending)
              ? (_openBlock(), _createElementBlock(_Fragment, { key: 2 }, [
                  _createVNode(_component_v_btn, {
                    size: "small",
                    variant: "elevated",
                    color: "warning",
                    rounded: "lg",
                    class: "text-no-wrap",
                    "prepend-icon": "mdi-playlist-check",
                    loading: _ctx.busy.gapfill,
                    onClick: _ctx.doGapfillCollect
                  }, {
                    default: _withCtx(() => [...(_cache[20] || (_cache[20] = [
                      _createTextVNode("确认补全", -1)
                    ]))]),
                    _: 1
                  }, 8, ["loading", "onClick"]),
                  _createVNode(_component_v_btn, {
                    size: "small",
                    variant: "outlined",
                    rounded: "lg",
                    class: "text-no-wrap",
                    onClick: _ctx.doCancelGapfill
                  }, {
                    default: _withCtx(() => [...(_cache[21] || (_cache[21] = [
                      _createTextVNode("取消", -1)
                    ]))]),
                    _: 1
                  }, 8, ["onClick"])
                ], 64))
              : (_openBlock(), _createElementBlock("span", _hoisted_12, [
                  _createVNode(_component_v_btn, {
                    size: "small",
                    variant: "outlined",
                    rounded: "lg",
                    class: "text-no-wrap",
                    "prepend-icon": "mdi-playlist-plus",
                    loading: _ctx.busy.gapfill,
                    onClick: _ctx.doGapfillCollect
                  }, {
                    default: _withCtx(() => [...(_cache[22] || (_cache[22] = [
                      _createTextVNode("一键补全", -1)
                    ]))]),
                    _: 1
                  }, 8, ["loading", "onClick"]),
                  _createVNode(_component_v_tooltip, {
                    activator: "parent",
                    text: "统计全部已播缺集，按剧搜 MP 与 TTD 各出一个最优方案，逐剧二选一确认后执行。"
                  })
                ])),
            _createElementVNode("span", _hoisted_13, [
              _createVNode(_component_v_btn, {
                size: "small",
                variant: "outlined",
                rounded: "lg",
                class: "text-no-wrap",
                "prepend-icon": "mdi-scale-balance",
                loading: _ctx.busy.reconcile,
                onClick: _ctx.doReconcile
              }, {
                default: _withCtx(() => [...(_cache[23] || (_cache[23] = [
                  _createTextVNode("全量对账", -1)
                ]))]),
                _: 1
              }, 8, ["loading", "onClick"]),
              _createVNode(_component_v_tooltip, {
                activator: "parent",
                text: "补齐 MP 订阅与 TTD 的联动映射并回写一轮已入库记录；平时 24 小时自动跑一次，点这个手动立即跑一次。"
              })
            ]),
            _createElementVNode("span", _hoisted_14, [
              _createVNode(_component_v_btn, {
                size: "small",
                variant: "outlined",
                rounded: "lg",
                class: "text-no-wrap",
                "prepend-icon": "mdi-check-all",
                loading: _ctx.busy.confirm,
                onClick: _ctx.doConfirmTransferred
              }, {
                default: _withCtx(() => [...(_cache[24] || (_cache[24] = [
                  _createTextVNode("立即回写", -1)
                ]))]),
                _: 1
              }, 8, ["loading", "onClick"]),
              _createVNode(_component_v_tooltip, {
                activator: "parent",
                text: "双向回写已入库记录：MP 入库的告诉 TTD、TTD 入库的告诉 MP，避免重复下载/转存和主动订阅重复扣积分。"
              })
            ]),
            _createElementVNode("span", _hoisted_15, [
              _createVNode(_component_v_btn, {
                size: "small",
                variant: "outlined",
                rounded: "lg",
                class: "text-no-wrap",
                "prepend-icon": "mdi-refresh",
                loading: _ctx.busy.refresh,
                onClick: _ctx.doRefreshSnapshot
              }, {
                default: _withCtx(() => [...(_cache[25] || (_cache[25] = [
                  _createTextVNode("刷新快照", -1)
                ]))]),
                _: 1
              }, 8, ["loading", "onClick"]),
              _createVNode(_component_v_tooltip, {
                activator: "parent",
                text: "重新算一遍显示快照（约 10–30 秒），让数字、状态、记录更新到最新。"
              })
            ])
          ])
        ]),
        (_ctx.runningProgresses.length)
          ? (_openBlock(), _createElementBlock("div", _hoisted_16, [
              (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(_ctx.runningProgresses, (rp) => {
                return (_openBlock(), _createBlock(_component_v_card, {
                  key: '901-' + rp.action,
                  class: "mb-3 pa-3",
                  variant: "outlined"
                }, {
                  default: _withCtx(() => [
                    _createElementVNode("div", _hoisted_17, [
                      _createElementVNode("span", {
                        style: _normalizeStyle(`font-size: 13px; font-weight: 700; color: ${rp.paused ? 'var(--mpt-orange)' : 'var(--mpt-green)'}`)
                      }, _toDisplayString(rp.title), 5),
                      _createElementVNode("span", _hoisted_18, [
                        (['一键洗版', '自动扫库', '一键补全缺集'].includes(rp.action))
                          ? (_openBlock(), _createBlock(_component_v_btn, {
                              key: 0,
                              size: "small",
                              variant: "outlined",
                              rounded: "lg",
                              color: rp.paused ? 'success' : 'warning',
                              "prepend-icon": rp.paused ? 'mdi-play' : 'mdi-pause',
                              onClick: $event => (_ctx.togglePause(rp))
                            }, {
                              default: _withCtx(() => [
                                _createTextVNode(_toDisplayString(rp.paused ? '继续' : '暂停'), 1)
                              ]),
                              _: 2
                            }, 1032, ["color", "prepend-icon", "onClick"]))
                          : _createCommentVNode("", true),
                        _createElementVNode("span", {
                          style: _normalizeStyle(`font-size: 13px; font-weight: 600; font-variant-numeric: tabular-nums; color: ${rp.paused ? 'var(--mpt-orange)' : 'var(--mpt-green)'}`)
                        }, _toDisplayString(rp.total > 0 ? rp.current + '/' + rp.total + '（' + rp.pct + '%）' : '进行中'), 5)
                      ])
                    ]),
                    _createVNode(_component_v_progress_linear, {
                      "model-value": rp.pct,
                      indeterminate: rp.total <= 0,
                      color: rp.paused ? 'warning' : 'success',
                      height: "8",
                      rounded: "",
                      striped: ""
                    }, null, 8, ["model-value", "indeterminate", "color"]),
                    _createElementVNode("div", _hoisted_19, _toDisplayString(rp.msg), 1)
                  ]),
                  _: 2
                }, 1024))
              }), 128))
            ]))
          : _createCommentVNode("", true),
        (!_ctx.snapshot && _ctx.notice)
          ? (_openBlock(), _createElementBlock("div", _hoisted_20, [
              _createVNode(_component_v_alert, {
                type: _ctx.notice.state === 'running' ? 'info' : (_ctx.notice.state === 'warning' ? 'warning' : (_ctx.notice.ok ? 'success' : 'error')),
                variant: "elevated",
                density: "compact",
                closable: "",
                class: "mb-3",
                "onClick:close": _cache[0] || (_cache[0] = $event => (_ctx.notice = null))
              }, {
                default: _withCtx(() => [
                  _createTextVNode(_toDisplayString(_ctx.notice.text), 1)
                ]),
                _: 1
              }, 8, ["type"])
            ]))
          : _createCommentVNode("", true),
        (_ctx.snapshot && !_ctx.selectedSid)
          ? (_openBlock(), _createElementBlock("div", _hoisted_21, [
              (_ctx.notice)
                ? (_openBlock(), _createBlock(_component_v_alert, {
                    key: 0,
                    type: _ctx.notice.state === 'running' ? 'info' : (_ctx.notice.state === 'warning' ? 'warning' : (_ctx.notice.ok ? 'success' : 'error')),
                    variant: "elevated",
                    density: "compact",
                    closable: "",
                    class: "mb-3",
                    "onClick:close": _cache[1] || (_cache[1] = $event => (_ctx.notice = null))
                  }, _createSlots({
                    default: _withCtx(() => [
                      _createTextVNode(_toDisplayString(_ctx.notice.text), 1)
                    ]),
                    _: 2
                  }, [
                    (_ctx.notice.state === 'running')
                      ? {
                          name: "append",
                          fn: _withCtx(() => [
                            _createVNode(_component_v_btn, {
                              size: "small",
                              variant: "text",
                              "prepend-icon": _ctx.candidatesExpanded ? 'mdi-chevron-up' : 'mdi-chevron-down',
                              onClick: _withModifiers(_ctx.toggleCandidates, ["stop"])
                            }, {
                              default: _withCtx(() => [
                                _createTextVNode(_toDisplayString(_ctx.candidatesExpanded ? '收起查看' : '展开查看'), 1)
                              ]),
                              _: 1
                            }, 8, ["prepend-icon", "onClick"])
                          ]),
                          key: "0"
                        }
                      : undefined
                  ]), 1032, ["type"]))
                : _createCommentVNode("", true),
              _createVNode(_component_v_row, null, {
                default: _withCtx(() => [
                  _createVNode(_component_v_col, {
                    cols: "6",
                    sm: "6",
                    md: "3"
                  }, {
                    default: _withCtx(() => [
                      _createVNode(_component_KpiBox, {
                        label: "在追已播缺集（R 总体）",
                        value: `${_ctx.actMissEps} 集`,
                        sub: _ctx.missSub,
                        accent: _ctx.actMissEps ? 'rgb(var(--v-theme-warning))' : null,
                        "val-color": _ctx.actMissEps ? 'var(--mpt-gold)' : 'var(--mpt-green)'
                      }, null, 8, ["value", "sub", "accent", "val-color"])
                    ]),
                    _: 1
                  }),
                  _createVNode(_component_v_col, {
                    cols: "6",
                    sm: "6",
                    md: "3"
                  }, {
                    default: _withCtx(() => [
                      _createVNode(_component_KpiBox, {
                        label: "在追已播进度（R 总体）",
                        value: `${_ctx.actPct}%`,
                        sub: `在追已入库 ${_ctx.actHaveEps} / 已播 ${_ctx.actRangeEps} 集`,
                        pct: _ctx.actPct,
                        accent: _ctx.actPct >= 100 ? 'var(--mpt-green)' : 'rgb(var(--v-theme-primary))'
                      }, null, 8, ["value", "sub", "pct", "accent"])
                    ]),
                    _: 1
                  }),
                  _createVNode(_component_v_col, {
                    cols: "6",
                    sm: "6",
                    md: "3"
                  }, {
                    default: _withCtx(() => [
                      _createVNode(_component_KpiBox, {
                        label: "联动与监控（全部订阅）",
                        value: `${_ctx.monEn}/${_ctx.monTot} 监控`,
                        sub: `过期 ${_ctx.overdueN} 条 · 未联动 ${_ctx.unlN} 部`,
                        accent: _ctx.overdueN === 0 ? null : 'rgb(var(--v-theme-warning))'
                      }, null, 8, ["value", "sub", "accent"])
                    ]),
                    _: 1
                  }),
                  _createVNode(_component_v_col, {
                    cols: "6",
                    sm: "6",
                    md: "3"
                  }, {
                    default: _withCtx(() => [
                      _createVNode(_component_KpiBox, {
                        label: "今日动态（全部订阅）",
                        value: `今日整理 ${_ctx.orgToday} 集`,
                        sub: `今日转存 ${_ctx.trToday} 集 · 今日回写 ${_ctx.wbRounds} 轮（${_ctx.wbWritten} 集）`
                      }, null, 8, ["value", "sub"])
                    ]),
                    _: 1
                  })
                ]),
                _: 1
              }),
              _createVNode(_component_v_row, { class: "mt-2" }, {
                default: _withCtx(() => [
                  _createVNode(_component_v_col, {
                    cols: "6",
                    sm: "6",
                    md: "3"
                  }, {
                    default: _withCtx(() => [
                      _createVNode(_component_StatusTile, {
                        icon: "mdi-star-circle-outline",
                        label: "积分总数",
                        value: _ctx.ptsVal,
                        sub: `HDHive / Re0 余额 · 截至 ${_ctx.genDateTime}`,
                        "val-color": "var(--mpt-text-1)"
                      }, null, 8, ["value", "sub"])
                    ]),
                    _: 1
                  }),
                  _createVNode(_component_v_col, {
                    cols: "6",
                    sm: "6",
                    md: "3"
                  }, {
                    default: _withCtx(() => [
                      _createVNode(_component_StatusTile, {
                        icon: "mdi-fire",
                        label: "今日消耗积分",
                        value: `${_ctx.todaySpent} 分`,
                        sub: `日限 ${Number(_ctx.quickCfg.daily_points_cap) || 100} 分（TTD + 选片）`,
                        "val-color": _ctx.todaySpent >= (Number(_ctx.quickCfg.daily_points_cap) || 100) * 0.8 ? 'var(--mpt-orange)' : 'var(--mpt-text-1)'
                      }, null, 8, ["value", "sub", "val-color"])
                    ]),
                    _: 1
                  }),
                  _createVNode(_component_v_col, {
                    cols: "6",
                    sm: "6",
                    md: "3"
                  }, {
                    default: _withCtx(() => [
                      _createVNode(_component_StatusTile, {
                        icon: _ctx.chkIcon,
                        label: "今日赚取积分",
                        value: _ctx.chkVal,
                        sub: _ctx.chkSub,
                        accent: _ctx.checkedIn === true ? null : 'var(--mpt-gold)',
                        "val-color": _ctx.checkedIn === true ? 'var(--mpt-text-1)' : _ctx.checkedIn === false ? 'var(--mpt-gold)' : 'var(--mpt-text-3)'
                      }, null, 8, ["icon", "value", "sub", "accent", "val-color"])
                    ]),
                    _: 1
                  }),
                  _createVNode(_component_v_col, {
                    cols: "6",
                    sm: "6",
                    md: "3"
                  }, {
                    default: _withCtx(() => [
                      _createVNode(_component_StatusTile, {
                        icon: _ctx.connIcon,
                        label: "连接状态",
                        value: _ctx.connVal,
                        sub: _ctx.connSub,
                        "sub-html": _ctx.connSubHtml,
                        "sub-title": _ctx.connSubFull,
                        accent: (_ctx.ttdLiveOk && _ctx.embyOk) ? null : _ctx.connAccent,
                        "val-color": _ctx.connAccent
                      }, null, 8, ["icon", "value", "sub", "sub-html", "sub-title", "accent", "val-color"])
                    ]),
                    _: 1
                  })
                ]),
                _: 1
              }),
              (_ctx.snapshotWarn)
                ? (_openBlock(), _createBlock(_component_v_alert, {
                    key: 1,
                    type: _ctx.snapshot.partial || _ctx.snapshot.ok === true ? 'warning' : 'error',
                    variant: "tonal",
                    density: "compact",
                    class: "mt-2"
                  }, {
                    default: _withCtx(() => [
                      _createTextVNode(_toDisplayString(_ctx.snapshotWarn), 1)
                    ]),
                    _: 1
                  }, 8, ["type"]))
                : _createCommentVNode("", true),
              _createElementVNode("div", _hoisted_22, [
                _createVNode(_component_v_icon, {
                  size: "small",
                  style: {"color":"var(--mpt-text-3)"}
                }, {
                  default: _withCtx(() => [...(_cache[26] || (_cache[26] = [
                    _createTextVNode("mdi-history", -1)
                  ]))]),
                  _: 1
                }),
                _createElementVNode("span", _hoisted_23, "最近一次回写：" + _toDisplayString(_ctx.snapshot.last_status || '—'), 1)
              ]),
              (_openBlock(true), _createElementBlock(_Fragment, null, _renderList((_ctx.snapshot.errors || []).slice(0, 2), (err) => {
                return (_openBlock(), _createBlock(_component_v_alert, {
                  key: err,
                  type: "warning",
                  variant: "tonal",
                  density: "compact",
                  class: "mt-2"
                }, {
                  default: _withCtx(() => [
                    _createTextVNode(" 快照异常：" + _toDisplayString(err), 1)
                  ]),
                  _: 2
                }, 1024))
              }), 128))
            ]))
          : _createCommentVNode("", true)
      ]),
      _: 1
    }),
    (!_ctx.snapshot && !_ctx.loading)
      ? (_openBlock(), _createBlock(_component_v_card, {
          key: 0,
          class: "mb-4 plugin-card"
        }, {
          default: _withCtx(() => [
            _createVNode(_component_v_card_text, { class: "pa-6 text-center" }, {
              default: _withCtx(() => [
                _createElementVNode("div", _hoisted_24, _toDisplayString(_ctx.snapshotMissing ? '快照生成中' : _ctx.snapshotLoadFailed ? '快照加载失败' : '快照接口待后端补齐'), 1),
                _createElementVNode("div", _hoisted_25, _toDisplayString(_ctx.snapshotMissing ? '显示快照尚未生成，点手动生成一次（约 10–30 秒），或稍后重新打开本页。' : _ctx.snapshotLoadFailed ? '快照请求失败（网络超时或后端异常），点下方“刷新快照”重试，或稍后重新打开本页。' : 'Vue 前端需要后端提供 GET /snapshot 接口才能渲染页面主体（详见 BACKEND-CONTRACT.md）。'), 1),
                _createVNode(_component_v_btn, {
                  color: "primary",
                  variant: "elevated",
                  "prepend-icon": "mdi-refresh",
                  loading: _ctx.busy.refresh,
                  onClick: _ctx.doRefreshSnapshot
                }, {
                  default: _withCtx(() => [...(_cache[27] || (_cache[27] = [
                    _createTextVNode("刷新快照", -1)
                  ]))]),
                  _: 1
                }, 8, ["loading", "onClick"])
              ]),
              _: 1
            })
          ]),
          _: 1
        }))
      : _createCommentVNode("", true),
    (_ctx.loading)
      ? (_openBlock(), _createBlock(_component_v_card, {
          key: 1,
          class: "mb-4 plugin-card"
        }, {
          default: _withCtx(() => [
            _createVNode(_component_v_card_text, { class: "pa-6 text-center" }, {
              default: _withCtx(() => [
                _createVNode(_component_v_progress_circular, {
                  indeterminate: "",
                  color: "primary"
                }),
                _cache[28] || (_cache[28] = _createElementVNode("div", { class: "text-body-2 text-medium-emphasis mt-3" }, "正在加载联动数据…", -1))
              ]),
              _: 1
            })
          ]),
          _: 1
        }))
      : _createCommentVNode("", true),
    (_ctx.snapshot && _ctx.selectedShow && _ctx.notice)
      ? (_openBlock(), _createBlock(_component_v_alert, {
          key: 2,
          type: _ctx.notice.state === 'running' ? 'info' : (_ctx.notice.state === 'warning' ? 'warning' : (_ctx.notice.ok ? 'success' : 'error')),
          variant: "elevated",
          density: "compact",
          closable: "",
          class: "mb-3",
          "onClick:close": _cache[2] || (_cache[2] = $event => (_ctx.notice = null))
        }, _createSlots({
          default: _withCtx(() => [
            _createTextVNode(_toDisplayString(_ctx.notice.text), 1)
          ]),
          _: 2
        }, [
          (_ctx.notice.state === 'running')
            ? {
                name: "append",
                fn: _withCtx(() => [
                  _createVNode(_component_v_btn, {
                    size: "small",
                    variant: "text",
                    "prepend-icon": _ctx.candidatesExpanded ? 'mdi-chevron-up' : 'mdi-chevron-down',
                    onClick: _withModifiers(_ctx.toggleCandidates, ["stop"])
                  }, {
                    default: _withCtx(() => [
                      _createTextVNode(_toDisplayString(_ctx.candidatesExpanded ? '收起查看' : '展开查看'), 1)
                    ]),
                    _: 1
                  }, 8, ["prepend-icon", "onClick"])
                ]),
                key: "0"
              }
            : undefined
        ]), 1032, ["type"]))
      : _createCommentVNode("", true),
    (_ctx.snapshot && _ctx.selectedShow)
      ? (_openBlock(), _createBlock(_component_ShowDetail, {
          key: 3,
          show: _ctx.selectedShow,
          snapshot: _ctx.snapshot,
          api: _ctx.mptApi,
          "on-back": _ctx.goOverview,
          "on-notice": _ctx.showNotice,
          "on-action-start": _ctx.showActionStart,
          "on-refresh": _ctx.pollSnapshotUntilFresh,
          "on-protect-change": _ctx.onProtectChange
        }, null, 8, ["show", "snapshot", "api", "on-back", "on-notice", "on-action-start", "on-refresh", "on-protect-change"]))
      : _createCommentVNode("", true),
    (_ctx.snapshot && !_ctx.selectedSid)
      ? (_openBlock(), _createElementBlock(_Fragment, { key: 4 }, [
          _createVNode(_component_GapfillCard, {
            ref: "gapfillCardRef",
            api: _ctx.apiProp,
            "plugin-id": _ctx.pluginId,
            "today-spent": _ctx.todaySpent,
            "daily-cap": Number(_ctx.quickCfg.daily_points_cap) || 100,
            snapshot: _ctx.snapshot,
            "on-show": _ctx.goDetail
          }, null, 8, ["api", "plugin-id", "today-spent", "daily-cap", "snapshot", "on-show"]),
          _createVNode(_component_WashCard, {
            ref: "washCardRef",
            api: _ctx.apiProp,
            "plugin-id": _ctx.pluginId,
            "today-spent": _ctx.todaySpent,
            "daily-cap": Number(_ctx.quickCfg.daily_points_cap) || 100,
            "wash-excludes": { iso: _ctx.quickCfg.wash_exclude_iso !== false, bdmv: _ctx.quickCfg.wash_exclude_bdmv !== false, strm_no_info: !!_ctx.quickCfg.wash_exclude_strm_no_info, wash_protect: _ctx.quickCfg.wash_exclude_protect !== false, sensitive: _ctx.quickCfg.wash_exclude_sensitive !== false },
            snapshot: _ctx.snapshot,
            "on-show": _ctx.goDetail
          }, null, 8, ["api", "plugin-id", "today-spent", "daily-cap", "wash-excludes", "snapshot", "on-show"]),
          _createVNode(_component_PosterWall, {
            snapshot: _ctx.snapshot,
            api: _ctx.mptApi,
            "on-show": _ctx.goDetail,
            "on-notice": _ctx.showNotice,
            "on-refresh": _ctx.pollSnapshotUntilFresh
          }, null, 8, ["snapshot", "api", "on-show", "on-notice", "on-refresh"]),
          _createVNode(_component_RecordsCard, {
            snapshot: _ctx.snapshot,
            "on-show": _ctx.goDetail
          }, null, 8, ["snapshot", "on-show"]),
          _createVNode(_component_v_row, { class: "mb-4" }, {
            default: _withCtx(() => [
              _createVNode(_component_v_col, {
                cols: "12",
                lg: "6",
                class: "d-flex align-stretch"
              }, {
                default: _withCtx(() => [
                  _createVNode(_component_v_card, {
                    class: "plugin-card",
                    style: {"flex":"1 1 auto","width":"100%","margin-bottom":"0"}
                  }, {
                    default: _withCtx(() => [
                      _createVNode(_component_v_card_title, { class: "d-flex align-center" }, {
                        default: _withCtx(() => [
                          _createVNode(_component_v_icon, {
                            size: "18",
                            class: "mr-2 card-title-icon"
                          }, {
                            default: _withCtx(() => [...(_cache[29] || (_cache[29] = [
                              _createTextVNode("mdi-cog-outline", -1)
                            ]))]),
                            _: 1
                          }),
                          _cache[30] || (_cache[30] = _createElementVNode("span", { class: "card-title-text" }, "快捷配置", -1)),
                          _cache[31] || (_cache[31] = _createElementVNode("span", { class: "text-caption text-medium-emphasis ml-2" }, "点选即改 · 立即生效 · 不重启", -1))
                        ]),
                        _: 1
                      }),
                      _createVNode(_component_v_card_text, null, {
                        default: _withCtx(() => [
                          _createVNode(_component_v_table, {
                            class: "qc-vtable",
                            hover: "",
                            density: "compact",
                            style: {"width":"100%","table-layout":"fixed"}
                          }, {
                            default: _withCtx(() => [
                              _cache[54] || (_cache[54] = _createElementVNode("thead", null, [
                                _createElementVNode("tr", null, [
                                  _createElementVNode("th", {
                                    class: "text-start text-no-wrap",
                                    style: {"width":"104px","padding":"0 6px 0 20px"}
                                  }, "配置项"),
                                  _createElementVNode("th", {
                                    class: "text-start text-no-wrap",
                                    style: {"padding":"0 6px"}
                                  }, "可选项"),
                                  _createElementVNode("th", {
                                    class: "text-end text-no-wrap",
                                    style: {"width":"116px","padding":"0 20px 0 6px"}
                                  }, "说明")
                                ])
                              ], -1)),
                              _createElementVNode("tbody", null, [
                                _createElementVNode("tr", null, [
                                  _cache[32] || (_cache[32] = _createElementVNode("td", {
                                    class: "qc-td-name",
                                    style: {"width":"104px","padding":"0 6px 0 20px"}
                                  }, "资源类型", -1)),
                                  _createElementVNode("td", _hoisted_26, [
                                    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(_ctx.qcProviders, (pv) => {
                                      return (_openBlock(), _createElementBlock("span", {
                                        key: pv.key,
                                        class: _normalizeClass(pv.ok ? (pv.on ? 'qc-pill qc-pill--on' : 'qc-pill') : 'qc-pill qc-pill--off'),
                                        title: pv.ok ? (pv.on ? `已启用，点击弃用「${pv.label}」` : `未启用，点击启用「${pv.label}」`) : `TTD 未配置「${pv.label}」，无法启用`,
                                        role: "button",
                                        tabindex: pv.ok ? '0' : '-1',
                                        onClick: $event => (_ctx.toggleProvider(pv)),
                                        onKeydown: $event => (pv.ok && ($event.key === 'Enter' || $event.key === ' ') && ($event.preventDefault(), _ctx.toggleProvider(pv)))
                                      }, _toDisplayString(pv.ok ? pv.label : pv.label + '·未配置'), 43, _hoisted_27))
                                    }), 128))
                                  ]),
                                  _cache[33] || (_cache[33] = _createElementVNode("td", {
                                    class: "qc-td-note",
                                    title: "仅 TTD 已配置的网盘类型可选；未配置的置灰，网盘账号在 TTD 侧维护。"
                                  }, "未配置置灰", -1))
                                ]),
                                _createElementVNode("tr", null, [
                                  _cache[34] || (_cache[34] = _createElementVNode("td", {
                                    class: "qc-td-name",
                                    style: {"width":"104px","padding":"0 6px 0 20px"}
                                  }, "单项积分上限", -1)),
                                  _createElementVNode("td", _hoisted_28, [
                                    (_openBlock(), _createElementBlock(_Fragment, null, _renderList([5, 10], (v) => {
                                      return _createVNode(_component_v_btn, {
                                        key: v,
                                        size: "x-small",
                                        variant: "outlined",
                                        class: _normalizeClass(Number(_ctx.quickCfg.max_sel_points) === v ? 'qc-pill qc-pill--on' : 'qc-pill'),
                                        loading: _ctx.qcSavingKey === 'max_sel_points',
                                        onClick: $event => (_ctx.saveQuickCfg({ max_sel_points: v }, `单项积分上限 ${v} 分`))
                                      }, {
                                        default: _withCtx(() => [
                                          _createTextVNode(_toDisplayString(v) + " 分", 1)
                                        ]),
                                        _: 2
                                      }, 1032, ["class", "loading", "onClick"])
                                    }), 64))
                                  ]),
                                  _cache[35] || (_cache[35] = _createElementVNode("td", {
                                    class: "qc-td-note",
                                    title: "默认 10 分。单集所需积分超过上限时不转存，避免单项扣分过高。"
                                  }, "默认 10 分 · 超限不转存", -1))
                                ]),
                                _createElementVNode("tr", null, [
                                  _cache[36] || (_cache[36] = _createElementVNode("td", {
                                    class: "qc-td-name",
                                    style: {"width":"104px","padding":"0 6px 0 20px"}
                                  }, "每日积分上限", -1)),
                                  _createElementVNode("td", _hoisted_29, [
                                    (_openBlock(), _createElementBlock(_Fragment, null, _renderList([100, 200, 500], (v) => {
                                      return _createVNode(_component_v_btn, {
                                        key: v,
                                        size: "x-small",
                                        variant: "outlined",
                                        class: _normalizeClass(Number(_ctx.quickCfg.daily_points_cap) === v ? 'qc-pill qc-pill--on' : 'qc-pill'),
                                        loading: _ctx.qcSavingKey === 'daily_points_cap',
                                        onClick: $event => (_ctx.saveQuickCfg({ daily_points_cap: v }, `每日积分上限 ${v} 分`))
                                      }, {
                                        default: _withCtx(() => [
                                          _createTextVNode(_toDisplayString(v) + " 分", 1)
                                        ]),
                                        _: 2
                                      }, 1032, ["class", "loading", "onClick"])
                                    }), 64))
                                  ]),
                                  _cache[37] || (_cache[37] = _createElementVNode("td", {
                                    class: "qc-td-note",
                                    title: "默认 100 分。当日累计积分不超过此值；达到上限后不再解锁付费资源。"
                                  }, "默认 100 分 · 当日不超限", -1))
                                ]),
                                _createElementVNode("tr", null, [
                                  _cache[40] || (_cache[40] = _createElementVNode("td", {
                                    class: "qc-td-name",
                                    style: {"width":"104px","padding":"0 6px 0 20px"}
                                  }, "整包兜底", -1)),
                                  _createElementVNode("td", _hoisted_30, [
                                    _createVNode(_component_v_btn, {
                                      size: "x-small",
                                      variant: "outlined",
                                      class: _normalizeClass(_ctx.quickCfg.pack_text_fallback ? 'qc-pill qc-pill--on' : 'qc-pill'),
                                      loading: _ctx.qcSavingKey === 'pack_text_fallback',
                                      onClick: _cache[3] || (_cache[3] = $event => (_ctx.saveQuickCfg({ pack_text_fallback: true }, '整包兜底 开')))
                                    }, {
                                      default: _withCtx(() => [...(_cache[38] || (_cache[38] = [
                                        _createTextVNode("开", -1)
                                      ]))]),
                                      _: 1
                                    }, 8, ["class", "loading"]),
                                    _createVNode(_component_v_btn, {
                                      size: "x-small",
                                      variant: "outlined",
                                      class: _normalizeClass(!_ctx.quickCfg.pack_text_fallback ? 'qc-pill qc-pill--on' : 'qc-pill'),
                                      loading: _ctx.qcSavingKey === 'pack_text_fallback',
                                      onClick: _cache[4] || (_cache[4] = $event => (_ctx.saveQuickCfg({ pack_text_fallback: false }, '整包兜底 关')))
                                    }, {
                                      default: _withCtx(() => [...(_cache[39] || (_cache[39] = [
                                        _createTextVNode("关", -1)
                                      ]))]),
                                      _: 1
                                    }, 8, ["class", "loading"])
                                  ]),
                                  _cache[41] || (_cache[41] = _createElementVNode("td", {
                                    class: "qc-td-note",
                                    title: "默认开。资源没有明确集号时，按标题或备注文本匹配覆盖集数。"
                                  }, "默认开 · 文本匹配", -1))
                                ]),
                                _createElementVNode("tr", null, [
                                  _cache[44] || (_cache[44] = _createElementVNode("td", {
                                    class: "qc-td-name",
                                    style: {"width":"104px","padding":"0 6px 0 20px"}
                                  }, "洗版自动扫库", -1)),
                                  _createElementVNode("td", _hoisted_31, [
                                    _createVNode(_component_v_btn, {
                                      size: "x-small",
                                      variant: "outlined",
                                      class: _normalizeClass(_ctx.quickCfg.auto_wash_scan ? 'qc-pill qc-pill--on' : 'qc-pill'),
                                      loading: _ctx.qcSavingKey === 'auto_wash_scan',
                                      onClick: _cache[5] || (_cache[5] = $event => (_ctx.saveQuickCfg({ auto_wash_scan: true }, '洗版自动扫库 开')))
                                    }, {
                                      default: _withCtx(() => [...(_cache[42] || (_cache[42] = [
                                        _createTextVNode("开", -1)
                                      ]))]),
                                      _: 1
                                    }, 8, ["class", "loading"]),
                                    _createVNode(_component_v_btn, {
                                      size: "x-small",
                                      variant: "outlined",
                                      class: _normalizeClass(!_ctx.quickCfg.auto_wash_scan ? 'qc-pill qc-pill--on' : 'qc-pill'),
                                      loading: _ctx.qcSavingKey === 'auto_wash_scan',
                                      onClick: _cache[6] || (_cache[6] = $event => (_ctx.saveQuickCfg({ auto_wash_scan: false }, '洗版自动扫库 关')))
                                    }, {
                                      default: _withCtx(() => [...(_cache[43] || (_cache[43] = [
                                        _createTextVNode("关", -1)
                                      ]))]),
                                      _: 1
                                    }, 8, ["class", "loading"])
                                  ]),
                                  _cache[45] || (_cache[45] = _createElementVNode("td", {
                                    class: "qc-td-note",
                                    title: "默认开。静默时每月扫一轮，只生成洗版候选，不自动执行、不花积分。"
                                  }, "默认开 · 静默月扫", -1))
                                ]),
                                _createElementVNode("tr", null, [
                                  _cache[51] || (_cache[51] = _createElementVNode("td", {
                                    class: "qc-td-name",
                                    style: {"width":"104px","padding":"0 6px 0 20px"}
                                  }, "洗版排除", -1)),
                                  _createElementVNode("td", _hoisted_32, [
                                    _createVNode(_component_v_btn, {
                                      size: "x-small",
                                      variant: "outlined",
                                      class: _normalizeClass(_ctx.quickCfg.wash_exclude_iso !== false ? 'qc-pill qc-pill--on' : 'qc-pill'),
                                      loading: _ctx.qcSavingKey === 'wash_exclude_iso',
                                      title: "点亮=排除：现有文件为 ISO 的资源全部列表显示、默认跳过，候选表筛选 ISO 可见",
                                      onClick: _cache[7] || (_cache[7] = $event => (_ctx.saveQuickCfg({ wash_exclude_iso: _ctx.quickCfg.wash_exclude_iso === false }, _ctx.quickCfg.wash_exclude_iso === false ? '洗版排除ISO 开' : '洗版排除ISO 关')))
                                    }, {
                                      default: _withCtx(() => [...(_cache[46] || (_cache[46] = [
                                        _createTextVNode("ISO", -1)
                                      ]))]),
                                      _: 1
                                    }, 8, ["class", "loading"]),
                                    _createVNode(_component_v_btn, {
                                      size: "x-small",
                                      variant: "outlined",
                                      class: _normalizeClass(_ctx.quickCfg.wash_exclude_bdmv !== false ? 'qc-pill qc-pill--on' : 'qc-pill'),
                                      loading: _ctx.qcSavingKey === 'wash_exclude_bdmv',
                                      title: "点亮=排除：原盘 BDMV 全部列表显示、默认跳过，候选表筛选原盘可见",
                                      onClick: _cache[8] || (_cache[8] = $event => (_ctx.saveQuickCfg({ wash_exclude_bdmv: _ctx.quickCfg.wash_exclude_bdmv === false }, _ctx.quickCfg.wash_exclude_bdmv === false ? '洗版排除原盘 开' : '洗版排除原盘 关')))
                                    }, {
                                      default: _withCtx(() => [...(_cache[47] || (_cache[47] = [
                                        _createTextVNode("原盘", -1)
                                      ]))]),
                                      _: 1
                                    }, 8, ["class", "loading"]),
                                    _createVNode(_component_v_btn, {
                                      size: "x-small",
                                      variant: "outlined",
                                      class: _normalizeClass(_ctx.quickCfg.wash_exclude_sensitive !== false ? 'qc-pill qc-pill--on' : 'qc-pill'),
                                      loading: _ctx.qcSavingKey === 'wash_exclude_sensitive',
                                      title: "点亮=排除：情色纳入扫描产候选，全部列表显示、默认跳过，候选表筛选情色可见",
                                      onClick: _cache[9] || (_cache[9] = $event => (_ctx.saveQuickCfg({ wash_exclude_sensitive: _ctx.quickCfg.wash_exclude_sensitive === false }, _ctx.quickCfg.wash_exclude_sensitive === false ? '洗版排除情色 开' : '洗版排除情色 关')))
                                    }, {
                                      default: _withCtx(() => [...(_cache[48] || (_cache[48] = [
                                        _createTextVNode("情色", -1)
                                      ]))]),
                                      _: 1
                                    }, 8, ["class", "loading"]),
                                    _createVNode(_component_v_btn, {
                                      size: "x-small",
                                      variant: "outlined",
                                      class: _normalizeClass(_ctx.quickCfg.wash_exclude_protect !== false ? 'qc-pill qc-pill--on' : 'qc-pill'),
                                      loading: _ctx.qcSavingKey === 'wash_exclude_protect',
                                      title: "点亮=排除：点了洗版保护的资源全部列表显示、默认跳过，候选表筛选洗版保护可查看/取消",
                                      onClick: _cache[10] || (_cache[10] = $event => (_ctx.saveQuickCfg({ wash_exclude_protect: _ctx.quickCfg.wash_exclude_protect === false }, _ctx.quickCfg.wash_exclude_protect === false ? '洗版排除洗版保护 开' : '洗版排除洗版保护 关')))
                                    }, {
                                      default: _withCtx(() => [...(_cache[49] || (_cache[49] = [
                                        _createTextVNode("洗版保护", -1)
                                      ]))]),
                                      _: 1
                                    }, 8, ["class", "loading"]),
                                    _createVNode(_component_v_btn, {
                                      size: "x-small",
                                      variant: "outlined",
                                      class: _normalizeClass(_ctx.quickCfg.wash_exclude_strm_no_info ? 'qc-pill qc-pill--on' : 'qc-pill'),
                                      loading: _ctx.qcSavingKey === 'wash_exclude_strm_no_info',
                                      title: "点亮=排除：信息缺失的 STRM 全部列表显示、默认跳过，候选表筛选无信息STRM可见",
                                      onClick: _cache[11] || (_cache[11] = $event => (_ctx.saveQuickCfg({ wash_exclude_strm_no_info: !_ctx.quickCfg.wash_exclude_strm_no_info }, _ctx.quickCfg.wash_exclude_strm_no_info ? '洗版排除无信息STRM 关' : '洗版排除无信息STRM 开')))
                                    }, {
                                      default: _withCtx(() => [...(_cache[50] || (_cache[50] = [
                                        _createTextVNode("无信息STRM", -1)
                                      ]))]),
                                      _: 1
                                    }, 8, ["class", "loading"])
                                  ]),
                                  _createElementVNode("td", {
                                    class: "qc-td-note",
                                    title: `点亮的类别默认隐藏且不执行洗版；候选表可按标签筛选查看。已保护 ${(_ctx.snapshot && _ctx.snapshot.wash_protected || []).length} 部。`
                                  }, "已保护 " + _toDisplayString((_ctx.snapshot && _ctx.snapshot.wash_protected || []).length) + " 部", 9, _hoisted_33)
                                ]),
                                _createElementVNode("tr", null, [
                                  _cache[52] || (_cache[52] = _createElementVNode("td", {
                                    class: "qc-td-name",
                                    style: {"width":"104px","padding":"0 6px 0 20px"}
                                  }, "Re0 积分阈值", -1)),
                                  _createElementVNode("td", _hoisted_34, [
                                    _createElementVNode("span", {
                                      class: _normalizeClass(_ctx.quickCfg.re0_threshold == null ? 'qc-pill qc-pill--off' : 'qc-pill qc-pill--ro'),
                                      title: "来源：TTD 设置「REO 频道积分阈值」（TTD 设置项原名，REO 为原名拼写），存为环境变量 HDHIVE_MAX_Points。\n本项仅读展示，修改请到 TTD 设置页；ttd-toolbox 的 Re0 gate（解锁门控）每轮实时读取。"
                                    }, _toDisplayString(_ctx.quickCfg.re0_threshold == null ? '读取失败' : _ctx.quickCfg.re0_threshold + ' 分（TTD 侧）'), 3)
                                  ]),
                                  _cache[53] || (_cache[53] = _createElementVNode("td", {
                                    class: "qc-td-note",
                                    title: "单条资源所需积分超过阈值时不解锁；阈值在 TTD 侧维护。"
                                  }, "超限不解锁", -1))
                                ])
                              ])
                            ]),
                            _: 1
                          }),
                          _cache[55] || (_cache[55] = _createElementVNode("div", { class: "qc-note" }, "网盘账号与 Re0 积分阈值均在 TTD 侧维护；其余高级参数（9 项）在插件配置页「高级参数」区。", -1))
                        ]),
                        _: 1
                      })
                    ]),
                    _: 1
                  })
                ]),
                _: 1
              }),
              _createVNode(_component_v_col, {
                cols: "12",
                lg: "6",
                class: "d-flex align-stretch"
              }, {
                default: _withCtx(() => [
                  _createVNode(_component_v_card, {
                    class: "plugin-card",
                    style: {"flex":"1 1 auto","width":"100%","margin-bottom":"0"}
                  }, {
                    default: _withCtx(() => [
                      _createVNode(_component_v_card_title, { class: "d-flex align-center" }, {
                        default: _withCtx(() => [
                          _createVNode(_component_v_icon, {
                            size: "18",
                            class: "mr-2 card-title-icon"
                          }, {
                            default: _withCtx(() => [...(_cache[56] || (_cache[56] = [
                              _createTextVNode("mdi-clock-outline", -1)
                            ]))]),
                            _: 1
                          }),
                          _cache[58] || (_cache[58] = _createElementVNode("span", { class: "card-title-text" }, "后台任务", -1)),
                          _createVNode(_component_v_spacer),
                          _createVNode(_component_v_chip, {
                            size: "small",
                            variant: "tonal"
                          }, {
                            default: _withCtx(() => [...(_cache[57] || (_cache[57] = [
                              _createTextVNode("点 ▶ 立即触发", -1)
                            ]))]),
                            _: 1
                          })
                        ]),
                        _: 1
                      }),
                      _createVNode(_component_v_card_text, null, {
                        default: _withCtx(() => [
                          (_ctx.progressLoaded)
                            ? (_openBlock(), _createBlock(_component_v_table, {
                                key: 0,
                                hover: "",
                                density: "compact",
                                style: {"width":"100%","table-layout":"fixed"}
                              }, {
                                default: _withCtx(() => [
                                  _cache[59] || (_cache[59] = _createElementVNode("thead", null, [
                                    _createElementVNode("tr", null, [
                                      _createElementVNode("th", {
                                        class: "text-start text-no-wrap",
                                        style: {"width":"20%","padding":"0 6px 0 26px"}
                                      }, "任务"),
                                      _createElementVNode("th", {
                                        class: "text-center text-no-wrap",
                                        style: {"width":"12%","padding":"0 6px"}
                                      }, "周期"),
                                      _createElementVNode("th", {
                                        class: "text-center text-no-wrap",
                                        style: {"width":"12%","padding":"0 6px"}
                                      }, "状态"),
                                      _createElementVNode("th", {
                                        class: "text-center text-no-wrap",
                                        style: {"width":"16%","padding":"0 6px"}
                                      }, "上次运行"),
                                      _createElementVNode("th", {
                                        class: "text-center text-no-wrap",
                                        style: {"width":"16%","padding":"0 6px"}
                                      }, "下次运行"),
                                      _createElementVNode("th", {
                                        class: "text-center text-no-wrap",
                                        style: {"width":"24%","padding":"0 6px"}
                                      }, "操作")
                                    ])
                                  ], -1)),
                                  _createElementVNode("tbody", null, [
                                    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(_ctx.bgTasks, (t) => {
                                      return (_openBlock(), _createElementBlock("tr", {
                                        key: t.id
                                      }, [
                                        _createElementVNode("td", _hoisted_35, _toDisplayString(t.name), 1),
                                        _createElementVNode("td", _hoisted_36, _toDisplayString(t.cycle), 1),
                                        _createElementVNode("td", {
                                          class: _normalizeClass(_ctx.bgStatus(t.id).cls),
                                          title: _ctx.bgStatus(t.id).err,
                                          style: {"width":"12%","padding":"0 6px"}
                                        }, _toDisplayString(_ctx.bgStatus(t.id).text), 11, _hoisted_37),
                                        _createElementVNode("td", _hoisted_38, _toDisplayString(_ctx.bgLast(t)), 1),
                                        _createElementVNode("td", _hoisted_39, _toDisplayString(_ctx.bgNext(t)), 1),
                                        _createElementVNode("td", _hoisted_40, [
                                          _createVNode(_component_v_btn, {
                                            size: "small",
                                            density: "compact",
                                            variant: "outlined",
                                            color: "primary",
                                            loading: _ctx.busy['bg_' + t.id],
                                            disabled: _ctx.busy['bg_' + t.id],
                                            onClick: $event => (_ctx.runBgTask(t))
                                          }, {
                                            default: _withCtx(() => [
                                              _createTextVNode("▶ " + _toDisplayString(t.btn), 1)
                                            ]),
                                            _: 2
                                          }, 1032, ["loading", "disabled", "onClick"])
                                        ])
                                      ]))
                                    }), 128))
                                  ])
                                ]),
                                _: 1
                              }))
                            : (_openBlock(), _createBlock(_component_v_alert, {
                                key: 1,
                                type: "warning",
                                variant: "tonal",
                                density: "compact"
                              }, {
                                default: _withCtx(() => [...(_cache[60] || (_cache[60] = [
                                  _createTextVNode(" 后台任务状态加载失败，请刷新页面重试；仍可点 ▶ 立即触发，状态列暂不可用。 ", -1)
                                ]))]),
                                _: 1
                              })),
                          _cache[61] || (_cache[61] = _createElementVNode("div", { class: "text-caption text-medium-emphasis mt-3" }, "点 ▶ 立即触发一次；状态、上下次运行来自最近一次自动或手动执行。", -1))
                        ]),
                        _: 1
                      })
                    ]),
                    _: 1
                  })
                ]),
                _: 1
              })
            ]),
            _: 1
          }),
          _createVNode(_component_v_card, {
            class: "mb-4 plugin-card",
            style: {"margin-bottom":"84px"}
          }, {
            default: _withCtx(() => [
              _createVNode(_component_v_card_title, { class: "d-flex align-center" }, {
                default: _withCtx(() => [
                  _createVNode(_component_v_icon, {
                    size: "18",
                    class: "mr-2 card-title-icon"
                  }, {
                    default: _withCtx(() => [...(_cache[62] || (_cache[62] = [
                      _createTextVNode("mdi-information-outline", -1)
                    ]))]),
                    _: 1
                  }),
                  _cache[63] || (_cache[63] = _createElementVNode("span", { class: "card-title-text" }, "联动规则速览", -1))
                ]),
                _: 1
              }),
              _createVNode(_component_v_card_text, null, {
                default: _withCtx(() => [
                  _createElementVNode("details", {
                    class: "fold-box",
                    onToggle: _cache[12] || (_cache[12] = (...args) => (_ctx.onRulesToggle && _ctx.onRulesToggle(...args)))
                  }, [
                    _createElementVNode("summary", _hoisted_41, _toDisplayString((_ctx.rulesOpen ? ' ▾ 点击收起联动规则（共 ' : ' ▸ 点击展开查看联动规则（共 ') + _ctx.ruleTotal + ' 条） '), 1),
                    _createElementVNode("div", _hoisted_42, [
                      _createVNode(_component_v_row, { class: "mb-4" }, {
                        default: _withCtx(() => [
                          _createElementVNode("div", _hoisted_43, [
                            _createVNode(_component_VNodes, {
                              nodes: [_ctx.flowGridAligned()]
                            }, null, 8, ["nodes"])
                          ]),
                          _createElementVNode("div", _hoisted_44, [
                            _createVNode(_component_VNodes, {
                              nodes: _ctx.flowDiagrams.concat(_ctx.extraFlowDiagrams).map((f) => _ctx.flowCard(f))
                            }, null, 8, ["nodes"])
                          ])
                        ]),
                        _: 1
                      }),
                      _createElementVNode("div", _hoisted_45, [
                        _createVNode(_component_v_row, { class: "mb-4" }, {
                          default: _withCtx(() => [
                            _createVNode(_component_VNodes, {
                              nodes: _ctx.extraFlowDiagrams.map((f) => _ctx.flowCard(f))
                            }, null, 8, ["nodes"])
                          ]),
                          _: 1
                        })
                      ]),
                      _createVNode(_component_v_row, null, {
                        default: _withCtx(() => [
                          (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(_ctx.ruleItems, (r) => {
                            return (_openBlock(), _createBlock(_component_v_col, {
                              key: r.title,
                              cols: "12",
                              md: "6"
                            }, {
                              default: _withCtx(() => [
                                _createElementVNode("div", _hoisted_46, [
                                  _createElementVNode("div", _hoisted_47, [
                                    _createVNode(_component_v_icon, {
                                      size: "small",
                                      class: "mr-2",
                                      style: _normalizeStyle({ color: r.accent, opacity: 0.9 })
                                    }, {
                                      default: _withCtx(() => [
                                        _createTextVNode(_toDisplayString(r.icon), 1)
                                      ]),
                                      _: 2
                                    }, 1032, ["style"]),
                                    _createElementVNode("span", _hoisted_48, _toDisplayString(r.title), 1)
                                  ]),
                                  (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(r.pts, (p, pi) => {
                                    return (_openBlock(), _createElementBlock("div", {
                                      key: pi,
                                      style: {"display":"flex","line-height":"1.65","margin-bottom":"6px"}
                                    }, [
                                      _createElementVNode("span", {
                                        style: _normalizeStyle({ color: r.accent, 'margin-right': '6px', 'flex-shrink': '0' })
                                      }, "·", 4),
                                      _createElementVNode("div", _hoisted_49, [
                                        _createVNode(_component_VNodes, {
                                          nodes: _ctx.richSpans(p, r.accent)
                                        }, null, 8, ["nodes"])
                                      ])
                                    ]))
                                  }), 128))
                                ])
                              ]),
                              _: 2
                            }, 1024))
                          }), 128))
                        ]),
                        _: 1
                      })
                    ])
                  ], 32)
                ]),
                _: 1
              })
            ]),
            _: 1
          }),
          _createVNode(_component_LogCard, {
            api: _ctx.apiProp,
            "plugin-id": _ctx.pluginId
          }, null, 8, ["api", "plugin-id"])
        ], 64))
      : _createCommentVNode("", true)
  ]))
}
const AppPage = /*#__PURE__*/_export_sfc(_sfc_main, [['render',_sfc_render]]);

export { AppPage as default };
