from __future__ import annotations

import json
import secrets
import sys
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from creative_library.config import ProjectConfig
from creative_library.ids import safe_filename
from creative_library.queueing import enqueue_upload
from creative_library.worker import worker_loop

MAX_UPLOAD_BYTES = 2 * 1024 * 1024 * 1024

UPLOAD_PAGE = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Creative Library 收件箱</title>
  <style>
    :root { color-scheme: light dark; font-family: system-ui, sans-serif; }
    body { margin: 0; background: Canvas; color: CanvasText; }
    main { max-width: 560px; margin: 0 auto; padding: 24px 18px 48px; }
    h1 { font-size: 1.5rem; margin-bottom: 8px; }
    p { color: GrayText; line-height: 1.55; }
    label { display: block; font-weight: 600; margin: 18px 0 7px; }
    input, textarea, button { box-sizing: border-box; width: 100%; font: inherit; }
    input, textarea { padding: 11px; border: 1px solid color-mix(in srgb, CanvasText 25%, transparent); border-radius: 9px; background: Canvas; color: CanvasText; }
    textarea { min-height: 88px; resize: vertical; }
    button { margin-top: 22px; padding: 13px; border: 0; border-radius: 9px; background: #1677ff; color: white; font-weight: 650; }
    button:disabled { opacity: .55; }
    #status { margin-top: 20px; padding: 14px; border-radius: 9px; background: color-mix(in srgb, CanvasText 7%, transparent); white-space: pre-wrap; }
    .hint { font-size: .9rem; }
  </style>
</head>
<body>
<main>
  <h1>Creative Library 收件箱</h1>
  <p>选择视频或图片，填写为什么收藏。上传后电脑会进入后台队列，自动抽帧、OCR 并准备 Trae 分析任务。</p>

  <label for="token">收件令牌</label>
  <input id="token" type="password" autocomplete="off" placeholder="输入 data/server-token.txt 中的令牌">

  <label for="file">视频或图片</label>
  <input id="file" type="file" accept="video/*,image/*">

  <label for="title">标题</label>
  <input id="title" type="text" placeholder="可选，默认使用文件名">

  <label for="why">为什么收藏</label>
  <textarea id="why" placeholder="例如：喜欢固定的俯视机位和材料对比"></textarea>

  <label for="platform">来源平台</label>
  <input id="platform" type="text" placeholder="例如：小红书">

  <button id="submit" type="button">上传并加入分析队列</button>
  <div id="status" hidden></div>
  <p class="hint">令牌只保存在当前浏览器中。电脑关机或 Worker 未运行时，上传任务会保留在队列。</p>
</main>
<script>
const $ = id => document.getElementById(id);
const tokenInput = $('token');
const urlToken = new URLSearchParams(location.search).get('token');
tokenInput.value = urlToken || localStorage.getItem('creative-library-token') || '';
tokenInput.addEventListener('change', () => localStorage.setItem('creative-library-token', tokenInput.value.trim()));

$('submit').addEventListener('click', async () => {
  const status = $('status');
  const file = $('file').files[0];
  const token = tokenInput.value.trim();
  if (!token) return show('请输入收件令牌。');
  if (!file) return show('请选择视频或图片。');

  localStorage.setItem('creative-library-token', token);
  const button = $('submit');
  button.disabled = true;
  show(`正在上传：${file.name}`);

  try {
    const response = await fetch('/api/v1/ingest', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/octet-stream',
        'X-Filename': encodeURIComponent(file.name),
        'X-Title': encodeURIComponent($('title').value.trim() || file.name.replace(/\\.[^.]+$/, '')),
        'X-Why': encodeURIComponent($('why').value.trim()),
        'X-Platform': encodeURIComponent($('platform').value.trim() || '手机网页'),
        'X-Segment-Start': '0'
      },
      body: file
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.message || result.error || `HTTP ${response.status}`);
    show(`上传成功，已进入分析队列。\\n任务编号：${result.id}\\n状态：${result.status}\\n\\n可以关闭页面，任务会继续处理。`);
    $('file').value = '';
    $('title').value = '';
    $('why').value = '';
  } catch (error) {
    show(`上传失败：${error.message}`);
  } finally {
    button.disabled = false;
  }
});

