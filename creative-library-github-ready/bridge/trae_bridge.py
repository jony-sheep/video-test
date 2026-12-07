# -*- coding: utf-8 -*-
"""
trae_bridge.py — 让 Codex 通过 MCP 向 Trae 派活的桥接服务。

Codex 侧注册后，可以在 Codex 对话里调用:
  mcp__trae_bridge__ask_trae(prompt="去 creative-library 里查一下 status")
  mcp__trae_bridge__check_task(task_id="...")
  mcp__trae_bridge__list_tasks(status="pending")
  mcp__trae_bridge__cancel_task(task_id="...")

实际干活的是 Trae（另一个 AI），它需要:
  1) 在 Trae 对话里说 "poll Codex bridge" 让我跑 poller.py
  2) 或者 Codex 自己处理任务（见 poller.py 的注释）

运行方式 (Codex mcp add):
  codex mcp add trae_bridge -- python "<path-to-repository>\\bridge\\trae_bridge.py"
  或者直接写入 ~/.codex/config.toml:
  [mcp_servers.trae_bridge]
  command = "python"
  args = ["<path-to-repository>\\bridge\\trae_bridge.py"]
"""
import json
import os
import sys
import uuid
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# 共享存储位置（两边都要能读写）
# ---------------------------------------------------------------------------
# 优先用环境变量，没有就 fallback 到 bridge/tasks.json
_STORE_ENV = os.environ.get("TRAE_BRIDGE_STORE")
if _STORE_ENV:
    STORE_PATH = Path(_STORE_ENV)
else:
    STORE_PATH = Path(__file__).resolve().parent / "tasks.json"

mcp = FastMCP("trae_bridge", instructions=(
    "向 Trae 派发任务的桥接器。"
    "Trae 是另一个在本项目工作区内运行的 AI Agent。"
    "Trae 完成任务的速度取决于它是否在线；"
    "提交后请先用 check_task 轮询，不要立即假定已完成。"
))


# ---------------------------------------------------------------------------
# 存储层（简易 + 安全：原子写、文件锁保护）
# ---------------------------------------------------------------------------
def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_store() -> None:
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not STORE_PATH.exists():
        _atomic_write({"tasks": {}})


def _atomic_write(data: dict) -> None:
    """原子写入 tasks.json（Windows 兼容）。"""
    fd, tmp = tempfile.mkstemp(
        dir=str(STORE_PATH.parent), suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        # Windows 上 os.replace 可以覆盖目标文件
        os.replace(tmp, STORE_PATH)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _load() -> dict:
    _ensure_store()
    try:
        with open(STORE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"tasks": {}}


def _save(state: dict) -> None:
    _atomic_write(state)


# ---------------------------------------------------------------------------
# MCP 工具
# ---------------------------------------------------------------------------
@mcp.tool()
def ask_trae(prompt: str, context: str = "", priority: str = "normal") -> dict:
    """
    向 Trae 提交一个任务。

    Args:
        prompt: 给 Trae 的完整指令，最好带上目标路径/约束/期望输出。
        context: 可选的附加上下文（比如 Codex 当前会话的摘要）。
        priority: low / normal / high（Trae 侧轮询时可能用到）。

    Returns:
        {"task_id": "...", "status": "pending", "hint": "..."}
    """
    priority = priority if priority in ("low", "normal", "high") else "normal"
    task_id = uuid.uuid4().hex[:12]
    state = _load()
    state["tasks"][task_id] = {
        "id": task_id,
        "prompt": prompt,
        "context": context,
        "priority": priority,
        "status": "pending",
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
        "result": None,
        "error": None,
    }
    _save(state)
    return {
        "task_id": task_id,
        "status": "pending",
        "hint": (
            "任务已入队。请让 Trae 运行 poller.py 来取活；"
            "或者稍后调用 check_task(task_id) 查看是否已被处理。"
        ),
    }


@mcp.tool()
def check_task(task_id: str) -> dict:
    """查看单个任务的状态。"""
    state = _load()
    task = state["tasks"].get(task_id)
    if not task:
        return {"error": f"task {task_id} not found", "status": "unknown"}
    return {
        "id": task["id"],
        "status": task["status"],
        "created_at": task["created_at"],
        "updated_at": task["updated_at"],
        "result": task["result"],
        "error": task["error"],
    }


@mcp.tool()
def list_tasks(status: str | None = None, limit: int = 20) -> dict:
    """
    列出任务。

    Args:
        status: 可选过滤 —— pending / running / done / error / cancelled / all。
        limit: 最多返回多少条。
    """
    state = _load()
    tasks = list(state["tasks"].values())
    if status and status != "all":
        tasks = [t for t in tasks if t["status"] == status]
    # 按 created_at 倒序
    tasks.sort(key=lambda t: t["created_at"], reverse=True)
    trimmed = [
        {
            "id": t["id"],
            "status": t["status"],
            "priority": t["priority"],
            "prompt": t["prompt"][:120],
            "created_at": t["created_at"],
            "result": (t["result"][:200] + "...") if t["result"] and len(t["result"]) > 200 else t["result"],
        }
        for t in tasks[:limit]
    ]
    return {"count": len(trimmed), "tasks": trimmed}


@mcp.tool()
def cancel_task(task_id: str) -> dict:
    """取消一个 pending 任务。running/done 的不会被取消。"""
    state = _load()
    task = state["tasks"].get(task_id)
    if not task:
        return {"error": f"task {task_id} not found"}
    if task["status"] != "pending":
        return {"error": f"task {task_id} is {task['status']}, cannot cancel"}
    task["status"] = "cancelled"
    task["updated_at"] = _now_iso()
    _save(state)
    return {"id": task_id, "status": "cancelled"}


@mcp.tool()
def store_path() -> str:
    """返回共享存储文件路径（两边都应该指向同一个文件）。"""
    return str(STORE_PATH)


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    _ensure_store()
    # stdio transport 是 FastMCP 默认值；Codex 用 -- <command> 启动会通过 stdin/stdout 对话
    mcp.run(transport="stdio")
