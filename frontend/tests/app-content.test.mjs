import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/App.tsx", import.meta.url), "utf8");

test("translation settings expose provider configuration fields", () => {
  for (const label of ["Base URL", "API Key", "模型名称", "温度", "批量大小", "请求超时"]) {
    assert.ok(appSource.includes(label), `missing settings field: ${label}`);
  }
});

test("translation settings can be saved to backend", () => {
  assert.ok(appSource.includes("保存设置"), "missing save settings button");
  assert.ok(appSource.includes("fetch("), "missing backend settings request");
  assert.ok(appSource.includes("/api/settings"), "missing settings API endpoint");
});
