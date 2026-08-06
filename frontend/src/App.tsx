import React, { useEffect, useState } from "react";

type TaskRecord = {
  id: string;
  source_path: string;
  status: string;
  progress: number;
  stage: string;
  ja_srt_path: string | null;
  translated_srt_path: string | null;
  error: string | null;
};

type SettingsForm = {
  asr_backend: string;
  asr_model_size: string;
  asr_quality_preset: string;
  asr_beam_size: string;
  asr_vad_filter: boolean;
  asr_initial_prompt: string;
  translation_provider: string;
  api_base_url: string;
  api_key: string;
  translation_model: string;
  target_language: string;
  temperature: string;
  batch_size: string;
  request_timeout: string;
  system_prompt: string;
};

type PreviewRow = {
  index: number;
  start: string;
  end: string;
  ja_text: string;
  translated_text: string;
};

declare global {
  interface Window {
    translateFlow?: {
      selectMediaFiles: () => Promise<string[]>;
      saveSubtitleFile: (sourcePath: string, suggestedName: string) => Promise<{ canceled: boolean; filePath?: string }>;
      getApiToken: () => Promise<string>;
    };
  }
}

const apiBase = "http://127.0.0.1:8765";

const defaultPrompt =
  "请将字幕忠实、完整地翻译为简体中文，保留语气和含义，不省略，不改写，不增删时间轴。";

// 本机后端鉴权 token，由 Electron 主进程经 preload 注入；浏览器访问时为空。
let apiToken = "";

