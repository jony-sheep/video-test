from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from creative_library.config import ProjectConfig
from creative_library.jsonio import write_json, write_text

TYPE_DIRECTORIES = {
    "source": "10-sources",
    "material": "20-materials",
    "element": "30-elements",
    "recipe": "40-recipes",
}

READY_STATUSES = {
    "source": {"approved", "canonical"},
    "material": {"approved", "canonical"},
    "element": {"canonical", "validated"},
    "recipe": {"validated"},
}

AUTO_INDEX_START = "<!-- creative-library:auto:start -->"
AUTO_INDEX_END = "<!-- creative-library:auto:end -->"

def parse_frontmatter(text: str) -> dict[str, Any]:
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end < 0:
        return {}
    result: dict[str, Any] = {}
    for raw_line in text[4:end].splitlines():
        if not raw_line or raw_line.startswith((" ", "\t", "#")) or ":" not in raw_line:
            continue
        key, raw_value = raw_line.split(":", 1)
        value = raw_value.strip()
        if value.startswith('"') and value.endswith('"'):
            try:
                result[key.strip()] = json.loads(value)
            except json.JSONDecodeError:
                result[key.strip()] = value.strip('"')
        elif value.startswith("[") and value.endswith("]"):
            try:
                result[key.strip()] = json.loads(value)
            except json.JSONDecodeError:
                result[key.strip()] = []
        elif value in {"true", "false"}:
            result[key.strip()] = value == "true"
        elif value in {"null", "~"}:
            result[key.strip()] = None
        else:
            try:
                result[key.strip()] = float(value) if "." in value else int(value)
            except ValueError:
                result[key.strip()] = value
    return result

def read_card(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8")
    metadata = parse_frontmatter(text)
    metadata["_path"] = str(file_path)
    metadata["_title"] = file_path.stem
    return metadata

def publish_approved(config: ProjectConfig) -> dict[str, Any]:
    config.ensure_layout()
    inbox = config.vault_dir / "00-inbox"
    moved: list[str] = []
    waiting: list[str] = []
    for path in sorted(inbox.glob("*.md")):
        card = read_card(path)
        card_type = str(card.get("type", ""))
        status = str(card.get("status", ""))
        if card_type not in TYPE_DIRECTORIES or status not in READY_STATUSES[card_type]:
            if card_type:
                waiting.append(str(path))
            continue
        destination_dir = config.vault_dir / TYPE_DIRECTORIES[card_type]
        destination = destination_dir / path.name
        if destination.exists():
            raise FileExistsError(f"Published card already exists: {destination}")
        shutil.move(str(path), str(destination))
        moved.append(str(destination))
    index = build_index(config)
    return {"moved": moved, "waiting": waiting, "index": index}

def build_index(config: ProjectConfig) -> dict[str, Any]:
    cards = []
    for card_type, directory_name in TYPE_DIRECTORIES.items():
        directory = config.vault_dir / directory_name
        for path in sorted(directory.glob("*.md")):
            card = read_card(path)
            if card.get("type") != card_type:
                continue
            cards.append({
                "id": card.get("id"),
                "type": card_type,
                "title": card.get("title") or path.stem,
                "status": card.get("status"),
                "path": str(path.relative_to(config.root).as_posix()),
            })
    index = {"cards": cards, "counts": {}}
    for card in cards:
        index["counts"][card["type"]] = index["counts"].get(card["type"], 0) + 1
    write_json(config.data_dir / "index.json", index)
    _write_auto_moc(config, cards)
    return index

def _write_auto_moc(config: ProjectConfig, cards: list[dict[str, Any]]) -> None:
    lines = ["# 素材总索引", "", "> 此区块由程序根据已发布的 Obsidian 卡片重建。", "", AUTO_INDEX_START]
    labels = {"source": "来源", "material": "素材", "element": "元素", "recipe": "配方"}
    for card_type in ("source", "material", "element", "recipe"):
        selected = [card for card in cards if card["type"] == card_type]
        lines.extend(["", f"## {labels[card_type]}（{len(selected)}）", ""])
        for card in selected:
            stem = Path(card["path"]).stem
            lines.append(f"- [[{stem}|{card['title']}]] — {card['status']}")
    lines.extend(["", AUTO_INDEX_END, ""])
    write_text(config.vault_dir / "60-maps" / "素材总索引.md", "\n".join(lines))
