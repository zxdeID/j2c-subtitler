# Translate Flow

> 日语音视频自动转录与翻译工具 —— 批量导入日语音频或视频，生成日语字幕并翻译为简体中文。

## 功能特性

- **批量处理** —— 同时添加多个音视频文件，后台依次转录与翻译
- **本地语音识别** —— 支持 faster-whisper 和 openai-whisper 两种后端，数据不出本机
- **灵活翻译接口** —— 兼容 OpenAI、DeepSeek、Ollama 等任何 OpenAI 兼容 API
- **可调识别质量** —— 快速 / 均衡 / 高质量三档预设，也可手动微调模型、Beam Size、VAD 等参数
- **字幕预览与导出** —— 界面内预览日语原文与中文翻译，一键导出 SRT 文件
- **一键启动** —— 双击 `start.bat` 即可自动检查环境、安装依赖、构建前端并启动桌面应用
- **中文界面** —— 全中文 Electron + React 桌面界面，无需命令行操作

## 工作流程

```
添加音视频文件
       │
       ▼
  Whisper 语音识别 ──→ 生成日语 SRT 字幕（*.ja.srt）
       │
       ▼
  大模型批量翻译  ──→ 生成中文 SRT 字幕（*.zh-Hans.srt）
       │
       ▼
  界面预览 & 导出字幕文件
```

## 快速开始

### 环境要求

