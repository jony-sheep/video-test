# 视觉提供商路由

## 目标

让 Trae、Gemini、Qwen-VL 或其他视觉模型可以互相替换，而素材卡、元素卡、
JSON Schema、Obsidian 和数据库保持不变。

## 提供商配置

每个提供商至少记录：

```json
{
  "provider_name": "provider",
  "model_name": "pinned-model-version",
  "mode": "batch_api",
  "supports_image": true,
  "supports_video": false,
  "max_images_per_request": 12,
  "structured_output": "json_schema_or_prompt",
  "cost_profile": "low",
  "requires_human_approval": false
}
```

`mode` 可选：

- `batch_api`
- `trae_manual`
- `premium_review`

## 当前路由

| 优先级 | 提供商 | 模式 | 用途 |
|---|---|---|---|
| 1 | Trae 当前可用的视觉模型 | `trae_manual` | 10 条样卡的审美解释和草稿 |
| 2 | 通过官方 API 调用的视觉模型 | `batch_api` | 后续批量证据分析 |
| 3 | Gemini | `batch_api` | Gemini 恢复后的候选默认提供商 |
| 4 | 高级模型 | `premium_review` | 人工批准后的疑难复核 |

Qwen-VL、豆包视觉或其他兼容模型不改变路由规则，只替换具体模型。

## 禁止做法

- 自动点击 Trae 聊天界面处理大批量素材。
- 为不同供应商创建不同的素材卡结构。
- 将免费聊天额度视为正式 API。
- 让高级模型自动重试。
- 在没有证据哈希和审批记录时执行高级模型复核。

