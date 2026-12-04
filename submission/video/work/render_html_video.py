from __future__ import annotations

import argparse
import asyncio
import base64
import functools
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import tempfile
import threading
from pathlib import Path

import httpx
from PIL import Image, ImageDraw
import websockets

WORK = Path("/Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/AI_tools/CiteGuard/submission/video/work")
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_http_server(root_dir: Path) -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(root_dir))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


async def worker_render(
    worker_idx: int,
    port_http: int,
    page_rel: str,
    frame_indices: list[int],
    fps: int,
    out_mp4: Path,
    cdp_port: int,
) -> None:
    user_data = tempfile.mkdtemp(prefix=f"cg_ren_{worker_idx}_")
    proc = subprocess.Popen(
        [
            CHROME_BIN,
            "--headless=new",
            f"--remote-debugging-port={cdp_port}",
            f"--user-data-dir={user_data}",
            "--window-size=1920,1080",
            "--no-sandbox",
            "--disable-gpu-sandbox",
            "--no-first-run",
            "--no-proxy-server",
            f"http://127.0.0.1:{port_http}/{page_rel}",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    ws_url = None
    with httpx.Client(trust_env=False, timeout=5.0) as client:
        for _ in range(50):
            try:
                targets = client.get(f"http://127.0.0.1:{cdp_port}/json").json()
                for t in targets:
                    if t.get("type") == "page":
                        ws_url = t["webSocketDebuggerUrl"]
                        break
                if ws_url:
                    break
            except Exception:
                await asyncio.sleep(0.15)
    if not ws_url:
        proc.terminate()
        shutil.rmtree(user_data, ignore_errors=True)
        raise RuntimeError(f"Worker {worker_idx} failed to connect to CDP")

    ws = await websockets.connect(ws_url, proxy=None, max_size=50 * 1024 * 1024)
    msg_id = 0

    async def cdp(method: str, params: dict | None = None) -> dict:
        nonlocal msg_id
        msg_id += 1
        mid = msg_id
        await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {})

    try:
        await cdp("Runtime.enable")
        await cdp("Emulation.setDeviceMetricsOverride", {
            "width": 1920, "height": 1080, "deviceScaleFactor": 1, "mobile": False,
        })
        # Wait for window.READY === true
        for _ in range(120):
            r = await cdp("Runtime.evaluate", {"expression": "Boolean(window.READY)", "returnByValue": True})
            if r.get("result", {}).get("value"):
                break
            await asyncio.sleep(0.1)

        ff = subprocess.Popen(
            [
                "ffmpeg", "-v", "error", "-y",
                "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                "-r", str(fps), str(out_mp4),
            ],
            stdin=subprocess.PIPE,
        )
        assert ff.stdin is not None
        for idx in frame_indices:
            t = idx / float(fps)
            res = await cdp("Runtime.evaluate", {
                "expression": f"window.renderFrame({t:.6f}); document.getElementById('c').toDataURL('image/jpeg', 0.96);",
                "returnByValue": True,
            })
            data_url = res.get("result", {}).get("value", "")
            b64 = data_url.split(",", 1)[1]
            ff.stdin.write(base64.b64decode(b64))
        ff.stdin.close()
        rc = ff.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg worker {worker_idx} failed with {rc}")
        print(f"Worker {worker_idx} rendered {len(frame_indices)} frames -> {out_mp4.name}")
    finally:
        await ws.close()
        proc.terminate()
        proc.wait(timeout=5)
        shutil.rmtree(user_data, ignore_errors=True)


async def capture_stills(port_http: int, page_rel: str, times: list[float], out_dir: Path, cdp_port: int = 9260) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    user_data = tempfile.mkdtemp(prefix="cg_stills_")
    proc = subprocess.Popen(
        [
            CHROME_BIN, "--headless=new", f"--remote-debugging-port={cdp_port}",
            f"--user-data-dir={user_data}", "--window-size=1920,1080",
            "--no-sandbox", "--disable-gpu-sandbox", "--no-first-run", "--no-proxy-server",
            f"http://127.0.0.1:{port_http}/{page_rel}",
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    ws_url = None
    with httpx.Client(trust_env=False, timeout=5.0) as client:
        for _ in range(50):
            try:
                for tgt in client.get(f"http://127.0.0.1:{cdp_port}/json").json():
                    if tgt.get("type") == "page":
                        ws_url = tgt["webSocketDebuggerUrl"]
                        break
                if ws_url:
                    break
            except Exception:
                await asyncio.sleep(0.15)
    ws = await websockets.connect(ws_url, proxy=None, max_size=50 * 1024 * 1024)
    msg_id = 0

    async def cdp(method, params=None):
        nonlocal msg_id
        msg_id += 1
        mid = msg_id
        await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == mid:
                return msg.get("result", {})

    try:
        await cdp("Runtime.enable")
        for _ in range(120):
            r = await cdp("Runtime.evaluate", {"expression": "Boolean(window.READY)", "returnByValue": True})
            if r.get("result", {}).get("value"):
                break
            await asyncio.sleep(0.1)

        thumbs = []
        for idx, t in enumerate(times):
            r = await cdp("Runtime.evaluate", {
                "expression": f"window.renderFrame({t:.6f}); document.getElementById('c').toDataURL('image/png');",
                "returnByValue": True,
            })
            b64 = r["result"]["value"].split(",", 1)[1]
            p = out_dir / f"still_{idx:02d}_t{t:.2f}s.png"
            p.write_bytes(base64.b64decode(b64))
            im = Image.open(p).resize((480, 270))
            dr = ImageDraw.Draw(im)
            dr.rectangle([0, 0, 150, 24], fill=(15, 23, 42))
            dr.text((8, 5), f"t={t:.2f}s", fill=(255, 255, 255))
            thumbs.append(im)

        cols = 3
        rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 480, rows * 270), (240, 240, 240))
        for i, im in enumerate(thumbs):
            sheet.paste(im, ((i % cols) * 480, (i // cols) * 270))
        sheet.save(out_dir / "stills_sheet.jpg", quality=90)
        print("Saved", len(thumbs), "stills + sheet to", out_dir)
    finally:
        await ws.close()
        proc.terminate()
        proc.wait(timeout=5)
        shutil.rmtree(user_data, ignore_errors=True)


async def render_parallel(port_http: int, page_rel: str, duration: float, fps: int, workers: int, audio_wav: Path | None, out_mp4: Path, tmp_dir: Path) -> None:
    tmp_dir.mkdir(parents=True, exist_ok=True)
    total_frames = int(round(duration * fps))
    chunk = (total_frames + workers - 1) // workers
    tasks = []
    part_mp4s = []
    for w in range(workers):
        lo = w * chunk
        hi = min(total_frames, (w + 1) * chunk)
        if lo >= hi:
            continue
        p = tmp_dir / f"part_{w}.mp4"
        part_mp4s.append(p)
        tasks.append(worker_render(w, port_http, page_rel, list(range(lo, hi)), fps, p, 9270 + w))
    await asyncio.gather(*tasks)

    concat_txt = tmp_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in part_mp4s), encoding="utf-8")
    vid_only = tmp_dir / "video_only.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(vid_only)],
        check=True,
    )
    if audio_wav and audio_wav.exists():
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-i", str(vid_only), "-i", str(audio_wav),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart", "-shortest", str(out_mp4),
            ],
            check=True,
        )
    else:
        shutil.copy2(vid_only, out_mp4)
    print("Final rendered MP4:", out_mp4)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", required=True, help="Relative path under work/")
    ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--audio", type=str, default="")
    ap.add_argument("--out", type=str, default="")
    ap.add_argument("--stills", type=str, default="", help="Comma-separated timestamps for stills gate")
    ap.add_argument("--stills-dir", type=str, default="")
    args = ap.parse_args()

    httpd, port_http = start_http_server(WORK)
    try:
        if args.stills:
            times = [float(x) for x in args.stills.split(",")]
            asyncio.run(capture_stills(port_http, args.page, times, Path(args.stills_dir)))
        else:
            tmp_dir = WORK / f"parts_{Path(args.page).stem}"
            audio_p = Path(args.audio) if args.audio else None
            asyncio.run(render_parallel(port_http, args.page, args.duration, args.fps, args.workers, audio_p, Path(args.out), tmp_dir))
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    main()
