---
id: PRO-{{YYYYMMDD}}-{{NNN}}
type: pro_approval
schema_version: "1.0"
status: pending
material_id: "MAT-{{YYYYMMDD}}-{{NNN}}"
requested_at: "{{ISO-8601}}"
requested_by: "worker"
request_reason: "{{具体升级原因}}"
flash_result_ref: "{{Flash 结果文件或数据库记录}}"
evidence_hash: "{{证据包哈希}}"
model_family: "Gemini Pro"
estimated_cost: 0
currency: CNY
budget_cap: 0
approval_scope: single_item
batch_id: ""
approved_by: ""
approved_at: ""
expires_at: ""
decision: pending
decision_note: ""
pro_call_count: 0
---

# Gemini Pro 审批请求

## 素材信息

- 素材卡：[[MAT-{{YYYYMMDD}}-{{NNN}}|{{素材标题}}]]
- 来源片段：{{时间范围}}
- Flash 置信度：{{0.00}}

## 升级原因

- {{正文是否属于低置信度、文字密集、运动不清、证据冲突或候选主元素过多。}}

## 费用与范围

- 预计单次费用：{{金额}} {{币种}}
- 单条预算上限：{{金额}} {{币种}}
- 本次审批范围：{{单条/批次}}
- 批准有效期：{{ISO-8601}}

## 人工决定

- [ ] 批准调用一次 Gemini Pro
- [ ] 不批准，使用 Flash 结果进入人工审核
- [ ] 不批准，退回重新提取证据
- [ ] 暂缓

审批人：

审批说明：

## 执行记录

- 实际调用时间：
- 实际费用：
- 模型版本：
- 调用结果：
- 是否仍需人工审核：是

