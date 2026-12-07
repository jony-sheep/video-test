from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from creative_library import __version__
from creative_library.config import ProjectConfig
from creative_library.enrich import enrich_evidence
from creative_library.ids import safe_filename
from creative_library.ingest import ingest_media
from creative_library.media import available_binary
from creative_library.jsonio import write_json
from creative_library.rendering import render_from_paths
from creative_library.project import create_reference_pack
from creative_library.search import search_published
from creative_library.server import serve
from creative_library.worker import process_next
from creative_library.trea import prepare_trae_request, prepare_trae_stage_two
from creative_library.validation import DocumentValidationError, validate_pair, validate_path
from creative_library.vault import build_index, publish_approved, read_card

def _print(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))

def _module_available(name: str) -> bool:
    return importlib.util.find_spec(name) is not None

def _obsidian_candidates() -> list[str]:
    possible = [
        Path(r"C:\Program Files\Obsidian\Obsidian.exe"),
        Path.home() / "AppData" / "Local" / "Obsidian" / "Obsidian.exe",
        Path(r"D:\Program Files\Obsidian\Obsidian.exe"),
    ]
    return [str(path) for path in possible if path.exists()]

def command_init(config: ProjectConfig) -> int:
    config.ensure_layout()
    templates = {
        "source.md": config.resources_dir / "templates" / "source.md",
        "material.md": config.resources_dir / "templates" / "material.md",
        "element.md": config.resources_dir / "templates" / "element.md",
        "pro-approval.md": config.resources_dir / "templates" / "pro-approval.md",
    }
    copied = []
    for name, source in templates.items():
        if not source.exists():
            continue
        destination = config.vault_dir / "99-templates" / name
        shutil.copy2(source, destination)
        copied.append(str(destination))
    app_settings = config.vault_dir / ".obsidian" / "app.json"
    if not app_settings.exists():
        write_json(app_settings, {
            "attachmentFolderPath": "_assets",
            "alwaysUpdateLinks": True,
            "newFileLocation": "folder",
            "newFileFolderPath": "00-inbox",
        })
    vault_readme = config.vault_dir / "README.md"
    if not vault_readme.exists():
        vault_readme.write_text(
            "# Creative Library Vault\n\n"
            "这是创意素材库的正式知识层。AI 草稿先进入 00-inbox，人工批准后再移动到正式目录。\n",
            encoding="utf-8",
        )
    _print({"ok": True, "root": str(config.root), "vault": str(config.vault_dir), "copied": copied})
    return 0

def command_doctor(config: ProjectConfig) -> int:
    config.ensure_layout()
    disk = shutil.disk_usage(config.root)
    report = {
        "python": sys.version.split()[0],
        "paths": config.as_dict(),
        "modules": {
            "jsonschema": _module_available("jsonschema"),
            "cv2": _module_available("cv2"),
            "faster_whisper": _module_available("faster_whisper"),
            "paddleocr": _module_available("paddleocr"),
            "rapidocr_onnxruntime": _module_available("rapidocr_onnxruntime"),
            "fastapi": _module_available("fastapi"),
            "psycopg": _module_available("psycopg"),
        },
        "binaries": {
            "ffmpeg": available_binary("ffmpeg"),
            "ffprobe": available_binary("ffprobe"),
            "git": shutil.which("git"),
        },
        "obsidian": _obsidian_candidates(),
        "disk_free_gb": round(disk.free / (1024 ** 3), 1),
    }
    _print(report)
    return 0

def command_ingest(config: ProjectConfig, args: argparse.Namespace) -> int:
    record = ingest_media(
        config,
        args.media,
        title=args.title,
        user_why=args.why,
        platform=args.platform,
        creator=args.creator,
        source_url=args.url,
        segment_start=args.start,
        segment_end=args.end,
        max_frames=args.max_frames,
    )
    _print(record)
    return 0

def command_prepare_trea(config: ProjectConfig, evidence_dir: str) -> int:
    request = prepare_trae_request(config, evidence_dir)
    _print({"ok": True, "request": str(request)})
    return 0

def command_prepare_stage_two(config: ProjectConfig, args: argparse.Namespace) -> int:
    try:
        destination = prepare_trae_stage_two(config, args.evidence_dir, args.facts)
        _print({"ok": True, "stage_two": str(destination)})
        return 0
    except Exception as error:
        print(f"stage-two preparation failed: {error}", file=sys.stderr)
        return 2