function show(message) {
  const status = $('status');
  status.hidden = false;
  status.textContent = message;
}
</script>
</body>
</html>
"""

def load_or_create_token(config: ProjectConfig) -> str:
    token_path = config.data_dir / "server-token.txt"
    if token_path.exists():
        token = token_path.read_text(encoding="utf-8").strip()
        if token:
            return token
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(32)
    token_path.write_text(token + "\n", encoding="utf-8")
    try:
        token_path.chmod(0o600)
    except OSError:
        pass
    return token

def _header(handler: BaseHTTPRequestHandler, name: str, default: str = "") -> str:
    return handler.headers.get(name, default)

def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

class UploadServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int], config: ProjectConfig, token: str):
        super().__init__(address, UploadHandler)
        self.config = config
        self.token = token

class UploadHandler(BaseHTTPRequestHandler):
    server: UploadServer

    def _send(self, status: int, value: Any) -> None:
        body = _json_bytes(value)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self) -> bool:
        expected = f"Bearer {self.server.token}"
        if self.headers.get("Authorization") != expected:
            self._send(HTTPStatus.UNAUTHORIZED, {"ok": False, "error": "unauthorized"})
            return False
        return True

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in {"/", "/upload"}:
            body = UPLOAD_PAGE.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/health":
            self._send(HTTPStatus.OK, {"ok": True, "service": "creative-library"})
            return
        self._send(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not_found"})

    def do_POST(self) -> None:
        if self.path != "/api/v1/ingest":
            self._send(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not_found"})
            return
        if not self._authorized():
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid_content_length"})
            return
        if length <= 0:
            self._send(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "empty_upload"})
            return
        if length > MAX_UPLOAD_BYTES:
            self._send(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"ok": False, "error": "upload_too_large"})
            return

        filename = safe_filename(unquote(_header(self, "X-Filename")))
        suffix = Path(filename).suffix.lower()
        if not suffix:
            self._send(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "missing_file_extension"})
            return
        staging = self.server.config.data_dir / "cache" / "uploads" / f"{secrets.token_hex(8)}{suffix}"
        staging.parent.mkdir(parents=True, exist_ok=True)
        remaining = length
        try:
            with staging.open("wb") as handle:
                while remaining:
                    chunk = self.rfile.read(min(1024 * 1024, remaining))
                    if not chunk:
                        raise ConnectionError("upload ended before Content-Length")
                    handle.write(chunk)
                    remaining -= len(chunk)
            job = enqueue_upload(
                self.server.config,
                staging,
                {
                    "title": unquote(_header(self, "X-Title", Path(filename).stem)),
                    "user_why": unquote(_header(self, "X-Why")),
                    "platform": unquote(_header(self, "X-Platform")),
                    "creator": unquote(_header(self, "X-Creator")),
                    "source_url": unquote(_header(self, "X-Source-URL")),
                    "segment_start": float(_header(self, "X-Segment-Start", "0") or 0),
                    "segment_end": float(_header(self, "X-Segment-End")) if _header(self, "X-Segment-End") else None,
                },
            )
            self._send(HTTPStatus.ACCEPTED, {"ok": True, **job})
        except Exception as error:
            self._send(HTTPStatus.BAD_REQUEST, {"ok": False, "error": type(error).__name__, "message": str(error)})
    def log_message(self, format: str, *args: Any) -> None:
        print(f"[upload] {self.address_string()} {format % args}", file=sys.stderr)

def serve(
    config: ProjectConfig,
    host: str = "127.0.0.1",
    port: int = 8787,
    *,
    run_worker: bool = True,
) -> None:
    config.ensure_layout()
    token = load_or_create_token(config)
    server = UploadServer((host, port), config, token)
    stop_event = threading.Event()
    worker_thread = None
    if run_worker:
        worker_thread = threading.Thread(
            target=worker_loop,
            args=(config, stop_event),
            daemon=True,
            name="creative-library-worker",
        )
        worker_thread.start()
    print(json.dumps({
        "ok": True,
        "url": f"http://{host}:{port}",
        "token_file": str(config.data_dir / "server-token.txt"),
        "endpoint": "/api/v1/ingest",
    }, ensure_ascii=False, indent=2))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        if worker_thread:
            worker_thread.join(timeout=5)
        server.server_close()
