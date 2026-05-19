import React, { useState } from "react";

const sampleTasks = [
  { name: "sample-01.mp4", status: "等待中", progress: 0 },
  { name: "sample-02.wav", status: "等待中", progress: 0 },
];

const defaultPrompt =
  "请将字幕忠实、完整地翻译为简体中文，保留语气和含义，不省略、不改写、不增删时间轴。";

const defaultSettings = {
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

type SettingsKey = keyof typeof defaultSettings;

export function App() {
  const [settings, setSettings] = useState(defaultSettings);
  const [saveStatus, setSaveStatus] = useState("尚未保存");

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

    setSaveStatus("设置已保存");
  }

  return (
    <main className="app-shell">
      <section className="toolbar">
        <div>
          <h1>日语音视频转录与翻译</h1>
          <p>批量添加媒体文件，生成日语字幕并翻译为简体中文。</p>
        </div>
        <button type="button">添加文件</button>
      </section>

      <section className="workspace">
        <aside className="panel">
          <h2>任务队列</h2>
          <div className="task-list">
            {sampleTasks.map((task) => (
              <article className="task-item" key={task.name}>
                <strong>{task.name}</strong>
                <span>{task.status}</span>
                <progress value={task.progress} max={100} />
              </article>
            ))}
          </div>
          <div className="actions">
            <button type="button">开始队列</button>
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
          <div className="subtitle-row">
            <span>00:00:01,200</span>
            <span>こんにちは</span>
            <span>你好</span>
          </div>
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
