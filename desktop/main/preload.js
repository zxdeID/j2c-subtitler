const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("translateFlow", {
  selectMediaFiles: () => ipcRenderer.invoke("select-media-files"),
});
