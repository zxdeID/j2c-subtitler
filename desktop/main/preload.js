const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("translateFlow", {
  selectMediaFiles: () => ipcRenderer.invoke("select-media-files"),
  saveSubtitleFile: (sourcePath, suggestedName) =>
    ipcRenderer.invoke("save-subtitle-file", { sourcePath, suggestedName }),
  getApiToken: () => ipcRenderer.invoke("get-api-token"),
});
