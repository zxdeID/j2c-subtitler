# 日语音视频转录与翻译工具

这是一个 Windows 桌面工具，用于批量导入日语音频或视频，生成日语字幕，并翻译为简体中文。

## 一键启动

在项目根目录双击：

```text
start.bat
```

启动脚本会自动检查 Node.js 和 Python，安装缺失的前端依赖，构建前端页面，启动本地后端服务，并打开 Electron 桌面应用。

## 大模型 API 设置

在界面底部的“翻译设置”中填写：

- 翻译引擎
- Base URL
- API Key
- 模型名称
- 目标语言
- 温度
- 批量大小
- 请求超时
- 系统提示词

点击“保存设置”后，配置会写入本地 `data/config.json`。下次启动应用时会自动读取并回填，不需要重复输入。

## 可选 ASR 后端

真实转录需要至少安装一种 Whisper 后端。`faster-whisper` 不是必选项，普通 `openai-whisper` 也可以。

安装 faster-whisper：

```powershell
pip install -r backend\requirements-faster-whisper.txt
```

安装普通 OpenAI Whisper：

```powershell
pip install -r backend\requirements-openai-whisper.txt
```

应用会优先使用 `faster-whisper`；如果没有安装它，但安装了 `openai-whisper`，则使用普通 Whisper。

## 识别质量建议

图形界面的“识别设置”可以调整 Whisper 后端、模型大小、识别模式、Beam Size、VAD 过滤和日语识别提示词。

- 速度优先：选择 `base`，适合快速预览，但日语低声、口语和背景音场景容易漏词。
- 均衡默认：选择 `small`，Beam Size 为 `5`，适合多数普通视频。
- 质量优先：选择 `medium` 或 `large-v3`，适合 ASMR、低声耳语、噪声较多或台词密集的视频，首次使用会下载更大的模型。

如果转录文本已经错漏较多，翻译质量也会被拖低。建议先提高识别模型大小，再重新生成字幕。

## 当前状态

已完成：

- Electron + React 中文界面
- Windows 一键启动脚本
- 批量添加媒体任务
- 翻译设置持久化保存和启动回填
- SRT 解析与序列化
- 时间轴保持的翻译服务基础
- OpenAI-compatible 翻译接口封装
- Whisper 后端可选检测
- 完整音视频转录执行链路
- 自动翻译生成中文字幕文件
- 字幕预览与保存的完整闭环

## 使用前准备

真实转录需要在本机安装 FFmpeg，并至少安装一种 Whisper 后端：

- `faster-whisper`
- `openai-whisper`

首次使用大模型厂商接口时，请在图形界面的“翻译设置”中填写 Base URL、API Key、模型名称、目标语言、温度、批量大小、请求超时和系统提示词。点击“保存设置”后，配置会写入 `data/config.json`，下次启动会自动回填，不需要重复输入。
