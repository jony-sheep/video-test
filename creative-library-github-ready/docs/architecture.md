# 系统设计

## 目标

系统把“手机看到好素材”与“电脑上的创意调用”连接起来，同时把昂贵或需要人工判断的步骤隔离在可审核、可重试、可替换的边界内。

当前版本优先验证本地闭环；团队协作和跨网络上传保留同一套数据边界：

```text
云端对象存储 + PostgreSQL + 统一上传 API + 本地/云端 Worker
```

## 端到端数据流

```mermaid
flowchart TD
    Phone[手机网页或分享入口] --> API[统一上传 API]
    API --> Queue[(持久化队列)]
    Queue --> Worker[媒体 Worker]
    Worker --> Evidence[关键帧 / 接触表 / OCR / 转写]
    Evidence --> Provider[Trae 或视觉模型]
    Provider --> Fact[事实 JSON]
    Fact --> Aesthetic[审美与复现 JSON]
    Aesthetic --> Gate[Schema 与证据引用校验]
    Gate --> Draft[Obsidian 三卡草稿]
    Draft --> Human{人工审核}
    Human -->|批准| Published[正式库与双链索引]
    Human -->|退回| Draft
    Published --> Retrieval[检索与创作参考包]
```

## 数据边界

### 原始媒体

视频、图片、关键帧和模型缓存体积大，不进入 Obsidian，也不进入 Git。当前保存在本机 `data/` 与 `workbench/`，团队阶段迁移到对象存储。

### 状态与索引

当前使用文件队列和 Markdown frontmatter 验证流程。团队阶段建议使用 PostgreSQL 保存任务状态、审批记录、素材元数据和检索索引。

### 知识层

Obsidian 保存来源卡、素材卡、元素卡、项目卡和创作参考包。笔记之间使用 WikiLink 建立双向关系。

### 人工权限

AI 可以生成 `draft`，但不能设置 `approved` 或 `canonical`。审批动作只发生在 Obsidian，并由使用者完成。

## 为什么不是直接生成视频

项目第一阶段只解决“找到、理解、记录、关联、调用”。直接生成视频会同时引入模型稳定性、版权、镜头一致性、配音、剪辑和成本问题，反而无法验证素材库本身是否有效。

## 团队化演进

1. 手机或桌面客户端直接向对象存储申请分片上传。
2. 上传完成后写入 PostgreSQL 任务表。
3. Worker 从任务表领取任务，并把证据文件写入对象存储。
4. 视觉分析采用提供商适配层，输出统一 Schema。
5. 人工审批写入不可变审计记录。
6. Obsidian 继续作为知识阅读与编辑界面，PostgreSQL 作为团队查询与状态事实源。

## 主要风险与措施

| 风险 | 措施 |
|---|---|
| 模型把推测写成事实 | 两级 Prompt、证据 ID、时间码与 Schema 校验 |
| 视频版权不清 | 保留来源和收藏理由，公开使用前人工确认授权 |
| 大文件上传中断 | 分片上传、断点续传、内容哈希去重 |
| 任务重复处理 | 幂等任务 ID、状态机和失败重试上限 |
| AI 成本失控 | 先抽帧再分析、批量任务、低价值素材早过滤 |
| 团队误删或误批 | 角色权限、审批日志、软删除和备份 |
