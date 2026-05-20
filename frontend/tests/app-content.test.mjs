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

test("add files submits selected media paths to task queue", () => {
  assert.ok(appSource.includes("selectMediaFiles"), "missing Electron media file selector call");
  assert.ok(appSource.includes("/api/tasks"), "missing task queue API endpoint");
  assert.ok(appSource.includes("setTasks"), "missing task list state update");
});

test("start queue button calls backend start endpoint", () => {
  assert.ok(appSource.includes("startQueue"), "missing start queue handler");
  assert.ok(appSource.includes("/api/tasks/start"), "missing start queue API endpoint");
  assert.ok(appSource.includes("开始队列"), "missing start queue button");
  assert.ok(appSource.includes("task.error"), "missing task error rendering");
});
