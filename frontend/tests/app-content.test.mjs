import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const appSource = readFileSync(new URL("../src/App.tsx", import.meta.url), "utf8");

test("翻译设置展示大模型厂商配置字段", () => {
  for (const label of ["Base URL", "API Key", "模型名称", "温度", "批量大小", "请求超时"]) {
    assert.ok(appSource.includes(label), `缺少设置字段：${label}`);
  }
});

test("识别设置展示 Whisper 质量配置字段", () => {
  for (const label of ["识别设置", "Whisper 后端", "模型大小", "识别模式", "Beam Size", "VAD 过滤", "日语识别提示词"]) {
    assert.ok(appSource.includes(label), `缺少识别设置字段：${label}`);
  }
  assert.ok(appSource.includes("asr_model_size"), "缺少模型大小状态字段");
  assert.ok(appSource.includes("asr_initial_prompt"), "缺少识别提示词状态字段");
});

test("翻译设置可以保存到后端", () => {
  assert.ok(appSource.includes("保存设置"), "缺少保存设置按钮");
  assert.ok(appSource.includes("fetch("), "缺少后端设置请求");
  assert.ok(appSource.includes("/api/settings"), "缺少设置 API 地址");
});

test("翻译设置会在启动时从后端加载", () => {
  assert.ok(appSource.includes("useEffect"), "缺少启动加载设置的 effect");
  assert.ok(appSource.includes("apiBase"), "缺少统一后端地址");
  assert.ok(appSource.includes("/api/settings"), "缺少设置加载请求");
  assert.ok(appSource.includes("setSettings"), "缺少设置状态回填");
});

test("添加文件会把媒体路径提交到任务队列", () => {
  assert.ok(appSource.includes("selectMediaFiles"), "缺少 Electron 文件选择调用");
  assert.ok(appSource.includes("/api/tasks"), "缺少任务队列 API 地址");
  assert.ok(appSource.includes("setTasks"), "缺少任务列表状态更新");
});

test("开始队列按钮会调用后端启动接口", () => {
  assert.ok(appSource.includes("startQueue"), "缺少开始队列处理函数");
  assert.ok(appSource.includes("/api/tasks/start"), "缺少开始队列 API 地址");
  assert.ok(appSource.includes("refreshTasks"), "缺少运行中任务轮询刷新");
  assert.ok(appSource.includes("setInterval"), "缺少轮询定时器");
  assert.ok(appSource.includes("/api/tasks/preview"), "缺少字幕预览 API 地址");
  assert.ok(appSource.includes("setPreviewRows"), "缺少字幕预览状态更新");
  assert.ok(appSource.includes("开始队列"), "缺少开始队列按钮");
  assert.ok(appSource.includes("task.error"), "缺少任务错误显示");
});
test("asr quality preset does not overwrite manually selected model size", () => {
  assert.ok(appSource.includes("applyQualityPreset"), "missing quality preset handler");
  assert.ok(
    !appSource.includes("asr_quality_preset: preset, asr_model_size"),
    "quality preset should not force model size back to medium",
  );
});

test("completed subtitles can be exported from the desktop app", () => {
  assert.ok(appSource.includes("exportSubtitleFile"), "missing subtitle export handler");
  assert.ok(appSource.includes("saveSubtitleFile"), "missing desktop save bridge");
  assert.ok(appSource.includes("导出日语 SRT"), "missing Japanese SRT export button");
  assert.ok(appSource.includes("导出中文 SRT"), "missing translated SRT export button");
});
