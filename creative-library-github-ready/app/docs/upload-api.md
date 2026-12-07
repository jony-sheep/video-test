# Upload API

## Start

    .\scripts\run.ps1 serve --host 0.0.0.0 --port 8787

The first start creates:

    data\server-token.txt

Read the token:

    Get-Content .\data\server-token.txt

## Health

    GET /health

No token is required.

## Mobile browser

Open this page on a phone connected to the same Wi-Fi:

    http://<computer-lan-ip>:8787/upload

Enter the token from `data/server-token.txt`, select a video or image, and submit.
The page stores the token in the phone browser and sends the file to the queue.

## Ingest media

    POST /api/v1/ingest
    Authorization: Bearer <token>
    Content-Type: application/octet-stream
    Content-Length: <bytes>
    X-Filename: video.mp4
    X-Title: optional percent-encoded UTF-8 title
    X-Why: optional percent-encoded UTF-8 reason
    X-Platform: optional platform
    X-Creator: optional creator
    X-Source-URL: optional original URL
    X-Segment-Start: 0
    X-Segment-End: optional seconds

The request body is the original file bytes. A successful request returns HTTP 202 with
a queued job ID. The background worker then extracts evidence and prepares the Trae
analysis packet. Large files are not kept waiting on the HTTP request.

## Current boundary

- Health check: loopback only by default.
- Ingest is protected by a bearer token.
- The server currently uses plain HTTP.
- Do not expose it directly to the public internet.
- Cross-network delivery will later use a cloud endpoint or authenticated tunnel.
- Large uploads are capped at 2 GB per request.
- The local server starts its background worker by default.
- Use `--no-worker` only when processing the queue separately.
