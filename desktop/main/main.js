const { app, BrowserWindow } = require("electron");
const { spawn } = require("child_process");
const path = require("path");

let backendProcess;

function startBackend() {
  const root = path.resolve(__dirname, "..", "..");
  backendProcess = spawn("python", ["-m", "backend.app.server"], {
    cwd: root,
    windowsHide: true,
    stdio: "inherit",
  });
}

function createWindow() {
  const window = new BrowserWindow({
    width: 1280,
    height: 820,
    title: "日语音视频转录与翻译",
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  window.loadURL("http://127.0.0.1:5173");
}

app.whenReady().then(() => {
  startBackend();
  createWindow();
});

app.on("window-all-closed", () => {
  if (backendProcess) {
    backendProcess.kill();
  }
  app.quit();
});
