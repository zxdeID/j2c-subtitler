import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const docs = [
  "README.md",
  "docs/superpowers/specs/2026-05-19-japanese-media-transcription-translation-design.md",
  "docs/superpowers/plans/2026-05-19-japanese-media-transcription-translation.md",
];

test("所有 Markdown 文档使用中文标题和说明", () => {
  for (const doc of docs) {
    const text = readFileSync(new URL(`../${doc}`, import.meta.url), "utf8");
    assert.match(text, /[\u4e00-\u9fff]/, `${doc} 缺少中文内容`);
    assert.doesNotMatch(text, /^# .*Implementation Plan/m, `${doc} 仍使用英文实现计划标题`);
    assert.doesNotMatch(text, /^# .*Design/m, `${doc} 仍使用英文设计标题`);
    assert.doesNotMatch(text, /^# Translate Flow/m, `${doc} README 标题仍为英文`);
  }
});

test("README 不再保留未完成项清单", () => {
  const text = readFileSync(new URL("../README.md", import.meta.url), "utf8");
  assert.doesNotMatch(text, /仍在推进/);
  assert.doesNotMatch(text, /未完成/);
});
