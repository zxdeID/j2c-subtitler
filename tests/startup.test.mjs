import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const packageJson = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
const rootStartBatBytes = readFileSync(new URL("../start.bat", import.meta.url));
const rootStartBat = rootStartBatBytes.toString("ascii");
const startBatBytes = readFileSync(new URL("../scripts/start.bat", import.meta.url));
const startBat = startBatBytes.toString("ascii");

test("windows one-click script uses production startup command", () => {
  assert.equal(packageJson.scripts.start, "node scripts/start-desktop.cjs");
  assert.match(rootStartBat, /scripts\\start\.bat/);
  assert.match(startBat, /npm\.cmd run start/);
});

test("windows one-click script is ascii with crlf line endings", () => {
  assert.ok([...rootStartBatBytes].every((byte) => byte < 128), "root start.bat must stay ASCII for cmd.exe");
  assert.ok(rootStartBat.includes("\r\n"), "root start.bat must use CRLF line endings");
  assert.ok([...startBatBytes].every((byte) => byte < 128), "start.bat must stay ASCII for cmd.exe");
  assert.ok(startBat.includes("\r\n"), "start.bat must use CRLF line endings");
  assert.doesNotMatch(startBat, /[^\r]\n/, "start.bat must not contain bare LF line endings");
});

test("desktop bridge supports subtitle export", () => {
  const preload = readFileSync(new URL("../desktop/main/preload.js", import.meta.url), "utf8");
  const main = readFileSync(new URL("../desktop/main/main.js", import.meta.url), "utf8");

  assert.ok(preload.includes("saveSubtitleFile"), "preload should expose subtitle export");
  assert.ok(main.includes("save-subtitle-file"), "main process should handle subtitle export");
  assert.ok(main.includes("showSaveDialog"), "subtitle export should use a save dialog");
});
