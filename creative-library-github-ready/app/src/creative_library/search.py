from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from creative_library.config import ProjectConfig
from creative_library.vault import TYPE_DIRECTORIES, parse_frontmatter

ASCII_TERM = re.compile(r"[A-Za-z0-9_]+")
CHINESE_SEQUENCE = re.compile(r"[\u4e00-\u9fff]+")


def query_terms(query: str) -> list[str]:
    terms = {match.group(0).lower() for match in ASCII_TERM.finditer(query)}
    for match in CHINESE_SEQUENCE.finditer(query):
        sequence = match.group(0)
        if len(sequence) <= 2:
            terms.add(sequence)
        else:
            terms.add(sequence)
            terms.update(sequence[index:index + 2] for index in range(len(sequence) - 1))
    return sorted(terms, key=lambda item: (-len(item), item))


def _body(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end >= 0:
            return text[end + 4:]
    return text


def _snippet(body: str, terms: list[str], width: int = 100) -> str:
    compact = re.sub(r"\s+", " ", body).strip()
    lowered = compact.lower()
    for term in terms:
        position = lowered.find(term.lower())
        if position >= 0:
            start = max(0, position - width // 2)
            end = min(len(compact), position + len(term) + width // 2)
            prefix = "…" if start else ""
            suffix = "…" if end < len(compact) else ""
            return prefix + compact[start:end] + suffix
    return compact[:width] + ("…" if len(compact) > width else "")


def search_published(
    config: ProjectConfig,
    query: str,
    *,
    types: set[str] | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    terms = query_terms(query)
    normalized_query = query.strip().lower()
    if not terms:
        return []
    results: list[dict[str, Any]] = []
    for card_type, directory_name in TYPE_DIRECTORIES.items():
        if types and card_type not in types:
            continue
        for path in (config.vault_dir / directory_name).glob("*.md"):
            metadata = parse_frontmatter(path.read_text(encoding="utf-8"))
            if metadata.get("type") != card_type:
                continue
            body = _body(path)
            title = str(metadata.get("title") or path.stem)
            definition = str(metadata.get("definition") or "")
            visual_effect = str(metadata.get("visual_effect") or "")
            lowered_title = title.lower()
            lowered_text = f"{definition}\n{visual_effect}\n{body}".lower()
            score = 0.0
            matches: list[str] = []
            if normalized_query and normalized_query in lowered_title:
                score += 24
            if normalized_query and normalized_query in lowered_text:
                score += 10
            for term in terms:
                title_hits = lowered_title.count(term.lower())
                text_hits = lowered_text.count(term.lower())
                if title_hits or text_hits:
                    matches.append(term)
                    score += title_hits * 5 + text_hits
            if score <= 0:
                continue
            results.append({
                "id": metadata.get("id"),
                "type": card_type,
                "title": title,
                "status": metadata.get("status"),
                "path": str(path.relative_to(config.root).as_posix()),
                "score": round(score, 3),
                "matches": matches[:12],
                "snippet": _snippet(body, matches or [query]),
            })
    results.sort(key=lambda item: (-item["score"], item["title"]))
    return results[:limit]
