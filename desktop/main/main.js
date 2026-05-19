const { app, BrowserWindow, dialog, ipcMain } = require("electron");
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
      preload: path.join(__dirname, "preload.js"),
    },
  });

  window.loadURL("http://127.0.0.1:5173");
}

app.whenReady().then(() => {
  ipcMain.handle("select-media-files", async () => {
    const result = await dialog.showOpenDialog({
      title: "选择日语音频或视频文件",
      properties: ["openFile", "multiSelections"],
      filters: [
        {
          name: "音视频文件",
          extensions: ["mp4", "mkv", "mov", "avi", "mp3", "wav", "m4a", "flac", "aac"],
        },
        { name: "所有文件", extensions: ["*"] },
      ],
    });

    return result.canceled ? [] : result.filePaths;
  });

  startBackend();
  createWindow();
});

app.on("window-all-closed", () => {
  if (backendProcess) {
    backendProcess.kill();
  }
  app.quit();
});
