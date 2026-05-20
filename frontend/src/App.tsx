import React, { useEffect, useState } from "react";

type TaskRecord = {
  id: string;
  source_path: string;
  status: string;
  progress: number;
  stage: string;
  error: string | null;
};

type SettingsForm = {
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
    };
  }
}

const defaultPrompt =
  "请将字幕忠实、完整地翻译为简体中文，保留语气和含义，不省略、不改写、不增删时间轴。";

const defaultSettings: SettingsForm = {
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
    temperature: String(payload.temperature ?? defaultSettings.temperature),
    batch_size: String(payload.batch_size ?? defaultSettings.batch_size),
    request_timeout: String(payload.request_timeout ?? defaultSettings.request_timeout),
  } as SettingsForm;
}

export function App() {
  const [tasks, setTasks] = useState<TaskRecord[]>([]);
  const [previewRows, setPreviewRows] = useState<PreviewRow[]>([]);
  const [settings, setSettings] = useState<SettingsForm>(defaultSettings);
  const [saveStatus, setSaveStatus] = useState("正在读取设置...");
  const [taskStatus, setTaskStatus] = useState("尚未添加任务");

  useEffect(() => {
    let cancelled = false;

    async function loadSettings() {
      try {
        const response = await fetch("http://127.0.0.1:8765/api/settings");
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
          setSaveStatus("读取设置失败，请检查后端服务");
        }
      }
    }

    loadSettings();
    return () => {
      cancelled = true;
    };
  }, []);

  function updateSetting(key: SettingsKey, value: string) {
    setSettings((current) => ({ ...current, [key]: value }));
  }

  async function saveSettings() {
    setSaveStatus("正在保存...");
    const response = await fetch("http://127.0.0.1:8765/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ...settings,
        temperature: Number(settings.temperature),
        batch_size: Number(settings.batch_size),
        request_timeout: Number(settings.request_timeout),
      }),
    });

    if (!response.ok) {
      setSaveStatus("保存失败，请检查后端服务");
      return;
    }

    const payload = await response.json();
    setSettings(normalizeSettings(payload));
    setSaveStatus("设置已保存");
  }

  async function addFiles() {
    if (!window.translateFlow?.selectMediaFiles) {
      setTaskStatus("请在桌面应用中使用文件选择");
      return;
    }

    const paths = await window.translateFlow.selectMediaFiles();
    if (paths.length === 0) {
      setTaskStatus("未选择文件");
      return;
    }

    const response = await fetch("http://127.0.0.1:8765/api/tasks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ paths }),
    });

    if (!response.ok) {
      setTaskStatus("添加任务失败，请检查后端服务");
      return;
    }

    const createdTasks = (await response.json()) as TaskRecord[];
    setTasks((current) => [...current, ...createdTasks]);
    setTaskStatus(`已添加 ${createdTasks.length} 个任务`);
  }

  async function startQueue() {
    if (tasks.length === 0) {
      setTaskStatus("没有可运行的任务");
      return;
    }

    setTaskStatus("正在启动队列...");
    const response = await fetch("http://127.0.0.1:8765/api/tasks/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });

    if (!response.ok) {
      setTaskStatus("启动队列失败，请检查后端服务");
      return;
    }

    const updatedTasks = (await response.json()) as TaskRecord[];
    setTasks(updatedTasks);
    const failedCount = updatedTasks.filter((task) => task.status === "failed").length;
    setTaskStatus(failedCount > 0 ? `队列已响应，${failedCount} 个任务执行失败` : "队列已启动");
    const previewTask = updatedTasks.find((task) => task.translated_srt_path);
    if (previewTask) {
      await loadPreview(previewTask.id);
    }
  }

  async function loadPreview(taskId: string) {
    const response = await fetch("http://127.0.0.1:8765/api/tasks/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ task_id: taskId }),
    });
    if (response.ok) {
      setPreviewRows((await response.json()) as PreviewRow[]);
    }
  }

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
            {tasks.length === 0 && <p className="empty-state">还没有任务，请先添加音频或视频文件。</p>}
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
          <h2>字幕预览</h2>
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
                placeholder="云厂商密钥，本地模型可留空"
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
