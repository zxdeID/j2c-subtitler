const { app, BrowserWindow, dialog, ipcMain, session } = require("electron");
const { spawn } = require("child_process");
const crypto = require("crypto");
const fs = require("fs/promises");
const path = require("path");
const { resolveAllowedSource } = require("./security");

let backendProcess;

function startBackend(apiToken) {
  const root = path.resolve(__dirname, "..", "..");
  const env = { ...process.env, TRANSLATE_FLOW_API_TOKEN: apiToken };
  backendProcess = spawn("python", ["-m", "backend.app.server"], {
    cwd: root,
    windowsHide: true,
    stdio: "inherit",
    env,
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
      sandbox: true,
      preload: path.join(__dirname, "preload.js"),
    },
  });

  window.loadURL("http://127.0.0.1:5173");
}

// 生成供后端鉴权使用的一次性随机 token
function generateApiToken() {
  return crypto.randomBytes(32).toString("hex");
}

app.whenReady().then(() => {
  const apiToken = generateApiToken();

  // 修复3：为渲染进程注入严格的内容安全策略
  session.defaultSession.webRequest.onHeadersReceived((details, callback) => {
    callback({
      responseHeaders: {
        ...details.responseHeaders,
        "Content-Security-Policy": [
          [
            "default-src 'self'",
            "script-src 'self'",
            "style-src 'self' 'unsafe-inline'",
            "connect-src http://127.0.0.1:8765 http://127.0.0.1:5173",
            "img-src 'self' data:",
            "font-src 'self' data:",
          ].join("; "),
        ],
      },
    });
  });

  // 修复1：向前端暴露一次性 API token（仅限本机、本进程生命周期内有效）
  ipcMain.handle("get-api-token", () => apiToken);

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

  ipcMain.handle("save-subtitle-file", async (_event, payload) => {
    const sourcePath = resolveAllowedSource(payload?.sourcePath);
    if (!sourcePath) {
      return { canceled: true };
    }

    const result = await dialog.showSaveDialog({
      title: "保存字幕文件",
      defaultPath: payload?.suggestedName || path.basename(sourcePath),
      filters: [
        { name: "SRT 字幕", extensions: ["srt"] },
        { name: "所有文件", extensions: ["*"] },
      ],
    });

    if (result.canceled || !result.filePath) {
      return { canceled: true };
    }

    await fs.copyFile(sourcePath, result.filePath);
    return { canceled: false, filePath: result.filePath };
  });

  startBackend(apiToken);
  createWindow();
});

app.on("window-all-closed", () => {
  if (backendProcess) {
    backendProcess.kill();
  }
  app.quit();
});