async function apiFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  if (apiToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${apiToken}`);
  }
  return fetch(`${apiBase}${path}`, { ...init, headers });
}

const defaultSettings: SettingsForm = {
  asr_backend: "auto",
  asr_model_size: "small",
  asr_quality_preset: "balanced",
  asr_beam_size: "5",
  asr_vad_filter: true,
  asr_initial_prompt: "",
  translation_provider: "openai-compatible",
  api_base_url: "",
  api_key: "",
  translation_model: "",
  target_language: "简体中文",
  temperature: "0.2",
  batch_size: "20",
  request_timeout: "120",
  system_prompt: defaultPrompt,
};

type SettingsKey = keyof SettingsForm;

function normalizeSettings(payload: Partial<Record<SettingsKey, unknown>>): SettingsForm {
  return {
    ...defaultSettings,
    ...payload,
    asr_beam_size: String(payload.asr_beam_size ?? defaultSettings.asr_beam_size),
    temperature: String(payload.temperature ?? defaultSettings.temperature),
    batch_size: String(payload.batch_size ?? defaultSettings.batch_size),
    request_timeout: String(payload.request_timeout ?? defaultSettings.request_timeout),
    asr_vad_filter: Boolean(payload.asr_vad_filter ?? defaultSettings.asr_vad_filter),
  } as SettingsForm;
}

export function App() {
  const [tasks, setTasks] = useState<TaskRecord[]>([]);
  const [previewRows, setPreviewRows] = useState<PreviewRow[]>([]);
  const [settings, setSettings] = useState<SettingsForm>(defaultSettings);
  const [saveStatus, setSaveStatus] = useState("正在读取设置...");
  const [taskStatus, setTaskStatus] = useState("等待添加任务");
  const [exportStatus, setExportStatus] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadSettings() {
      try {
        // 从 Electron 主进程获取本机后端鉴权 token
        if (window.translateFlow?.getApiToken) {
          apiToken = await window.translateFlow.getApiToken();
        }
        const response = await apiFetch("/api/settings");
        if (!response.ok) {
          setSaveStatus("读取设置失败");
          return;
        }
        const payload = await response.json();
        if (!cancelled) {
          setSettings(normalizeSettings(payload));
          setSaveStatus("已加载保存的设置");
        }
      } catch {
        if (!cancelled) {
          setSaveStatus("读取设置失败，请确认后端已启动");
        }
      }
    }

    void loadSettings();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!tasks.some((task) => task.status === "running")) {
      return;
    }

    const timer = window.setInterval(() => {
      void refreshTasks();
    }, 1500);

    return () => window.clearInterval(timer);
  }, [tasks]);

  function updateSetting(key: SettingsKey, value: string | boolean) {
    setSettings((current) => ({ ...current, [key]: value }));
  }

  function applyQualityPreset(preset: string) {
    const presetValues: Partial<SettingsForm> =
      preset === "fast"
        ? { asr_quality_preset: preset, asr_beam_size: "1", asr_vad_filter: true }
        : preset === "high"
          ? { asr_quality_preset: preset, asr_beam_size: "7", asr_vad_filter: true }
          : { asr_quality_preset: preset, asr_beam_size: "5", asr_vad_filter: true };
    setSettings((current) => ({ ...current, ...presetValues }));
  }

  async function saveSettings() {
    setSaveStatus("正在保存...");
    const response = await apiFetch("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ...settings,
        asr_beam_size: Number(settings.asr_beam_size),
        temperature: Number(settings.temperature),
        batch_size: Number(settings.batch_size),
        request_timeout: Number(settings.request_timeout),
      }),
    });

    if (!response.ok) {
      setSaveStatus("保存失败，请确认后端已启动");
      return;
    }

    const payload = await response.json();
    setSettings(normalizeSettings(payload));
    setSaveStatus("设置已保存");
  }

  async function addFiles() {
    if (!window.translateFlow?.selectMediaFiles) {
      setTaskStatus("请在桌面应用窗口中选择文件");
      return;
    }

    const paths = await window.translateFlow.selectMediaFiles();
    if (paths.length === 0) {
      setTaskStatus("未选择文件");
      return;
    }

    const response = await apiFetch("/api/tasks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ paths }),
    });

    if (!response.ok) {
      setTaskStatus("添加任务失败，请确认后端已启动");
      return;
    }

    const createdTasks = (await response.json()) as TaskRecord[];
    setTasks((current) => [...current, ...createdTasks]);
    setTaskStatus(`已添加 ${createdTasks.length} 个任务`);
  }

  async function startQueue() {
    if (tasks.length === 0) {
      setTaskStatus("请先添加任务");
      return;
    }

    setTaskStatus("已提交后台任务，正在转录，首次运行可能需要下载模型...");
    const response = await apiFetch("/api/tasks/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });

    if (!response.ok) {
      setTaskStatus("启动队列失败，请确认后端已启动");
      return;
    }

    const updatedTasks = (await response.json()) as TaskRecord[];
    setTasks(updatedTasks);
    await handleTaskRefresh(updatedTasks);
  }

  async function refreshTasks() {
    const response = await apiFetch("/api/tasks");
    if (!response.ok) {
      setTaskStatus("刷新任务状态失败，请确认后端仍在运行");
      return;
    }
    const updatedTasks = (await response.json()) as TaskRecord[];
    setTasks(updatedTasks);
    await handleTaskRefresh(updatedTasks);
  }

  async function handleTaskRefresh(updatedTasks: TaskRecord[]) {
    const runningCount = updatedTasks.filter((task) => task.status === "running").length;
    const failedCount = updatedTasks.filter((task) => task.status === "failed").length;
    if (runningCount > 0) {
      setTaskStatus(`后台运行中，${runningCount} 个任务正在处理`);
      return;
    }
    if (failedCount > 0) {
      setTaskStatus(`队列已停止，${failedCount} 个任务失败，请查看错误信息`);
      return;
    }
    if (updatedTasks.some((task) => task.status === "completed")) {
      setTaskStatus("队列已完成");
    }
    const previewTask = updatedTasks.find((task) => task.translated_srt_path);
    if (previewTask) {
      await loadPreview(previewTask.id);
    }
  }

  async function loadPreview(taskId: string) {
    const response = await apiFetch("/api/tasks/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ task_id: taskId }),
    });
    if (response.ok) {
      setPreviewRows((await response.json()) as PreviewRow[]);
    }
  }

  async function exportSubtitleFile(sourcePath: string | null, label: string) {
    if (!sourcePath) {
      setExportStatus("字幕文件尚未生成");
      return;
    }
    if (!window.translateFlow?.saveSubtitleFile) {
      setExportStatus("请在桌面应用中导出字幕文件");
      return;
    }

    const suggestedName = sourcePath.split(/[\\/]/).pop() || `${label}.srt`;
    const result = await window.translateFlow.saveSubtitleFile(sourcePath, suggestedName);
    setExportStatus(result.canceled ? "已取消导出" : `已导出：${result.filePath}`);
  }

  const exportTask = tasks.find((task) => task.translated_srt_path || task.ja_srt_path);

  return (
    <main className="app-shell">
      <section className="toolbar">
        <div>
          <h1>日语音视频转录与翻译</h1>
          <p>批量添加媒体文件，生成日语字幕并翻译为简体中文。</p>
        </div>
        <button type="button" onClick={addFiles}>
          添加文件
        </button>
      </section>

      <section className="workspace">
        <aside className="panel">
          <div className="section-title-row">
            <h2>任务队列</h2>
            <span>{taskStatus}</span>
          </div>
          <div className="task-list">
            {tasks.length === 0 && <p className="empty-state">还没有任务，请点击添加文件。</p>}
            {tasks.map((task) => (
              <article className="task-item" key={task.id}>
                <strong>{task.source_path}</strong>
                <span>{task.stage}</span>
                {task.error && <span className="task-error">{task.error}</span>}
                <progress value={task.progress} max={100} />
              </article>
            ))}
          </div>
          <div className="actions">
            <button type="button" onClick={startQueue}>
              开始队列
            </button>
            <button type="button">清空已完成</button>
          </div>
        </aside>

        <section className="panel preview">
          <div className="section-title-row">
            <h2>字幕预览</h2>
            <span>{exportStatus}</span>
          </div>
          <div className="actions subtitle-actions">
            <button
              type="button"
              disabled={!exportTask?.ja_srt_path}
              onClick={() => exportSubtitleFile(exportTask?.ja_srt_path ?? null, "日语字幕")}
            >
              导出日语 SRT
            </button>
            <button
              type="button"
              disabled={!exportTask?.translated_srt_path}
              onClick={() => exportSubtitleFile(exportTask?.translated_srt_path ?? null, "中文字幕")}
            >
              导出中文 SRT
            </button>
          </div>
          <div className="subtitle-row header">
            <span>时间轴</span>
            <span>日语原文</span>
            <span>简体中文</span>
          </div>
          {previewRows.length === 0 && (
            <div className="subtitle-row">
              <span>00:00:01,200</span>
              <span>こんにちは</span>
              <span>你好</span>
            </div>
          )}
          {previewRows.map((row) => (
            <div className="subtitle-row" key={row.index}>
              <span>{row.start}</span>
              <span>{row.ja_text}</span>
              <span>{row.translated_text}</span>
            </div>
          ))}
        </section>

        <section className="panel settings">
          <div className="section-title-row">
            <h2>识别设置</h2>
            <span>质量越高，速度越慢，首次运行可能需要下载模型</span>
          </div>
          <div className="settings-grid">
            <label>
              Whisper 后端
              <select
                value={settings.asr_backend}
                onChange={(event) => updateSetting("asr_backend", event.target.value)}
              >
                <option value="auto">自动选择</option>
                <option value="faster-whisper">faster-whisper</option>
                <option value="openai-whisper">openai-whisper</option>
              </select>
            </label>
            <label>
              识别模式
              <select
                value={settings.asr_quality_preset}
                onChange={(event) => applyQualityPreset(event.target.value)}
              >
                <option value="fast">快速</option>
                <option value="balanced">均衡</option>
                <option value="high">高质量</option>
              </select>
            </label>
            <label>
              模型大小
              <select
                value={settings.asr_model_size}
                onChange={(event) => updateSetting("asr_model_size", event.target.value)}
              >
                <option value="base">base</option>
                <option value="small">small</option>
                <option value="medium">medium</option>
                <option value="large-v3">large-v3</option>
              </select>
            </label>
            <label>
              Beam Size
              <input
                type="number"
                min="1"
                max="10"
                value={settings.asr_beam_size}
                onChange={(event) => updateSetting("asr_beam_size", event.target.value)}
              />
            </label>
            <label className="checkbox-field">
              <input
                type="checkbox"
                checked={settings.asr_vad_filter}
                onChange={(event) => updateSetting("asr_vad_filter", event.target.checked)}
              />
              VAD 过滤
            </label>
          </div>
          <label className="prompt-field">
            日语识别提示词
            <textarea
              value={settings.asr_initial_prompt}
              onChange={(event) => updateSetting("asr_initial_prompt", event.target.value)}
              placeholder="例如：日语口语、低声耳语、ASMR、角色台词、拟声词。"
            />
          </label>

          <div className="section-title-row">
            <h2>翻译设置</h2>
            <span>{saveStatus}</span>
          </div>
          <div className="settings-grid">
            <label>
              翻译引擎
              <select
                value={settings.translation_provider}
                onChange={(event) => updateSetting("translation_provider", event.target.value)}
              >
                <option value="openai-compatible">OpenAI 兼容接口</option>
                <option value="ollama">Ollama 本地模型</option>
                <option value="deepseek">DeepSeek</option>
              </select>
            </label>
            <label>
              Base URL
              <input
                type="url"
                value={settings.api_base_url}
                onChange={(event) => updateSetting("api_base_url", event.target.value)}
                placeholder="https://api.openai.com/v1 或 http://127.0.0.1:11434/v1"
              />
            </label>
            <label>
              API Key
              <input
                type="password"
                value={settings.api_key}
                onChange={(event) => updateSetting("api_key", event.target.value)}
                placeholder="本地模型可留空"
              />
            </label>
            <label>
              模型名称
              <input
                type="text"
                value={settings.translation_model}
                onChange={(event) => updateSetting("translation_model", event.target.value)}
                placeholder="gpt-4.1-mini / deepseek-chat / qwen2.5"
              />
            </label>
            <label>
              目标语言
              <input
                type="text"
                value={settings.target_language}
                onChange={(event) => updateSetting("target_language", event.target.value)}
              />
            </label>
            <label>
              温度
              <input
                type="number"
                min="0"
                max="2"
                step="0.1"
                value={settings.temperature}
                onChange={(event) => updateSetting("temperature", event.target.value)}
              />
            </label>
            <label>
              批量大小
              <input
                type="number"
                min="1"
                max="100"
                value={settings.batch_size}
                onChange={(event) => updateSetting("batch_size", event.target.value)}
              />
            </label>
            <label>
              请求超时
              <input
                type="number"
                min="5"
                max="600"
                value={settings.request_timeout}
                onChange={(event) => updateSetting("request_timeout", event.target.value)}
              />
            </label>
          </div>
          <label className="prompt-field">
            系统提示词
            <textarea
              value={settings.system_prompt}
              onChange={(event) => updateSetting("system_prompt", event.target.value)}
            />
          </label>
          <div className="actions">
            <button type="button" onClick={saveSettings}>
              保存设置
            </button>
          </div>
        </section>
      </section>
    </main>
  );
}
