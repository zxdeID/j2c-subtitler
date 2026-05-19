import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const packageJson = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
const startBat = readFileSync(new URL("../scripts/start.bat", import.meta.url), "utf8");

test("windows one-click script uses production startup command", () => {
  assert.equal(packageJson.scripts.start, "node scripts/start-desktop.cjs");
  assert.match(startBat, /npm\.cmd run start/);
});
