# video_trans

音视频转文字工具集。针对**低配置、无 GPU** 的本机环境设计，全程本地 CPU 解码，不依赖云 API，不产生 token/调用费用。

## 脚本一览

| 脚本 | 输入 | 转写引擎 | 输出格式 |
|------|------|----------|----------|
| `transcribe.py` | 本地媒体文件 | faster-whisper | `[HH:MM:SS - HH:MM:SS] 文本` |
| `transcribe_vosk.py` | 本地媒体文件 | Vosk | `[序号] 文本` |
| `transcribe_url.py` | 视频链接 | yt-dlp + faster-whisper | `[HH:MM:SS - HH:MM:SS] 文本`（自动语言检测） |

## 设计思路

### 为什么从视频链接尽量只取音频

用 yt-dlp 的 `format: bestaudio/best` 优先下载纯音频流。若平台提供纯音频轨（如 YouTube 的 audio-only 格式），可在源头削减绝大部分带宽与磁盘占用——视频流通常是音频的几十倍体积。若平台只提供带画面的视频（如微博），则下载较小分辨率的视频，由 faster-whisper 内部提取音频轨。这样做的目的正是**尽量少耗费资源与带宽**，同时下游转写本就不需要画面。

### 两个本地转写脚本怎么选

`transcribe.py`（faster-whisper）和 `transcribe_vosk.py`（Vosk）都转写本地媒体文件，区别如下：

| 维度 | `transcribe.py`（faster-whisper） | `transcribe_vosk.py`（Vosk） |
|------|-----------------------------------|------------------------------|
| 语言 | 自动检测普通话/英语/粤语 | 单语言（取决于加载的模型） |
| 速度 | CPU int8，较慢 | 流式解码，最快 |
| 时间戳 | 有 `[HH:MM:SS - HH:MM:SS]` | 无，仅序号 |
| 准确率 | small 模型多语种表现好 | 小模型中文一般，可换大模型 |
| 模型 | Whisper 模型首次自动下载 | 需手动下载放置到 `models/` |

**选择建议：**
- 只转中文、要最快速度、不需要时间戳 → **Vosk**（`transcribe_vosk.py`）
- 需要多语种自动识别，或需要时间戳 → **faster-whisper**（`transcribe.py`）

## 用法

以下命令均用 `.venv/bin/python` 运行（项目自带虚拟环境）。

### 通用命令形式

```bash
# 从视频链接转写
.venv/bin/python transcribe_url.py <url> <output.txt> [--model <模型>] [--language <zh|en|yue>]

# 从本地文件转写（faster-whisper）
.venv/bin/python transcribe.py <input.mp4> <output.txt> [--model <模型>] [--language <zh|en|yue>]

# 从本地文件转写（Vosk，需指定模型目录）
.venv/bin/python transcribe_vosk.py <input.mp4> <output.txt> <model_dir>
```

### 最简单用法

```bash
# 转写一个微博视频（自动检测语言）
.venv/bin/python transcribe_url.py "https://video.weibo.com/show?fid=1034:5300255835750421" transcripts/result.txt

# 转写本地视频文件（默认中文）
.venv/bin/python transcribe.py downloads/video.mp4 transcripts/result.txt

# 用 Vosk 转写本地视频文件
.venv/bin/python transcribe_vosk.py downloads/video.mp4 transcripts/result.txt models/vosk-model-small-cn-0.22
```

输出文件开头会记录来源、模型、检测到的语言及置信度，之后逐段给出文本：

```
# source: https://video.weibo.com/show?fid=1034:5300255835750421
# model: small
# detected_language: zh
# language_probability: 0.9995

[00:00:00 - 00:00:02] 大家如果说你将来在社会上混
[00:00:02 - 00:00:04] 一定要认识以下三种人
```

### 进阶用法

**场景 1：手动指定语言**

`transcribe_url.py` 默认自动检测；`transcribe.py` 默认中文。已知语种时可手动指定以提升准确率：

```bash
.venv/bin/python transcribe_url.py "https://video.weibo.com/show?fid=1034:..." transcripts/result.txt --language zh
.venv/bin/python transcribe.py downloads/video.mp4 transcripts/result.txt --language en
```

**场景 2：切换更大的 Whisper 模型**

默认 `small`，粤语或嘈杂音频准确率不足时可换 `medium`（约 1.5G，更慢但更准）：

```bash
.venv/bin/python transcribe_url.py "https://..." transcripts/result.txt --model medium
```

**场景 3：已知中文且需要最快速度**

用 Vosk（仅中文，输出无时间戳，但速度最快）：

```bash
.venv/bin/python transcribe_vosk.py downloads/video.mp4 transcripts/result.txt models/vosk-model-small-cn-0.22
```

## 目录结构

```
video_trans/
├── transcribe.py          # faster-whisper 本地转写
├── transcribe_vosk.py     # Vosk 本地转写
├── transcribe_url.py      # yt-dlp + faster-whisper 链接转写（自动语言检测）
├── requirements.txt       # 依赖清单（版本锁定）
├── models/                # Vosk 模型
│   └── vosk-model-small-cn-0.22/
├── transcripts/           # 转写结果输出
├── logs/                  # 运行日志
└── .venv/                 # 虚拟环境（不入库）
```

## 环境安装

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

`requirements.txt` 锁定版本如下：

```
faster-whisper==1.2.1
imageio-ffmpeg==0.6.0
vosk==0.3.45
yt-dlp==2026.6.9
```

Vosk 模型不随 pip 安装，需单独放置到 `models/vosk-model-small-cn-0.22/`（可从 [Vosk Models](https://alphacephei.com/vosk/models) 下载解压）。

## 备注

- Vosk 小模型中文准确率一般，若个别内容识别不佳可换 `vosk-model-cn-0.22`（大模型，约 1.3G），以资源换准确率。
- `transcribe_vosk.py` 输出无时间戳（仅序号）。`transcribe_url.py` 与 `transcribe.py` 输出带 `[开始-结束]` 时间戳。