def command_validate(config: ProjectConfig, args: argparse.Namespace) -> int:
    try:
        if args.kind == "aesthetic":
            if not args.facts:
                document = validate_path(args.path, "aesthetic", config.resources_dir)
                _print({"ok": True, "kind": "aesthetic", "material_id": document["material_id"], "note": "cross-validation skipped"})
            else:
                facts, document = validate_pair(
                    args.facts,
                    args.path,
                    config.resources_dir,
                    evidence_path=args.evidence,
                )
                _print({"ok": True, "kind": "aesthetic", "material_id": document["material_id"], "facts": len(facts["facts"])})
        else:
            document = validate_path(args.path, "fact", config.resources_dir)
            _print({"ok": True, "kind": "fact", "material_id": document["material_id"], "facts": len(document["facts"])})
        return 0
    except (DocumentValidationError, FileNotFoundError, ValueError) as error:
        print(f"validation failed: {error}", file=sys.stderr)
        return 2

def command_render(config: ProjectConfig, args: argparse.Namespace) -> int:
    try:
        result = render_from_paths(
            config,
            args.evidence_dir,
            args.analysis,
            facts_path=args.facts,
            force=args.force,
        )
        _print({"ok": True, **result})
        return 0
    except (DocumentValidationError, FileNotFoundError, FileExistsError, ValueError) as error:
        print(f"render failed: {error}", file=sys.stderr)
        return 2

def command_serve(config: ProjectConfig, args: argparse.Namespace) -> int:
    serve(config, host=args.host, port=args.port, run_worker=not args.no_worker)
    return 0

def command_process_queue(config: ProjectConfig, args: argparse.Namespace) -> int:
    processed = []
    while True:
        result = process_next(config)
        if result is None:
            break
        processed.append(result["ingest_id"])
        if args.once:
            break
    _print({"ok": True, "processed": processed})
    return 0

def command_status(config: ProjectConfig) -> int:
    cards = []
    for path in sorted((config.vault_dir / "00-inbox").glob("*.md")):
        metadata = read_card(path)
        if metadata.get("type"):
            cards.append({
                "id": metadata.get("id"),
                "type": metadata.get("type"),
                "status": metadata.get("status"),
                "title": metadata.get("title") or path.stem,
            })
    _print({"inbox": cards, "count": len(cards)})
    return 0

def command_publish(config: ProjectConfig) -> int:
    try:
        _print({"ok": True, **publish_approved(config)})
        return 0
    except Exception as error:
        print(f"publish failed: {error}", file=sys.stderr)
        return 2

def command_index(config: ProjectConfig) -> int:
    index = build_index(config)
    _print({"ok": True, **index})
    return 0

def command_search(config: ProjectConfig, args: argparse.Namespace) -> int:
    types = {item.strip() for item in args.types.split(",")} if args.types else None
    results = search_published(config, args.query, types=types, limit=args.limit)
    _print({"query": args.query, "count": len(results), "results": results})
    return 0

def command_brief(config: ProjectConfig, args: argparse.Namespace) -> int:
    result = create_reference_pack(config, args.brief, limit=args.limit)
    _print({"ok": True, **result})
    return 0

