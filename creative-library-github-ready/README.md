# 灵感经纬｜创意素材图书馆

灵感经纬是一套**本地优先的创意视频素材库**。它把手机里收藏的短视频或图片变成有证据、可审核、可检索、可复现的创作资产。

核心目标不是让 AI 直接生成视频，而是把真实素材中的构图、色彩、节奏、叙事和制作方法结构化，形成后续创作可以反复调用的资料库。

[观看 40 秒项目演示](https://www.bilibili.com/video/BV1rdkmzbEcA) · [查看可部署的演示页](docs/index.html) · [系统设计](docs/architecture.md)

## 当前已经打通

- 手机或电脑浏览器把视频、图片和“为什么收藏”上传到统一收件 API。
- 上传任务进入持久化队列，电脑短暂离线后仍可继续处理。
- 自动提取关键帧、接触表、媒体元数据和 OCR 证据。
- Trae 或其他视觉模型按两级 Prompt 工作：先提取可验证事实，再分析审美与复现方法。
- 事实 JSON 和审美 JSON 均通过 Schema 与证据引用校验。
- 程序生成 Obsidian 来源卡、素材卡和元素卡草稿，双链关联后等待人工审核。
- 人工批准后发布，自动生成总索引；可按创作需求检索并生成带出处的参考包。

项目已使用真实视频完成端到端验证，并有 11 项自动测试覆盖队列、上传、抽帧、Schema、渲染、发布和检索。

## 工作流

```mermaid
flowchart LR
    A[手机刷到素材] --> B[手机网页 / 分享入口]
    B --> C[统一上传 API]
    C --> D[持久化任务队列]
    D --> E[关键帧 / 接触表 / OCR]
    E --> F[Trae 或视觉模型]
    F --> G[事实 JSON]
    G --> H[审美与复现 JSON]
    H --> I[Schema + 证据校验]
    I --> J[Obsidian 三卡草稿]
    J --> K{人工审核}
    K -->|通过| L[正式素材库]
    K -->|退回| J
    L --> M[检索 / 创作参考包]
```

### 三卡结构

| 卡片 | 记录内容 | 作用 |
|---|---|---|
| 来源卡 | 原始平台、创作者、收藏理由、文件证据 | 保留出处与素材权利边界 |
| 素材卡 | 片段摘要、主元素、辅助元素、审美参数 | 以片段为单位复用具体素材 |
| 元素卡 | 可复现的构图、色彩、节奏、叙事和检查清单 | 跨素材建立创作方法之间的关联 |

AI 只能生成草稿。`approved` 和 `canonical` 状态必须由人工在 Obsidian 中确认。

## Trae 的职责

Trae 在本项目中承担视觉事实提取和审美分析，不负责运行时编排、文件管理或最终审核。

1. 只读取关键帧、时间码、OCR 和转写证据。
2. 第一阶段只输出直接可见的事实，无法确认的内容写入 `unknowns`。
3. 第二阶段只基于已验证事实分析构图、色彩、节奏、叙事和复现方法。
4. 输出严格 JSON，由程序校验后才能进入 Obsidian。

视觉提供商保持可替换。Gemini、Qwen-VL 或其他支持图像输入的模型可以在不改变素材卡结构的前提下接入。

## 快速开始

要求：

- Windows 10/11
- Python 3.12
- Git
- Obsidian
- FFmpeg / FFprobe，并加入 `PATH`

```powershell
git clone <your-repository-url>
cd creative-library-github-ready
.\scripts\setup.ps1
.\scripts\run.cmd doctor
.\scripts\run.cmd init
```

如果在 PowerShell 中运行脚本被策略阻止，可先执行：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
```

安装完整的本地 OCR、语音识别和服务器依赖：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install-ai-deps.ps1
```

RapidOCR 是当前验证过的默认 OCR。PaddleOCR 和 Faster-Whisper 为可选能力；模型下载失败时，系统会明确记录缺失，不编造音频或文字证据。

## 本地处理

```powershell
# 摄入一个本地视频或图片
.\scripts\run.cmd ingest "D:\path\video.mp4" --title "视频标题" --why "收藏理由" --platform "小红书"

# 提取 OCR 和转写
.\scripts\run.cmd enrich workbench\01-evidence\ING-...

# 准备 Trae 分析包
.\scripts\run.cmd prepare-trea workbench\01-evidence\ING-...

# 校验分析结果
.\scripts\run.cmd validate workbench\02-analysis\trae-out\ING-...\fact-extraction.json --kind fact
.\scripts\run.cmd validate workbench\02-analysis\trae-out\ING-...\aesthetic-analysis.json --kind aesthetic

# 渲染到 Obsidian 的 00-inbox
.\scripts\run.cmd render workbench\01-evidence\ING-... workbench\02-analysis\trae-out\ING-...\aesthetic-analysis.json
```

人工审核完成后：

```powershell
.\scripts\run.cmd status
.\scripts\run.cmd publish
.\scripts\run.cmd search "冬日 雪景 蒙太奇"
.\scripts\run.cmd brief "做一条有电影感的城市夜游开场"
```

## 手机上传

```powershell
.\scripts\run.cmd serve --host 0.0.0.0 --port 8787
```

手机与电脑在同一局域网时，访问：

```text
http://<电脑局域网 IP>:8787/upload
```

首次启动会生成 `data/server-token.txt`。手机页面需要填写该令牌。详细协议见 [上传 API](app/docs/upload-api.md)。

当前版本只实现了同一局域网内的网页上传。跨网络收件仍需要部署云端对象存储、统一上传 API 和 Worker；草图见 [系统设计](docs/architecture.md)。

## 测试

```powershell
.\.venv\Scripts\python.exe -m pytest app\tests -q
```

测试不依赖真实模型权重，不会上传或修改你的 Obsidian Vault。

## 数据与安全

仓库只包含源码、Schema、模板、测试和经过脱敏的演示图，不包含：

- 原始视频或用户素材
- 真实 Obsidian Vault
- 上传令牌、API Key 或账号凭据
- 模型权重、运行队列或任务历史
- 录屏和大型媒体文件

这些路径已被 `.gitignore` 排除：

```text
data/  workbench/  vault/  logs/  backups/  outputs/
```

本地 API 当前使用 HTTP 和 Bearer Token，只适合可信局域网测试。不要直接暴露到公网。公网部署必须增加 HTTPS、对象存储签名、速率限制、审计日志和更严格的设备授权。

## 已知限制

- Android 和 iPhone 原生分享扩展尚未实现，目前使用手机网页上传。
- 跨网络上传仍是规划项，尚未部署云端收件入口。
- PostgreSQL 状态库和向量检索仍属于后续阶段，当前使用本地 JSON 队列与关键词检索。
- Trae 桥接依赖外部 MCP 包，且 Trae 需要主动轮询任务。
- 视觉分析质量取决于关键帧覆盖与模型能力，必须保留人工审核。
- 语音识别模型较大，首次下载可能受网络和账号配额影响。
- 项目尚未附开源许可证；公开复用前请先确定许可证类型。

## 目录

```text
app/                 Python 核心、CLI、Schema、模板和测试
bridge/              Codex ↔ Trae 文件任务桥
scripts/             Windows 启动、依赖和防火墙脚本
docs/                架构说明、演示页与静态资源
.github/workflows/   GitHub Actions 测试
```

## 设计原则

1. 证据先于解释：没有证据的内容写为未知。
2. 结构先于供应商：视觉模型可以替换，卡片结构保持稳定。
3. AI 草稿与人工批准分离。
4. 原始媒体与知识笔记分离。
5. 以片段为单位记录，以双链建立跨素材关系。
6. 输出创作方法与参考包，不直接冒充成品视频。
