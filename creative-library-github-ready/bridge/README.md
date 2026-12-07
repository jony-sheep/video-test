# Codex ↔ Trae 桥

这是一个基于共享 JSON 文件的最小任务桥：

1. Codex 通过 MCP 调用 `ask_trae` 写入任务。
2. Trae 在自己的工作区运行 poller，领取并完成任务。
3. Trae 把结果写回共享文件。
4. Codex 查询状态并验证输出。

## 安装

```powershell
python -m pip install mcp
```

## 注册 MCP

把下面的 `<REPOSITORY>` 替换为仓库绝对路径：

```powershell
codex mcp add trae_bridge -- python "<REPOSITORY>\bridge\trae_bridge.py"
```

## Trae 侧轮询

```powershell
python .\bridge\trae_poller.py once
python .\bridge\trae_poller.py take <task-id>
python .\bridge\trae_poller.py resolve <task-id> --status done --result "输出文件路径"
```

## 注意

- `tasks.json` 是运行时状态，不提交到 Git。
- 两边必须指向同一个存储文件。
- Trae 不是常驻进程，需要主动轮询。
- 桥只负责任务传递，不替代项目自身的校验与人工审核。
