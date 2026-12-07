# Creative Library App

这是灵感经纬的 Python 核心包，负责上传队列、媒体证据提取、Schema 校验、
Obsidian 卡片渲染、审核发布与检索。

完整介绍、安装步骤和手机上传说明见仓库根目录的 [README](../README.md)。

## 主要模块

- `config`：项目路径与运行时目录
- `server`：手机网页和统一上传 API
- `queueing` / `worker`：持久化任务队列
- `ingest`：媒体摄入、哈希和证据包
- `media`：关键帧和接触表
- `ocr` / `transcription` / `enrich`：OCR、转写和证据补全
- `trea`：生成 Trae 两阶段分析包
- `validation`：JSON Schema 与跨文件证据校验
- `rendering` / `vault`：Obsidian 卡片、发布和索引
- `search` / `project`：检索与创作参考包

## 直接运行

```powershell
python app\run.py --help
```

## 测试

```powershell
python -m pytest app\tests -q
```

不使用 pytest 时也可以运行：

```powershell
python -m unittest discover -s app\tests -v
```
