# -*- coding: utf-8 -*-
"""
trae_poller.py — Trae 侧的"取活 + 执行 + 回写结果"脚本。

两种用法:
  1. `python bridge/trae_poller.py once`
     立刻跑一次：扫描所有 pending 任务，打印给我看，等我用 run_mcp 或直接 Shell 执行。

  2. `python bridge/trae_poller.py --loop --interval 10`
     守护模式：每 10 秒扫描一次 pending 任务，打印。这个需要在
     Trae 对话外的终端手动跑（或者我在后台起一个）。

⚠️ 重要说明
────────────
这个脚本**只做两件事**：
  a) 告诉 Trae 有哪些活要干（打印 task_id + prompt 摘要）
  b) 接收 Trae 干出来的结果（result / error / status），写回 tasks.json

实际执行任务的是 **Trae 自己**（我）。我看到 pending 任务后，要么:
  - 用 Shell 跑实际命令；
  - 用 Write/Edit 改代码；
  - 用 run_mcp 调 MCP 工具。
然后把结果喂给 `trae_poller.py resolve <task_id> --result ...`。

为什么不自动执行？
  Trae 没有后台常驻进程——它只在跟你对话时活着。所以这个 poller 的设计
  是"Trae 主动轮询取活"，而不是"活主动送进 Trae"。如果以后 Trae 支持
  后台 worker 模式，可以在这里加上自动执行分支。

存储路径默认跟 trae_bridge.py 用同一个 tasks.json，也可以用
  --store PATH 覆盖，或设 TRAE_BRIDGE_STORE 环境变量。
"""
import argparse
import json
import os
import sys
import time
import tempfile
from datetime import datetime, timezone
from pathlib import Path


# ---- 跟 trae_bridge.py 共享的存储定位逻辑 ----
_STORE_ENV = os.environ.get("TRAE_BRIDGE_STORE")
if _STORE_ENV:
    STORE_PATH = Path(_STORE_ENV)
else:
    STORE_PATH = Path(__file__).resolve().parent / "tasks.json"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_write(data: dict) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(STORE_PATH.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, STORE_PATH)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _load() -> dict:
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not STORE_PATH.exists():
        _atomic_write({"tasks": {}})
        return {"tasks": {}}
    try:
        with open(STORE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"tasks": {}}


def _save(state: dict) -> None:
    _atomic_write(state)


# ---- 子命令 ----
def cmd_once(_args) -> int:
    """列出所有 pending 任务。"""
    state = _load()
    pending = [
        t for t in state["tasks"].values()
        if t["status"] == "pending"
    ]
    pending.sort(key=lambda t: t["created_at"])
    if not pending:
        print("[trae_poller] 没有 pending 任务 ✅")
        return 0

    print(f"\n[trae_poller] 有 {len(pending)} 个 pending 任务待处理：\n")
    for t in pending:
        print(f"  ┌─ task_id : {t['id']}")
        print(f"  │ priority : {t['priority']}")
        print(f"  │ created  : {t['created_at']}")
        print(f"  │ prompt   : {t['prompt']}")
        if t.get("context"):
            ctx = t["context"].replace("\n", " ")[:120]
            print(f"  │ context  : {ctx}")
        print(f"  └─────────────────────")
    print()
    print("处理完后用：")
    print(f"  python bridge/trae_poller.py resolve <task_id> --result '...'")
    print(f"  python bridge/trae_poller.py resolve <task_id> --error '...'")
    return 0


def cmd_loop(args) -> int:
    """守护模式。"""
    print(f"[trae_poller] 守护模式启动，store={STORE_PATH}，间隔={args.interval}s")
    try:
        while True:
            cmd_once(args)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\n[trae_poller] 退出")
    return 0


def cmd_resolve(args) -> int:
    """标记某个任务为 done / error。"""
    state = _load()
    task = state["tasks"].get(args.task_id)
    if not task:
        print(f"[trae_poller] 找不到任务 {args.task_id}")
        return 1
    if args.status not in ("done", "error", "cancelled"):
        print(f"[trae_poller] 无效 status: {args.status}")
        return 1

    task["status"] = args.status
    task["updated_at"] = _now_iso()
    if args.result is not None:
        task["result"] = args.result
    if args.error is not None:
        task["error"] = args.error
    _save(state)
    print(f"[trae_poller] 任务 {args.task_id} → {args.status}")
    return 0


def cmd_take(args) -> int:
    """把 pending 任务标记为 running（开始处理）。"""
    state = _load()
    task = state["tasks"].get(args.task_id)
    if not task:
        print(f"[trae_poller] 找不到任务 {args.task_id}")
        return 1
    if task["status"] != "pending":
        print(f"[trae_poller] 任务 {args.task_id} 状态是 {task['status']}，不能 take")
        return 1
    task["status"] = "running"
    task["updated_at"] = _now_iso()
    _save(state)
    print(f"[trae_poller] 任务 {args.task_id} → running")
    return 0


# ---- CLI ----
def main() -> int:
    parser = argparse.ArgumentParser(description="Trae Codex Bridge Poller")
    parser.add_argument("--store", help="tasks.json 路径")
    subs = parser.add_subparsers(dest="cmd", required=True)

    subs.add_parser("once", help="扫一次")
    loop = subs.add_parser("loop", help="守护模式")
    loop.add_argument("--interval", type=int, default=10, help="秒")
    take = subs.add_parser("take", help="领取一个任务")
    take.add_argument("task_id")
    resolve = subs.add_parser("resolve", help="结算一个任务")
    resolve.add_argument("task_id")
    resolve.add_argument("--status", choices=["done", "error", "cancelled"], default="done")
    resolve.add_argument("--result", help="成功时的产出（JSON 或文本）")
    resolve.add_argument("--error", help="失败原因")

    args = parser.parse_args()
    if args.store:
        global STORE_PATH
        STORE_PATH = Path(args.store)

    if args.cmd == "once":
        return cmd_once(args)
    elif args.cmd == "loop":
        return cmd_loop(args)
    elif args.cmd == "take":
        return cmd_take(args)
    elif args.cmd == "resolve":
        return cmd_resolve(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
