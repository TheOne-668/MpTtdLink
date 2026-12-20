// v2.5.16：TTD/Emby 深链 host 派生单测。
// 背景：helpers.js 写死的局域网 host 脱敏误改成 127.0.0.1，商店版深链全跳回环被拒。
// 治本：内网/回环 host 派生为浏览器当前 hostname；空 hostname 保持原样；
// 显式配置的真实 host 不覆盖。
// 运行：node tests/test_ttd_deeplink_host_2516.mjs
import assert from "node:assert/strict";
import { ttdSearchUrl, rewriteInnerHost } from "../frontend/src/utils/helpers.js";

let passed = 0;
function test(name, fn) {
  fn();
  passed++;
  console.log(`ok - ${name}`);
}

const BASE = "http://172.19.0.1:12366";

test("局域网开 MP：172.19.0.1 派生为局域网 hostname，端口/参数保留", () => {
  const u = ttdSearchUrl({ title: "凡人修仙传", tmdbId: "123", isMovie: false, ttdBase: BASE, hostname: "<NAS_IP>" });
  assert.ok(u.startsWith("http://<NAS_IP>:12366/?"), u);
  assert.ok(u.includes("md_work_id=123") && u.includes("md_work_type=tv"), u);
});

test("Tailscale 开 MP：派生为 Tailscale hostname", () => {
  const u = ttdSearchUrl({ title: "湿骑", tmdbId: "456", isMovie: true, ttdBase: BASE, hostname: "<NAS_IP>" });
  assert.ok(u.startsWith("http://<NAS_IP>:12366/?"), u);
  assert.ok(u.includes("md_work_type=movie"), u);
});

test("空 hostname：保持原样不改写", () => {
  const u = ttdSearchUrl({ title: "x", tmdbId: "1", ttdBase: BASE, hostname: "" });
  assert.ok(u.startsWith("http://172.19.0.1:12366/?"), u);
});

test("127.0.0.1 / localhost base 同样派生", () => {
  for (const b of ["http://127.0.0.1:12366", "http://localhost:12366"]) {
    const u = ttdSearchUrl({ tmdbId: "1", ttdBase: b, hostname: "<NAS_IP>" });
    assert.ok(u.startsWith("http://<NAS_IP>:12366/?"), u);
  }
});

test("无 tmdb 时返回派生后的 base 根路径；空 base 返回空串", () => {
  assert.equal(ttdSearchUrl({ ttdBase: BASE + "/", hostname: "<NAS_IP>" }),
    "http://<NAS_IP>:12366/");
  assert.equal(ttdSearchUrl({ ttdBase: "", hostname: "<NAS_IP>" }), "");
});

test("Emby 链接：内网/回环 host 派生，显式配置的真实 host 不覆盖", () => {
  const inner = "http://127.0.0.1:8096/web/index.html#!/item?id=abc&serverId=xyz";
  assert.ok(rewriteInnerHost(inner, "<NAS_IP>")
    .startsWith("http://<NAS_IP>:8096/web/index.html"), inner);
  const explicit = "http://emby.example.com:8096/web/index.html#!/item?id=abc";
  assert.equal(rewriteInnerHost(explicit, "<NAS_IP>"), explicit);
  assert.equal(rewriteInnerHost(inner, ""), inner);
  assert.equal(rewriteInnerHost("", "<NAS_IP>"), "");
});

console.log(`\n${passed} 个用例通过`);