def command_enrich(config: ProjectConfig, args: argparse.Namespace) -> int:
    try:
        evidence = enrich_evidence(
            config,
            args.evidence_dir,
            run_asr=not args.no_asr,
            run_ocr=not args.no_ocr,
            whisper_model=args.whisper_model,
            language=args.language,
            asr_engine=args.asr_engine,
        )
        _print({
            "ok": True,
            "ingest_id": evidence["ingest_id"],
            "transcript_segments": len(evidence.get("transcript", [])),
            "ocr_records": len(evidence.get("ocr", [])),
            "asr_engine": evidence.get("transcript_engine"),
        })
        return 0
    except Exception as error:
        print(f"enrich failed: {error}", file=sys.stderr)
        return 2

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="creative-library")
    parser.add_argument("--root", help="Project root; defaults to the repository root")
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create project and Vault directories")
    init_parser.set_defaults(handler=lambda config, args: command_init(config))

    doctor_parser = subparsers.add_parser("doctor", help="Inspect local dependencies and paths")
    doctor_parser.set_defaults(handler=lambda config, args: command_doctor(config))

    ingest_parser = subparsers.add_parser("ingest", help="Ingest a local video or image")
    ingest_parser.add_argument("media")
    ingest_parser.add_argument("--title", required=True)
    ingest_parser.add_argument("--why", required=True)
    ingest_parser.add_argument("--platform", default="")
    ingest_parser.add_argument("--creator", default="")
    ingest_parser.add_argument("--url", default="")
    ingest_parser.add_argument("--start", type=float, default=0.0)
    ingest_parser.add_argument("--end", type=float)
    ingest_parser.add_argument("--max-frames", type=int, default=9)
    ingest_parser.set_defaults(handler=command_ingest)

    trea_parser = subparsers.add_parser("prepare-trea", help="Create a manual Trae analysis packet")
    trea_parser.add_argument("evidence_dir")
    trea_parser.set_defaults(handler=lambda config, args: command_prepare_trea(config, args.evidence_dir))

    trea_stage_two_parser = subparsers.add_parser(
        "prepare-stage2",
        help="Create a copy-ready second-stage Trae prompt from validated facts",
    )
    trea_stage_two_parser.add_argument("evidence_dir")
    trea_stage_two_parser.add_argument("facts")
    trea_stage_two_parser.set_defaults(handler=command_prepare_stage_two)

    validate_parser = subparsers.add_parser("validate", help="Validate a fact or aesthetic analysis document")
    validate_parser.add_argument("path")
    validate_parser.add_argument("--kind", choices=["fact", "aesthetic"], required=True)
    validate_parser.add_argument("--facts", help="Fact JSON for cross-validation with aesthetic JSON")
    validate_parser.add_argument("--evidence", help="Evidence JSON for checking frame, time, transcript and OCR references")
    validate_parser.set_defaults(handler=command_validate)

    render_parser = subparsers.add_parser("render", help="Render validated analysis into Obsidian draft cards")
    render_parser.add_argument("evidence_dir")
    render_parser.add_argument("analysis")
    render_parser.add_argument("--facts", help="Fact JSON path; defaults to evidence_dir/fact-extraction.json")
    render_parser.add_argument("--force", action="store_true")
    render_parser.set_defaults(handler=command_render)

    serve_parser = subparsers.add_parser("serve", help="Start the local upload API")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8787)
    serve_parser.add_argument("--no-worker", action="store_true")
    serve_parser.set_defaults(handler=command_serve)

    process_parser = subparsers.add_parser("process-queue", help="Process queued uploads")
    process_parser.add_argument("--once", action="store_true")
    process_parser.set_defaults(handler=command_process_queue)

    enrich_parser = subparsers.add_parser("enrich", help="Add local ASR and OCR evidence")
    enrich_parser.add_argument("evidence_dir")
    enrich_parser.add_argument("--no-asr", action="store_true")
    enrich_parser.add_argument("--no-ocr", action="store_true")
    enrich_parser.add_argument("--whisper-model", default="small")
    enrich_parser.add_argument("--language", default="zh")
    enrich_parser.add_argument(
        "--asr-engine",
        choices=["auto", "faster-whisper", "windows-speech"],
        default="auto",
    )
    enrich_parser.set_defaults(handler=command_enrich)

    status_parser = subparsers.add_parser("status", help="List cards waiting in the Obsidian inbox")
    status_parser.set_defaults(handler=lambda config, args: command_status(config))

    publish_parser = subparsers.add_parser("publish", help="Move human-approved cards and rebuild the index")
    publish_parser.set_defaults(handler=lambda config, args: command_publish(config))

    index_parser = subparsers.add_parser("index", help="Rebuild the local card index and MOC")
    index_parser.set_defaults(handler=lambda config, args: command_index(config))

    search_parser = subparsers.add_parser("search", help="Search published materials and elements")
    search_parser.add_argument("query")
    search_parser.add_argument("--types", help="Comma-separated types: source,material,element,recipe")
    search_parser.add_argument("--limit", type=int, default=10)
    search_parser.set_defaults(handler=command_search)

    brief_parser = subparsers.add_parser("brief", help="Build a creative reference pack from the library")
    brief_parser.add_argument("brief")
    brief_parser.add_argument("--limit", type=int, default=8)
    brief_parser.set_defaults(handler=command_brief)
    return parser

def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = ProjectConfig.discover(args.root)
    return args.handler(config, args)