| 依赖 | 版本要求 | 说明 |
|------|---------|------|
| [Node.js](https://nodejs.org/) | 18+ | 前端构建与 Electron 运行时 |
| [Python](https://www.python.org/) | 3.9+ | 后端服务与语音识别 |
| [FFmpeg](https://ffmpeg.org/download.html) | — | 音视频解码，需加入系统 PATH |
| Whisper 后端 | 任选一个 | faster-whisper 或 openai-whisper（见下方安装说明） |

> **Windows 安装 FFmpeg**：从 [ffmpeg.org](https://ffmpeg.org/download.html) 下载解压后，将 `bin` 目录添加到系统环境变量 PATH 中。在终端运行 `ffmpeg -version` 验证是否可用。

### 安装步骤

1. **克隆仓库**

   ```bash
   git clone https://github.com/<your-username>/translate-flow.git
   cd translate-flow
   ```

2. **安装后端依赖**

   ```bash
   pip install -r backend/requirements.txt
   ```

3. **安装 Whisper 后端（至少选一个）**

   ```powershell
   # 推荐：faster-whisper（速度更快，显存占用更低）
   pip install -r backend/requirements-faster-whisper.txt

   # 或者：openai-whisper
   pip install -r backend/requirements-openai-whisper.txt
   ```

   应用会优先使用 faster-whisper；如果未安装，但安装了 openai-whisper，则自动回退到普通 Whisper。

4. **启动应用**

   在项目根目录双击 `start.bat`，或手动运行：

   ```bash
   npm start
   ```

   启动脚本会自动检查 Node.js 和 Python，安装前端依赖，构建前端页面，启动后端服务，并打开 Electron 桌面窗口。

## 使用说明

### 翻译 API 配置

在界面底部的"翻译设置"中填写：

| 字段 | 说明 | 示例 |
|------|------|------|
| 翻译引擎 | 选择 API 类型 | OpenAI 兼容接口 / Ollama / DeepSeek |
| Base URL | API 地址 | `https://api.openai.com/v1` 或 `http://127.0.0.1:11434/v1` |
| API Key | 密钥 | 本地模型可留空 |
| 模型名称 | 模型标识 | `gpt-4.1-mini` / `deepseek-chat` / `qwen2.5` |
| 目标语言 | 翻译目标 | 简体中文 |
| 温度 | 生成随机性 | 建议设为 0.2 |
| 批量大小 | 每次翻译条数 | 默认 20 |
| 请求超时 | 秒 | 默认 120 |
| 系统提示词 | 翻译指令 | 默认已内置，可自定义 |

点击"保存设置"后，配置会写入本地 `data/config.json`，下次启动时自动读取并回填。

### 识别质量建议

图形界面的"识别设置"可以调整 Whisper 后端、模型大小、识别模式、Beam Size、VAD 过滤和日语识别提示词。

- **速度优先**：选择 `base`，适合快速预览，但日语低声、口语和背景音场景容易漏词
- **均衡默认**：选择 `small`，Beam Size 为 5，适合多数普通视频
- **质量优先**：选择 `medium` 或 `large-v3`，适合 ASMR、低声耳语、噪声较多或台词密集的视频，首次使用会下载更大的模型

如果转录文本已经错漏较多，翻译质量也会被拖低。建议先提高识别模型大小，再重新生成字幕。

### 支持的媒体格式

| 视频 | 音频 |
|------|------|
| mp4, mkv, mov, avi | mp3, wav, m4a, flac, aac |

### 输出文件说明

转录完成后，字幕文件自动保存在源媒体文件同目录下：

```
视频目录/
├── example.mp4
├── example.ja.srt          ← 日语原文字幕
└── example.zh-Hans.srt     ← 中文翻译字幕
```

在界面中点击"导出日语 SRT"或"导出中文 SRT"可将字幕另存到指定位置。

## 开发指南

### 项目结构

```
translate-flow/
├── frontend/                  # React 前端应用
│   └── src/
│       └── App.tsx            # 主应用组件
├── backend/                   # Python 后端服务
│   └── app/
│       ├── main.py            # API 路由与应用入口
│       ├── server.py          # HTTP 服务器（端口 8765）
│       ├── config/            # 配置管理
│       ├── tasks/             # 任务队列与执行
│       ├── subtitles/         # SRT 解析与序列化
│       └── translation/       # 翻译服务封装
├── desktop/                   # Electron 桌面壳
│   └── main/
│       ├── main.js            # 主进程
│       └── preload.js         # 预加载脚本
├── scripts/                   # 构建与启动脚本
├── data/                      # 用户配置存储（已 gitignore）
└── start.bat                  # Windows 一键启动
```

### 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | React 18 + TypeScript + Vite |
| 后端 | Python 3 + FastAPI + Uvicorn |
| 桌面 | Electron 33 |
| 语音识别 | faster-whisper / openai-whisper |
| 翻译 | OpenAI 兼容 API |

### 本地开发

```bash
# 安装依赖
npm install
cd frontend && npm install && cd ..

# 启动开发模式（前端热更新 + Electron）
npm run dev
```

开发模式下，前端 Vite 开发服务器运行在 `http://127.0.0.1:5173`，后端需单独启动：

```bash
python -m backend.app.server
```

### 可用脚本

| 命令 | 说明 |
|------|------|
| `npm run dev` | 启动开发模式（前端 + Electron） |
| `npm run build` | 构建前端生产版本 |
| `npm start` | 构建前端并启动 Electron 桌面应用 |

## 常见问题

<details>
<summary>启动时提示 "Node.js was not found"</summary>

需要安装 Node.js 18 或更高版本，从 [nodejs.org](https://nodejs.org/) 下载安装后重启终端。
</details>

<details>
<summary>启动时提示 "Python was not found"</summary>

需要安装 Python 3.9+，从 [python.org](https://www.python.org/) 下载安装。安装时请勾选"Add Python to PATH"。
</details>

<details>
<summary>转录报错或没有声音</summary>

确认已安装 FFmpeg 并加入系统 PATH。在终端运行 `ffmpeg -version` 验证。Whisper 依赖 FFmpeg 进行音视频解码。
</details>

<details>
<summary>翻译 API 报错</summary>

- 检查 Base URL 是否正确，需包含 `/v1` 后缀
- 检查 API Key 是否有效
- 本地 Ollama 模型需先运行 `ollama serve`
- 请求超时时间过短可能导致中断，建议设为 120 秒以上
</details>

<details>
<summary>首次运行转录很慢</summary>

首次使用某个模型时，Whisper 需要下载模型文件（base 约 150MB，large-v3 约 3GB）。下载完成后后续使用会直接加载本地模型。建议先使用 `small` 模型测试流程。
</details>

## 贡献

欢迎提交 Issue 和 Pull Request。

## 开源协议

[MIT](LICENSE)
