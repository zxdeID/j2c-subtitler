const { spawnSync } = require("node:child_process");
const path = require("node:path");

const frontendDir = path.resolve(__dirname, "..", "frontend");
const command = process.platform === "win32" ? "cmd.exe" : "npm";
const args = process.platform === "win32" ? ["/c", "npm.cmd", "run", "build"] : ["run", "build"];

const result = spawnSync(command, args, {
  cwd: frontendDir,
  stdio: "inherit",
});

if (result.error) {
  console.error(result.error);
}

process.exit(result.status ?? 1);
