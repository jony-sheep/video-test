---
id: MAT-{{YYYYMMDD}}-{{NNN}}
type: material
schema_version: "1.0"
status: draft
title: "{{片段标题}}"
source_id: "SRC-{{YYYYMMDD}}-{{NNN}}"
segment_start: "{{HH:MM:SS.mmm}}"
segment_end: "{{HH:MM:SS.mmm}}"
frame_refs:
  - "{{F001}}"
contact_sheet: "{{_assets/contact-sheets/...}}"
user_why: "{{用户收藏理由}}"
primary_element_id: "ELE-{{YYYYMMDD}}-{{NNN}}"
secondary_element_ids: []
domains: []
stages: []
rights_status: unknown
confidence: 0.0
model_versions: []
prompt_version: "gemini-v0.1"
reviewed_at: ""
reviewed_by: ""
related_material_ids: []
---

# {{片段标题}}

> 来源：[[SRC-{{YYYYMMDD}}-{{NNN}}|{{来源卡标题}}]]
> 片段：{{HH:MM:SS.mmm}}–{{HH:MM:SS.mmm}}

## 我为什么收藏

{{用户最初填写的收藏理由。AI 不得覆盖。}}

## 关键证据

![[{{_assets/contact-sheets/contact-sheet-file}}]]

| 证据编号 | 帧或时间码 | 可观察内容 |
|---|---|---|
| FACT-001 | F001 / 00:03.200 |  |

## 画面事实

- {{只记录能够从关键帧、时间码、转写或 OCR 中确认的内容。}}

## 审美解释

- {{明确标注为解释，并说明依据哪个事实。}}

## 主元素

主元素：[[ELE-{{YYYYMMDD}}-{{NNN}}|{{主元素标题}}]]

{{说明为什么它是这段画面的主要可复用元素，以及移除此元素后视觉身份会怎样变化。}}

## 辅助元素

- {{最多两个。没有则写“无”。}}

## 复现所需条件

- 必要素材：
- 必要工具：
- 固定条件：
- 可变条件：

## 可复用场景

- {{适合的视频、海报、PPT 或写作场景。}}

## 不适用场景

- {{可能失效、违和或侵犯他人视觉身份的场景。}}

## 关系候选

- [[{{候选元素}}]] — `pairs_with`：{{为什么可能有关联，需人工确认。}}

## 审核记录

- 事实是否有证据：
- 主元素是否准确：
- 复现条件是否充分：
- 权利状态是否确认：
- 结论：`draft / needs_review / approved / archived`

