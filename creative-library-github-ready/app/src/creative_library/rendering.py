from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from creative_library.config import ProjectConfig
from creative_library.ids import deterministic_id, safe_filename
from creative_library.jsonio import load_json, write_text
from creative_library.validation import validate_pair

def _quote(value: Any) -> str:
    return json.dumps("" if value is None else str(value), ensure_ascii=False)

def _escape_table(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")

def _parameter_lines(values: list[dict[str, Any]]) -> str:
    if not values:
        return "- 无明确固定参数"
    result = []
    for item in values:
        unit = f" {item.get('unit', '')}" if item.get("unit") else ""
        result.append(f"- {item.get('name')}: {item.get('value')}{unit}")
    return "\n".join(result)

def _fact_evidence(item: dict[str, Any]) -> str:
    evidence = item.get("evidence", {})
    parts: list[str] = []
    if evidence.get("frame_refs"):
        parts.append("帧 " + ", ".join(evidence["frame_refs"]))
    if evidence.get("time_ranges"):
        ranges = [
            f"{entry.get('start_seconds')}–{entry.get('end_seconds')}s"
            for entry in evidence["time_ranges"]
        ]
        parts.append("时间 " + ", ".join(ranges))
    if evidence.get("transcript_refs"):
        parts.append("转写 " + ", ".join(evidence["transcript_refs"]))
    if evidence.get("ocr_refs"):
        parts.append("OCR " + ", ".join(evidence["ocr_refs"]))
    return "；".join(parts) or "未提供"

def _render_element(element: dict[str, Any], element_id: str, material_id: str, material_title: str) -> str:
    method = "\n".join(f"{index}. {step}" for index, step in enumerate(element["method"], start=1))
    checks = "\n".join(f"- [ ] {check}" for check in element["reproduction_checks"])
    applicable = "\n".join(f"- {item}" for item in element["applicable_when"]) or "- 未明确"
    avoid = "\n".join(f"- {item}" for item in element["avoid_when"]) or "- 未明确"
    prerequisites = "\n".join(f"- {item}" for item in element["prerequisites"]) or "- 未明确"
    return f"""---
id: {element_id}
type: element
schema_version: "1.0"
status: candidate
title: {_quote(element['title'])}
aliases: []
definition: {_quote(element['definition'])}
visual_effect: {_quote(element['visual_effect'])}
domains: []
stages: []
prerequisites: []
evidence_material_ids:
  - "{material_id}"
related_element_ids: []
rights_status: reference_only
confidence: {element['confidence']}
version: 1
created_at: ""
updated_at: ""
reviewed_at: ""
reviewed_by: ""
---

# {element['title']}

## 定义

{element['definition']}

## 视觉效果

{element['visual_effect']}

## 证据素材

- [[{material_id}|{material_title}]] — 该素材提供了当前元素候选的视觉证据。

## 制作方法

{method}

## 固定参数

{_parameter_lines(element['fixed_parameters'])}

## 可变参数

{_parameter_lines(element['variable_parameters'])}

## 必要素材与工具

{prerequisites}

## 适用条件

{applicable}

## 不适用条件

{avoid}

## 复现检查清单

{checks}

## 常见失败

- 仅凭单张关键帧复现时，可能遗漏运动、转场和声音信息。
- 标注、图形或排版参数需要按照接触表中的比例重新调整。

## 使用记录

| 项目 | 用法 | 结果 | 状态 |
|---|---|---|---|
|  |  |  |  |

## 审核提醒

- Element ID 和状态由程序生成；AI 不得改为 approved。
- 人工确认后移动到 30-elements，并补充与已有元素的关系。
"""

def _render_material(
    facts: dict[str, Any],
    analysis: dict[str, Any],
    record: dict[str, Any],
    element_id: str,
    contact_sheet: str | None,
) -> str:
    fact_rows = "\n".join(
        f"| {item['id']} | {_escape_table(_fact_evidence(item))} | {_escape_table(item['statement'])} |"
        for item in facts.get("facts", [])
    ) or "| - | - | 无可验证事实 |"
    interpretations = "\n".join(
        f"- {item['statement']}（依据：{', '.join(item['based_on_fact_ids'])}；置信度：{item['confidence']}）"
        for item in analysis.get("interpretations", [])
    ) or "- 暂无审美解释"
    related = "\n".join(
        f"- {item['suggested_title']} — {item['relation']}：{item['reason']}"
        for item in analysis.get("related_element_candidates", [])
    ) or "- 暂无候选关联"
    unknowns = "\n".join(
        f"- {item}"
        for item in list(facts.get("unknowns", [])) + list(analysis.get("unknowns", []))
    ) or "- 无明确未知项"
    review_flags = ", ".join(analysis.get("review_flags", [])) or "none"
    pro_reasons = "\n".join(
        f"- {item}" for item in analysis.get("pro_review_reasons", [])
    ) or "- 无高级模型复核请求"
    secondary_elements = "\n".join(
        f"- {item['title']}：{item['visual_effect']}"
        for item in analysis.get("secondary_elements", [])
    ) or "- 无"
    audio_status = "transcribed" if record.get("transcript") else "missing"
    element = analysis["primary_element"]
    embed = f"![[{contact_sheet}]]" if contact_sheet else "> 暂无接触表"
    frame_refs = sorted({
        ref
        for fact in facts.get("facts", [])
        for ref in fact.get("evidence", {}).get("frame_refs", [])
    })
    frame_yaml = "[" + ", ".join(_quote(ref) for ref in frame_refs) + "]"
    return f"""---
id: {record['material_id']}
type: material
schema_version: "1.0"
status: needs_review
title: {_quote(element['title'])}
source_id: {record['source_id']}
segment_start: {_quote(record.get('segment_start_seconds', 0))}
segment_end: {_quote(record.get('segment_end_seconds', 0))}
frame_refs: {frame_yaml}
contact_sheet: {_quote(contact_sheet or '')}
user_why: {_quote(record.get('user_why', ''))}
primary_element_id: {element_id}
secondary_element_ids: []
domains: []
stages: []
rights_status: reference_only
confidence: {element['confidence']}
model_versions: []
prompt_version: "visual-two-stage-v0.1"
reviewed_at: ""
reviewed_by: ""
related_material_ids: []
audio_status: {_quote(audio_status)}
needs_pro_review: {str(bool(analysis.get('needs_pro_review', False))).lower()}
review_flags: {_quote(review_flags)}
---

# {element['title']}

> 来源：[[{record['source_id']}|{record['title']}]]

## 我为什么收藏

{record.get('user_why', '')}

## 关键证据

{embed}

| 证据编号 | 帧或时间码 | 可观察内容 |
|---|---|---|
{fact_rows}

## 审美解释

{interpretations}

## 音频证据

- 状态：{audio_status}
- 说明：{"已有转写，请结合转写审核。" if audio_status == "transcribed" else "尚无语音转写，AI 不得推断人声、音乐或环境声。"}

## 主元素

主元素：[[{element_id}|{element['title']}]]

{element['visual_effect']}

## 辅助元素

{secondary_elements}

## 复现所需条件

### 制作方法

{chr(10).join(f"- {step}" for step in element['method'])}

### 固定参数

{_parameter_lines(element['fixed_parameters'])}

### 可变参数

{_parameter_lines(element['variable_parameters'])}

## 关系候选

{related}

## 待确认项

{unknowns}

## AI 复核提示

- 是否需要高级模型复核：{"是" if analysis.get("needs_pro_review") else "否"}
- 标记：{review_flags}

{pro_reasons}

## 审核记录

- 事实是否有证据：
- 主元素是否准确：
- 复现条件是否充分：
- 权利状态是否确认：
- 结论：needs_review
"""

def render_from_paths(
    config: ProjectConfig,
    evidence_dir: str | Path,
    analysis_path: str | Path,
    *,
    facts_path: str | Path | None = None,
    force: bool = False,
) -> dict[str, str]:
    config.ensure_layout()
    evidence_directory = Path(evidence_dir).resolve()
    record = load_json(evidence_directory / "evidence.json")
    record.update(load_json(config.data_dir / "intake" / record["ingest_id"] / "intake.json"))
    fact_path = Path(facts_path) if facts_path else evidence_directory / "fact-extraction.json"
    facts, analysis = validate_pair(
        fact_path,
        analysis_path,
        config.resources_dir,
        evidence_path=evidence_directory / "evidence.json",
    )
    if analysis.get("outcome") != "ok" or not analysis.get("primary_element"):
        raise ValueError("Analysis outcome is not reproducible; keep it in review instead of rendering cards")
    element = analysis["primary_element"]
    element_id = deterministic_id("ELE", f"{record['material_id']}:{element['title']}")
    material_id = record["material_id"]
    for canonical_dir in (config.vault_dir / "20-materials", config.vault_dir / "30-elements"):
        for path in canonical_dir.glob(f"{element_id}*"):
            raise FileExistsError(f"Canonical card already exists: {path}")

    contact_sheet = None
    source_sheet = evidence_directory / "contact-sheet.jpg"
    if source_sheet.exists():
        sheet_name = f"{material_id}.jpg"
        target = config.vault_dir / "_assets" / "contact-sheets" / sheet_name
        shutil.copy2(source_sheet, target)
        contact_sheet = f"_assets/contact-sheets/{sheet_name}"

    inbox = config.vault_dir / "00-inbox"
    material_path = inbox / f"{material_id} {safe_filename(element['title'])}.md"
    element_path = inbox / f"{element_id} {safe_filename(element['title'])}.md"
    if not force and material_path.exists():
        raise FileExistsError(f"Draft already exists: {material_path}; use --force to replace it")
    write_text(material_path, _render_material(facts, analysis, record, element_id, contact_sheet))
    write_text(element_path, _render_element(element, element_id, material_id, element["title"]))
    return {
        "material": str(material_path),
        "element": str(element_path),
        "element_id": element_id,
    }
