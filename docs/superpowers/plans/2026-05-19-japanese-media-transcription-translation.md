# 日语音视频转录与翻译工具实现计划

## 目标

把项目推进到可一键启动、可批量添加任务、可保存大模型 API 设置，并逐步接入 Whisper 转录和字幕翻译。

## 当前技术栈

- 桌面壳：Electron
- 前端：React + Vite
- 后端：Python 本地 HTTP 服务
- 测试：Python `unittest`、Node `node:test`
- 启动：根目录 `start.bat`

## 已完成任务

### 1. 项目骨架

- 建立 Electron 主进程。
- 建立 React 中文界面。
- 建立 Python 后端服务。
- 建立 Windows 一键启动脚本。

### 2. 字幕基础能力

- 实现 SRT 解析。
- 实现 SRT 序列化。
- 用测试覆盖多行字幕、时间戳和序号保留。

### 3. 翻译基础能力

- 实现字幕段翻译服务。
- 翻译只替换正文，不改时间轴。
- 实现 OpenAI-compatible provider。

### 4. 设置保存

- 后端支持 `GET /api/settings`。
- 后端支持 `POST /api/settings`。
- 前端保存 Base URL、API Key、模型名称、温度、批量大小、请求超时和系统提示词。
- 前端启动时自动读取保存过的设置并回填。

### 5. 批量任务

- 支持 Electron 原生多选文件。
- 前端把多个文件路径提交给后端。
- 后端创建等待中的任务记录。
- “开始队列”按钮调用后端启动接口。

### 6. ASR 后端选择

- 不把 `faster-whisper` 作为必选项。
- 支持检测 `faster-whisper` 和普通 `openai-whisper`。
- 优先使用 `faster-whisper`，缺失时可使用普通 Whisper。

## 下一步计划

### 1. 完整转录执行

- 调用 Whisper 后端生成日语片段。
- 将片段写出为 `.ja.srt`。
- 把生成路径回写到任务记录。

### 2. 翻译执行

- 读取 `.ja.srt`。
- 调用用户保存的大模型 API。
- 写出 `.zh-Hans.srt`。
- 保留所有时间戳和序号。

### 3. 字幕预览

- 从任务输出中读取日语字幕和中文字幕。
- 在界面中按时间轴对齐预览。

### 4. 错误处理

- 缺少 ffmpeg 时给出明确提示。
- 缺少 Whisper 后端时提示安装 `faster-whisper` 或 `openai-whisper`。
- API 请求失败时展示模型、Base URL、HTTP 错误等信息。

## 验证命令

```powershell
python -m unittest discover backend\tests -v
npm.cmd --prefix frontend test
npm.cmd run test:startup
npm.cmd run build
```

## 提交策略

每个可验证功能独立提交。提交前必须运行相关测试和构建命令。
