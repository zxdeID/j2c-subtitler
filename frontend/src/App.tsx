import React from "react";

const sampleTasks = [
  { name: "sample-01.mp4", status: "等待中", progress: 0 },
  { name: "sample-02.wav", status: "等待中", progress: 0 },
];

export function App() {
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
          <h2>翻译设置</h2>
          <label>
            翻译引擎
            <select defaultValue="openai-compatible">
              <option value="openai-compatible">OpenAI 兼容接口</option>
              <option value="ollama">Ollama 本地模型</option>
              <option value="deepseek">DeepSeek</option>
            </select>
          </label>
          <label>
            系统提示词
            <textarea defaultValue="请将字幕忠实、完整地翻译为简体中文，保留语气和含义，不增删时间轴。" />
          </label>
        </section>
      </section>
    </main>
  );
}
