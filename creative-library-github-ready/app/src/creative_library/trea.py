from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from creative_library.config import ProjectConfig
from creative_library.jsonio import load_json, write_text

def prepare_trae_request(config: ProjectConfig, evidence_dir: str | Path) -> Path:
    directory = Path(evidence_dir)
    evidence_path = directory / "evidence.json"
    evidence = load_json(evidence_path)
    prompt_path = config.resources_dir / "prompts" / "visual-two-stage.md"
    fact_schema_path = config.resources_dir / "schemas" / "fact-extraction.schema.json"
    aesthetic_schema_path = config.resources_dir / "schemas" / "aesthetic-analysis.schema.json"
    prompt_text = prompt_path.read_text(encoding="utf-8")
    evidence_text = json.dumps(evidence, ensure_ascii=False, indent=2)
    fact_schema_text = fact_schema_path.read_text(encoding="utf-8")
    aesthetic_schema_text = aesthetic_schema_path.read_text(encoding="utf-8")
    stage_one_start = prompt_text.index("## 第一阶段：事实提取")
    stage_two_start = prompt_text.index("## 第二阶段：审美解释与主元素候选")
    stage_one_instructions = prompt_text[stage_one_start:stage_two_start].strip()
    stage_one_chat = f"""# Trae 第一阶段任务

先上传以下图片作为视觉证据：

- contact-sheet.jpg
- frames/F001.jpg 至 frames/F009.jpg

你只需要完成事实提取。不要进行审美评价，不要生成 Obsidian Markdown。
严格只输出符合下方 JSON Schema 的 JSON 对象。

{stage_one_instructions}

## 实际证据包

```json
{evidence_text}
```

## fact-extraction.schema.json

```json
{fact_schema_text}
```
"""
    request_path = directory / "trae-request.md"
    stage_one_path = directory / "trae-stage1-chat.md"
    output_dir = config.workbench_dir / "02-analysis" / "trae-out" / evidence["ingest_id"]
    frame_lines = "\n".join(
        f"- {item['frame_id']}: {item['path']} (t={item['time_seconds']})"
        for item in evidence.get("frames", [])
    ) or "- 暂无关键帧；请先安装 FFmpeg/OpenCV 或手工补充。"
    contact_sheet = evidence.get("media", {}).get("contact_sheet") or "未生成"
    text = f"""# Trae 分析任务：{evidence['ingest_id']}

## 输入文件

- 证据包：{evidence_path.as_posix()}
- 接触表：{contact_sheet}
- 提示词：{prompt_path.as_posix()}
- 事实 Schema：{fact_schema_path.as_posix()}
- 审美 Schema：{aesthetic_schema_path.as_posix()}
- 用户收藏理由：{evidence.get('user_why', '')}

## 关键帧

{frame_lines}

## 执行要求

1. 在 Trae Chat 中上传接触表和需要分析的关键帧。
2. 将本文件从“证据包 JSON”开始的内容发送给 Trae。
3. 先执行提示词的第一阶段，只输出事实提取 JSON。
4. 将第一阶段结果保存为：{output_dir.as_posix()}/fact-extraction.json
5. 再要求 Trae 执行第二阶段。
6. 将第二阶段结果保存为：{output_dir.as_posix()}/aesthetic-analysis.json
7. 不要直接生成 Obsidian Markdown，不要创建正式 ID。
8. 每条事实必须引用帧、时间、转写或 OCR 证据。
9. 主元素最多一个，辅助元素最多两个。
10. 高级模型调用必须等待人工审批。

## 证据包 JSON

```json
{evidence_text}
```

## 两级 Prompt 全文

{prompt_text}

## 事实提取 JSON Schema

```json
{fact_schema_text}
```

## 审美分析 JSON Schema

```json
{aesthetic_schema_text}
```

## 完成后运行

    python app\\run.py validate {output_dir.as_posix()}\\fact-extraction.json --kind fact
    python app\\run.py validate {output_dir.as_posix()}\\aesthetic-analysis.json --kind aesthetic --facts {directory.as_posix()}\\fact-extraction.json
    python app\\run.py render {directory.as_posix()} {output_dir.as_posix()}\\aesthetic-analysis.json
"""
    output_dir.mkdir(parents=True, exist_ok=True)
    write_text(request_path, text)
    write_text(stage_one_path, stage_one_chat)
    return request_path

def prepare_trae_stage_two(
    config: ProjectConfig,
    evidence_dir: str | Path,
    facts_path: str | Path,
) -> Path:
    directory = Path(evidence_dir).resolve()
    evidence = load_json(directory / "evidence.json")
    facts = load_json(facts_path)
    prompt_path = config.resources_dir / "prompts" / "visual-two-stage.md"
    schema_path = config.resources_dir / "schemas" / "aesthetic-analysis.schema.json"
    prompt_text = prompt_path.read_text(encoding="utf-8")
    facts_text = json.dumps(facts, ensure_ascii=False, indent=2)
    schema_text = schema_path.read_text(encoding="utf-8")
    stage_two_start = prompt_text.index("## 第二阶段：审美解释与主元素候选")
    stage_two_end = prompt_text.index("## 模型路由")
    instructions = prompt_text[stage_two_start:stage_two_end].strip()
    instruction_start = instructions.index("```text") + len("```text")
    instruction_end = instructions.find("输入：", instruction_start)
    instruction_body = instructions[instruction_start:instruction_end].strip()
    request_input = json.dumps(
        {
            "material_id": facts["material_id"],
            "user_why": evidence.get("user_why", ""),
            "validated_facts": facts,
        },
        ensure_ascii=False,
        indent=2,
    )
    output = f"""# Trae 第二阶段任务

请继续使用第一阶段已经上传的接触表和关键帧。

本轮只基于已经验证的事实进行审美解释，并提取：

- 最多一个主元素
- 最多两个辅助元素
- 最多五个候选关联

不要创建新事实，不要生成 Obsidian Markdown，不要创建正式 ID。
严格只输出符合下方 Aesthetic Schema 的 JSON。

{instruction_body}

## 实际输入

```json
{request_input}
```

## aesthetic-analysis.schema.json

```json
{schema_text}
```
"""
    destination = directory / "trae-stage2-chat.md"
    write_text(destination, output)
    return destination
