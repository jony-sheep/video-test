from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from creative_library.config import ProjectConfig
from creative_library.ids import new_id, now_iso, safe_filename
from creative_library.jsonio import write_text
from creative_library.search import search_published


def create_reference_pack(
    config: ProjectConfig,
    brief: str,
    *,
    limit: int = 8,
) -> dict[str, Any]:
    config.ensure_layout()
    project_id = new_id("PRJ")
    results = search_published(config, brief, limit=limit)
    materials = [item for item in results if item["type"] == "material"]
    elements = [item for item in results if item["type"] == "element"]
    lines = [
        "---",
        f"id: {project_id}",
        "type: project",
        'schema_version: "1.0"',
        "status: planning",
        f"title: {json.dumps(brief[:60], ensure_ascii=False)}",
        f'created_at: "{now_iso()}"',
        "---",
        "",
        f"# {brief[:60]}",
        "",
        "## 创作简报",
        "",
        brief,
        "",
        "## 推荐素材",
        "",
    ]
    if materials:
        for item in materials:
            stem = Path(item["path"]).stem
            lines.append(f"- [[{stem}|{item['title']}]] — 匹配度 {item['score']}：{item['snippet']}")
    else:
        lines.append("- 暂无匹配素材")
    lines.extend(["", "## 推荐元素", ""])
    if elements:
        for item in elements:
            stem = Path(item["path"]).stem
            lines.append(f"- [[{stem}|{item['title']}]] — 匹配度 {item['score']}：{item['snippet']}")
    else:
        lines.append("- 暂无匹配元素")
    lines.extend([
        "",
        "## 使用原则",
        "",
        "- 参考资料只用于提取可复现的方法，不直接复制原作品。",
        "- 优先选择已批准且权利状态允许的素材。",
        "- 复现前核对作品中的固定参数、可变参数和检查标准。",
        "",
        "## 待人工决策",
        "",
        "- 选择哪些素材与元素进入本次创意。",
        "- 是否允许外部视觉模型或 Trae 生成进一步方案。",
        "- 版权、品牌和发布平台限制。",
        "",
        "## 交给 Trae 的下一步",
        "",
        "请基于以上素材和元素，提出三套结构不同的 15–30 秒视频方案，",
        "每套必须包含参考链接、镜头顺序、固定参数、可变参数和风险提示。",
    ])
    filename = f"{project_id} {safe_filename(brief[:40], fallback='创作项目')}.md"
    destination = config.vault_dir / "50-projects" / filename
    write_text(destination, "\n".join(lines) + "\n")
    return {
        "project_id": project_id,
        "path": str(destination),
        "materials": len(materials),
        "elements": len(elements),
        "results": results,
    }
