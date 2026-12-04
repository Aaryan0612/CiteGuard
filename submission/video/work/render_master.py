from __future__ import annotations

import argparse
import asyncio
import base64
import functools
import http.server
import json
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
MASTER_DIR = WORK / "master"
STILLS_DIR = MASTER_DIR / "stills"
PARTS_DIR = MASTER_DIR / "parts"
VIDEO_DIR = Path("/Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/AI_tools/CiteGuard/submission/video")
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


async def open_page(port_http: int, rel_url: str, cdp_port: int):
    user_data = tempfile.mkdtemp(prefix=f"cg_m_{cdp_port}_")
    proc = subprocess.Popen(
        [
            CHROME_BIN, "--headless=new", f"--remote-debugging-port={cdp_port}",
            f"--user-data-dir={user_data}", "--window-size=1920,1080",
            "--no-sandbox", "--disable-gpu-sandbox", "--no-first-run", "--no-proxy-server",
            f"http://127.0.0.1:{port_http}/{rel_url}",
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
    if not ws_url:
        proc.terminate()
        shutil.rmtree(user_data, ignore_errors=True)
        raise RuntimeError(f"Failed connecting CDP on {cdp_port}")
    ws = await websockets.connect(ws_url, proxy=None, max_size=50 * 1024 * 1024, ping_interval=None, ping_timeout=None)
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
                    raise RuntimeError(f"CDP {method}: {msg['error']}")
                return msg.get("result", {})

    await cdp("Runtime.enable")
    await cdp("Emulation.setDeviceMetricsOverride", {"width": 1920, "height": 1080, "deviceScaleFactor": 1, "mobile": False})
    for _ in range(200):
        r = await cdp("Runtime.evaluate", {"expression": "Boolean(window.READY)", "returnByValue": True})
        if r.get("result", {}).get("value"):
            break
        await asyncio.sleep(0.1)
    return proc, ws, cdp, user_data


async def capture_all_stills(port_http: int) -> None:
    STILLS_DIR.mkdir(parents=True, exist_ok=True)
    tl = json.loads((WORK / "timeline.json").read_text())
    thumbs = []
    idx = 0
    for sc in tl["scenes"]:
        sname = sc["scene"]
        dur = sc["duration"]
        proc, ws, cdp, udir = await open_page(port_http, f"master/master.html?scene={sname}", 9280)
        try:
            for frac in (0.18, 0.72):
                lt = round(dur * frac, 2)
                r = await cdp("Runtime.evaluate", {
                    "expression": f"window.renderFrame({lt:.4f}); document.getElementById('c').toDataURL('image/png');",
                    "returnByValue": True,
                })
                b64 = r["result"]["value"].split(",", 1)[1]
                p = STILLS_DIR / f"{idx:02d}_{sname}_t{lt:.1f}s.png"
                p.write_bytes(base64.b64decode(b64))
                im = Image.open(p).resize((480, 270))
                dr = ImageDraw.Draw(im)
                dr.rectangle([0, 0, 210, 24], fill=(15, 23, 42))
                dr.text((8, 5), f"{sname} (+{lt:.1f}s)", fill=(255, 255, 255))
                thumbs.append(im)
                idx += 1
        finally:
            await ws.close()
            proc.terminate()
            proc.wait(timeout=5)
            shutil.rmtree(udir, ignore_errors=True)

    cols = 3
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 480, rows * 270), (240, 240, 240))
    for i, im in enumerate(thumbs):
        sheet.paste(im, ((i % cols) * 480, (i // cols) * 270))
    sheet.save(STILLS_DIR / "master_stills_sheet.jpg", quality=88)
    print(f"Captured {len(thumbs)} stills -> {STILLS_DIR / 'master_stills_sheet.jpg'}")


async def render_scene(scene_obj: dict, frame_count: int, fps: int, out_mp4: Path, port_http: int, cdp_port: int) -> None:
    sname = scene_obj["scene"]
    dur = scene_obj["duration"]
    proc, ws, cdp, udir = await open_page(port_http, f"master/master.html?scene={sname}", cdp_port)
    try:
        tmp_mp4 = out_mp4.with_suffix(".tmp.mp4")
        ff = subprocess.Popen(
            [
                "ffmpeg", "-v", "error", "-y",
                "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                "-r", str(fps), str(tmp_mp4),
            ],
            stdin=subprocess.PIPE,
        )
        assert ff.stdin is not None
        for fi in range(frame_count):
            lt = (fi / float(fps))
            if lt > dur:
                lt = dur
            r = await cdp("Runtime.evaluate", {
                "expression": f"window.renderFrame({lt:.6f}); document.getElementById('c').toDataURL('image/jpeg', 0.95);",
                "returnByValue": True,
            })
            b64 = r["result"]["value"].split(",", 1)[1]
            ff.stdin.write(base64.b64decode(b64))
        ff.stdin.close()
        rc = ff.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed for {sname}: {rc}")
        tmp_mp4.replace(out_mp4)
        print(f"Rendered {sname:8s}: {frame_count:4d} frames ({frame_count/fps:6.2f}s) -> {out_mp4.name}")
    finally:
        await ws.close()
        proc.terminate()
        proc.wait(timeout=5)
        shutil.rmtree(udir, ignore_errors=True)


async def render_all_scenes(port_http: int, fps: int = 30, workers: int = 3) -> None:
    PARTS_DIR.mkdir(parents=True, exist_ok=True)
    tl = json.loads((WORK / "timeline.json").read_text())
    scenes = tl["scenes"]

    # Allocate exact cumulative frame counts matching scene.end timestamps (0 drift!)
    frame_counts = []
    cum = 0
    for i, sc in enumerate(scenes):
        target_cum = int(round(sc["end"] * fps))
        fc = max(1, target_cum - cum)
        frame_counts.append(fc)
        cum += fc

    sem = asyncio.Semaphore(workers)

    # Render deterministically preserving order of part_files
    part_files = [PARTS_DIR / f"{i:02d}_{sc['scene']}.mp4" for i, sc in enumerate(scenes)]
    await asyncio.gather(*(render_scene_sem(sem, i, sc, fc, part_files[i], fps, port_http, workers) for i, (sc, fc) in enumerate(zip(scenes, frame_counts))))

    concat_txt = PARTS_DIR / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in part_files), encoding="utf-8")
    vid_only = PARTS_DIR / "master_video_only.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(vid_only)],
        check=True,
    )
    out_mp4 = VIDEO_DIR / "CiteGuard_Submission_Demo.mp4"
    srt = VIDEO_DIR / "CiteGuard_Demo_Captions.srt"
    audio = WORK / "audio" / "master_mix.wav"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(vid_only), "-i", str(audio), "-i", str(srt),
            "-map", "0:v:0", "-map", "1:a:0", "-map", "2:s:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
            "-movflags", "+faststart", str(out_mp4),
        ],
        check=True,
    )
    print(f"Master film built: {out_mp4} (expected frames: {cum}, {cum/fps:.2f}s)")


async def render_scene_sem(sem: asyncio.Semaphore, idx: int, sc: dict, fc: int, out: Path, fps: int, port_http: int, workers: int) -> None:
    if out.exists() and out.stat().st_size > 20000:
        try:
            got = int(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(out)], text=True).strip().rstrip(","))
            if got == fc:
                print(f"Resumed {sc['scene']:8s}: {got:4d} frames intact -> {out.name}")
                return
        except Exception:
            pass
    async with sem:
        await render_scene(sc, fc, fps, out, port_http, 9300 + idx)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()

    httpd, port_http = start_http_server(WORK)
    try:
        if args.stills:
            asyncio.run(capture_all_stills(port_http))
        if args.render:
            asyncio.run(render_all_scenes(port_http, fps=args.fps, workers=args.workers))
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    main()
