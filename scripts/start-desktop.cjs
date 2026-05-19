const { spawn } = require("node:child_process");
const http = require("node:http");
const path = require("node:path");

const rootDir = path.resolve(__dirname, "..");
const frontendDir = path.join(rootDir, "frontend");
const electronBinary = require("electron");
const pythonCommand = process.platform === "win32" ? "python" : "python3";

function runChecked(command, args, options = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, {
      cwd: rootDir,
      stdio: "inherit",
      windowsHide: true,
      ...options,
    });

    child.on("error", reject);
    child.on("exit", (code) => {
      if (code === 0) {
        resolve();
      } else {
        reject(new Error(`${command} ${args.join(" ")} exited with code ${code}`));
      }
    });
  });
}

function waitForHttp(url, timeoutMs = 15000) {
  const startedAt = Date.now();
  return new Promise((resolve, reject) => {
    const attempt = () => {
      const req = http.get(url, (response) => {
        response.resume();
        resolve();
      });
      req.on("error", () => {
        if (Date.now() - startedAt > timeoutMs) {
          reject(new Error(`Timed out waiting for ${url}`));
          return;
        }
        setTimeout(attempt, 250);
      });
    };

    attempt();
  });
}

async function main() {
  await runChecked(process.execPath, [path.join(rootDir, "scripts", "build-frontend.cjs")]);

  const frontendServer = spawn(
    pythonCommand,
    ["-m", "http.server", "5173", "--bind", "127.0.0.1", "--directory", path.join(frontendDir, "dist")],
    {
      cwd: rootDir,
      stdio: "inherit",
      windowsHide: true,
    },
  );

  frontendServer.on("error", (error) => {
    console.error(error);
    process.exitCode = 1;
  });

  await waitForHttp("http://127.0.0.1:5173/");

  const electron = spawn(electronBinary, [rootDir], {
    cwd: rootDir,
    stdio: "inherit",
    windowsHide: false,
  });

  electron.on("exit", (code) => {
    frontendServer.kill();
    process.exit(code ?? 0);
  });

  electron.on("error", (error) => {
    console.error(error);
    frontendServer.kill();
    process.exit(1);
  });
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
