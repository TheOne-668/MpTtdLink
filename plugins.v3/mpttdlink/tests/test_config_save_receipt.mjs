// -*- coding: utf-8 -*-
/**
 * 配置页保存回执验证（P1-19）。
 *
 * 用最小 Vue 打桩 + 联邦 import 打桩，真实加载
 * dist/assets/__federation_expose_Config-*.js（served 产物，动态定位），
 * 驱动 onSave / Emby 重试，
 * 断言：保存后回读一致才显示“已保存”，不一致或读回失败时明确报错且不显示“已保存”。
 *
 * 运行：node tests/test_config_save_receipt.mjs
 * （本地临时布局可用 CONFIG_JS=/path/to/Config.js 覆盖待测文件路径。）
 */
import { copyFile, mkdtemp, readdir, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import assert from "node:assert/strict";

const HERE = dirname(fileURLToPath(import.meta.url));
async function resolveConfigSrc() {
  if (process.env.CONFIG_JS) return process.env.CONFIG_JS;
  const assets = join(HERE, "..", "dist", "assets");
  const name = (await readdir(assets)).find((n) =>
    /^__federation_expose_Config-.*\.js$/.test(n));
  if (!name) throw new Error("dist/assets 下找不到 __federation_expose_Config-*.js");
  return join(assets, name);
}

const VUE_STUB = `export function importShared(name) {
  if (name !== "vue") throw new Error("unexpected shared lib: " + name);
  const ref = (v) => ({ value: v });
  // Vue 会把字符串子节点规范化成文本节点；打桩也要做同样的事，
  // 否则 <span>配置已提交保存…</span> 这类字符串子节点在树里不可见。
  const normKids = (c) =>
    typeof c === "string"
      ? [{ type: "text", text: c }]
      : Array.isArray(c)
        ? c.map((x) => (typeof x === "string" ? { type: "text", text: x } : x))
        : c;
  return {
    defineComponent: (o) => o,
    ref,
    watch: () => {},
    onMounted: (fn) => { globalThis.__onMounted = fn; },
    createElementVNode: (tag, props, children) => ({ type: "el", tag, props, children: normKids(children) }),
    createElementBlock: (tag, props, children) => ({ type: "el", tag, props, children: normKids(children) }),
    createVNode: (comp, props, slots) => ({ type: "comp", comp, props, slots }),
    createTextVNode: (text) => ({ type: "text", text }),
    createCommentVNode: (text) => ({ type: "comment", text }),
    openBlock: () => {},
    withCtx: (fn) => fn,
    toDisplayString: (v) => (v == null ? "" : String(v)),
    normalizeClass: (v) => v,
    resolveComponent: (name) => name,
  };
}
`;

// ---- 渲染树查找 ----
function walk(node, visit) {
  if (!node || typeof node !== "object") return;
  visit(node);
  const kids = node.children;
  if (Array.isArray(kids)) kids.forEach((c) => walk(c, visit));
  else if (kids && typeof kids === "object") walk(kids, visit);
  const slots = node.slots;
  if (slots && typeof slots.default === "function") {
    slots.default().forEach((c) => walk(c, visit));
  }
}
function texts(root) {
  const out = [];
  walk(root, (n) => {
    if (n.type === "text") out.push(String(n.text));
  });
  return out;
}
function findButtons(root) {
  const out = [];
  walk(root, (n) => {
    if (n.type === "comp" && n.comp === "v-btn") out.push(n);
  });
  return out;
}
function buttonLabel(btn) {
  return (btn.slots?.default?.() || []).map((c) => c.text || "").join("");
}

async function loadComponent() {
  const dir = await mkdtemp(join(tmpdir(), "mpttdlink-config-test-"));
  // 临时目录声明为 ESM 包：待测文件是 .js 后缀但用 import 语法，
  // 旧版 Node（无模块语法自动检测）下不声明会报 import 错。
  await writeFile(join(dir, "package.json"), JSON.stringify({ type: "module" }));
  await writeFile(join(dir, "__federation_fn_import-JrT3xvdd.js"), VUE_STUB);
  await copyFile(await resolveConfigSrc(), join(dir, "Config.js"));
  const mod = await import(pathToFileURL(join(dir, "Config.js")).href);
  return mod.default;
}

function makeApi(getImpl) {
  return { get: getImpl };
}

const INITIAL = {
  enabled: true,
  notify: true,
  auto_run: true,
  start_ep_auto: true,
  start_ep_back: 3,
  writeback: true,
  selection_audit: true,
  selection_driver: false,
  ttd_base: "http://172.19.0.1:12366",
  ttd_token: "tok-123",
  emby_server: "TheOne（New）",
  dedup_enabled: true,
  ledger_enabled: true,
  ledger_reconcile_interval: "1/7",
  ledger_fallback: "emby",
};

function formResponse(model) {
  return { data: { conf: [{ component: "VForm", content: [] }], model } };
}

async function setupComponent(comp, api, initialConfig = INITIAL, onEmit = null) {
  let emitted = null;
  const emit = (event, payload) => {
    emitted = { event, payload };
    if (onEmit) onEmit(event, payload);
  };
  const render = comp.setup(
    { initialConfig, api, pluginId: "MpTtdLink", sourcePluginId: "" },
    { emit }
  );
  const renderTree = () => render({}, {});
  return { renderTree, getEmitted: () => emitted, emit };
}

async function clickSave(renderTree) {
  const btns = findButtons(renderTree());
  const save = btns.find((b) => b.props && b.props.color === "primary");
  assert.ok(save, "找不到保存按钮");
  assert.equal(typeof save.props.onClick, "function");
  await save.props.onClick();
}

async function clickRetry(renderTree) {
  const btns = findButtons(renderTree());
  const retry = btns.find((b) => buttonLabel(b) === "点重试");
  assert.ok(retry, "找不到“点重试”按钮");
  await retry.props.onClick();
}

let passed = 0;
async function test(name, fn) {
  try {
    await fn();
    passed++;
    console.log(`ok - ${name}`);
  } catch (err) {
    console.error(`FAIL - ${name}\n  ${err.message}`);
    process.exitCode = 1;
  }
}

// 场景 A：宿主保存成功，回读一致 → 显示“已保存”，无报错。
await test("保存成功：回读一致才显示已保存", async () => {
  const comp = await loadComponent();
  let stored = { ...INITIAL, ttd_base: "http://old.example:1234" };
  const api = makeApi(async () => formResponse({ ...stored }));
  // 模拟宿主收到 save 后落库：emit 时即把提交值写进已保存配置。
  const { renderTree, getEmitted } = await setupComponent(comp, api, INITIAL,
    (_event, payload) => { stored = { ...payload }; });
  await globalThis.__onMounted();
  await clickSave(renderTree);
  const { payload } = getEmitted();
  assert.equal(payload.ttd_base, INITIAL.ttd_base);
  const all = texts(renderTree()).join("");
  assert.ok(all.includes("配置已提交保存"), `应显示已保存，实际渲染文本：${all}`);
  assert.ok(!all.includes("校验不一致") && !all.includes("回读配置失败"), "不应有报错");
});

// 场景 B：宿主未保存（回读仍是旧值）→ 报错，不显示“已保存”。
await test("保存失败：回读不一致时报错且不显示已保存", async () => {
  const comp = await loadComponent();
  const stored = { ...INITIAL, ttd_base: "http://old.example:1234" };
  const api = makeApi(async () => formResponse({ ...stored }));
  const { renderTree } = await setupComponent(comp, api);
  await globalThis.__onMounted();
  await clickSave(renderTree); // 约 5 秒轮询后返回
  const all = texts(renderTree()).join("");
  assert.ok(!all.includes("配置已提交保存"), `不应显示已保存，实际渲染文本：${all}`);
  assert.ok(all.includes("保存校验不一致"), `应报校验不一致，实际渲染文本：${all}`);
  assert.ok(all.includes("ttd_base"), "报错应指出不一致的键名");
});

// 场景 C：回读接口持续失败 → 报错，不显示“已保存”。
await test("回读失败：接口异常时报错且不显示已保存", async () => {
  const comp = await loadComponent();
  const api = makeApi(async () => {
    throw new Error("network down");
  });
  const { renderTree } = await setupComponent(comp, api);
  // onMounted 的 Emby 加载也会失败，但不影响保存校验路径。
  await globalThis.__onMounted().catch(() => {});
  await clickSave(renderTree); // 约 5 秒轮询后返回
  const all = texts(renderTree()).join("");
  assert.ok(!all.includes("配置已提交保存"), `不应显示已保存，实际渲染文本：${all}`);
  assert.ok(all.includes("回读配置失败"), `应报回读失败，实际渲染文本：${all}`);
});

// 场景 D：Emby 选项加载失败 → 显示“加载失败，点重试”；点重试后恢复。
await test("Emby 加载失败：显示点重试，点后恢复", async () => {
  const comp = await loadComponent();
  let calls = 0;
  const api = makeApi(async () => {
    calls++;
    if (calls === 1) throw new Error("form 500");
    return {
      data: {
        conf: [{
          component: "VForm",
          content: [{ component: "VRow", content: [{
            component: "VCol",
            props: { cols: 12 },
            content: [{ component: "VSelect", props: {
              model: "emby_server",
              items: [{ title: "TheOne（New）", value: "TheOne（New）" }],
            } }],
          }] }],
        }],
        model: { ...INITIAL },
      },
    };
  });
  const { renderTree } = await setupComponent(comp, api);
  await globalThis.__onMounted();
  let all = texts(renderTree()).join("");
  assert.ok(all.includes("Emby 列表加载失败"), `应显示加载失败，实际：${all}`);
  await clickRetry(renderTree);
  all = texts(renderTree()).join("");
  assert.ok(!all.includes("Emby 列表加载失败"), `重试成功后不应再显示加载失败，实际：${all}`);
});

console.log(`\n${passed} 个场景通过`);
