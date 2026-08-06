import assert from "node:assert/strict";
import test from "node:test";
import { resolveAllowedSource } from "../main/security.cjs";

test("resolveAllowedSource 接受 .srt 字幕文件路径", () => {
  const candidate = "C:/Users/x/example.ja.srt";
  assert.equal(resolveAllowedSource(candidate), "C:\\Users\\x\\example.ja.srt");
});

test("resolveAllowedSource 接受中文 .SRT 大写扩展名", () => {
  const candidate = "C:/Users/x/example.zh-Hans.SRT";
  assert.ok(resolveAllowedSource(candidate)?.toLowerCase().endsWith(".srt"));
});

test("resolveAllowedSource 拒绝非字幕文件（任意文件读取防护）", () => {
  assert.equal(resolveAllowedSource("C:/Users/x/.ssh/id_rsa"), null);
  assert.equal(resolveAllowedSource("C:/Users/x/secrets.txt"), null);
  assert.equal(resolveAllowedSource("C:/Windows/System32/config/SAM"), null);
});

test("resolveAllowedSource 拒绝空值与非字符串", () => {
  assert.equal(resolveAllowedSource(null), null);
  assert.equal(resolveAllowedSource(undefined), null);
  assert.equal(resolveAllowedSource(123), null);
  assert.equal(resolveAllowedSource(""), null);
});

test("resolveAllowedSource 拒绝无扩展名路径", () => {
  assert.equal(resolveAllowedSource("C:/Users/x/noextension"), null);
});