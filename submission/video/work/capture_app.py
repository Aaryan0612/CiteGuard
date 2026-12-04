from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import httpx
import websockets

WORK = Path("/Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/AI_tools/CiteGuard/submission/video/work")
CAP_DIR = WORK / "captures"
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FRONTEND_URL = "http://localhost:5173"
BACKEND_URL = "http://127.0.0.1:8000"

RUN_IDS = {
    "set01": "e9cf4aeb-3b5b-402c-af60-b32f35649310",
    "set02": "f764e8d9-7f8f-4cb4-b840-4a0dc88402dd",
    "set03": "f4b4d777-fc53-49da-b870-0031c36d886e",
    "set04": "313537bc-fead-4edd-b11f-d3830f07b7d9",
    "set05": "636c94c4-ad78-4273-b8b3-be784d30426d",
}


class CDPDriver:
    def __init__(self, port: int = 9229) -> None:
        self.port = port
        self.proc: subprocess.Popen | None = None
        self.user_data = tempfile.mkdtemp(prefix="cg_capture_")
        self.ws = None
        self.msg_id = 0
        self.cursor = [720.0, 405.0]
        self.manifest: dict[str, dict] = {}

    async def start(self) -> None:
        self.proc = subprocess.Popen(
            [
                CHROME_BIN,
                "--headless=new",
                f"--remote-debugging-port={self.port}",
                f"--user-data-dir={self.user_data}",
                "--window-size=1440,810",
                "--no-sandbox",
                "--disable-gpu-sandbox",
                "--no-first-run",
                "--no-default-browser-check",
                "--no-proxy-server",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        ws_url = None
        with httpx.Client(trust_env=False, timeout=5.0) as client:
            for _ in range(40):
                try:
                    targets = client.get(f"http://127.0.0.1:{self.port}/json").json()
                    for t in targets:
                        if t.get("type") == "page":
                            ws_url = t["webSocketDebuggerUrl"]
                            break
                    if ws_url:
                        break
                except Exception:
                    await asyncio.sleep(0.2)
        if not ws_url:
            raise RuntimeError("Could not connect to Chrome CDP")
        self.ws = await websockets.connect(ws_url, proxy=None, max_size=50 * 1024 * 1024)
        await self.cdp("Page.enable")
        await self.cdp("Runtime.enable")
        await self.cdp("Emulation.setDeviceMetricsOverride", {
            "width": 1440,
            "height": 810,
            "deviceScaleFactor": 2,
            "mobile": False,
        })

    async def stop(self) -> None:
        if self.ws:
            await self.ws.close()
        if self.proc:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        shutil.rmtree(self.user_data, ignore_errors=True)

    async def cdp(self, method: str, params: dict | None = None) -> dict:
        self.msg_id += 1
        mid = self.msg_id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            raw = await self.ws.recv()
            msg = json.loads(raw)
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} failed: {msg['error']}")
                return msg.get("result", {})

    async def eval_js(self, expr: str):
        res = await self.cdp("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
        return res.get("result", {}).get("value")

    async def goto(self, url: str, wait_s: float = 0.8) -> None:
        await self.cdp("Page.navigate", {"url": url})
        await asyncio.sleep(wait_s)

    async def find_center(self, js_locator: str) -> tuple[float, float]:
        pt = await self.eval_js(
            f"""(() => {{
                const el = ({js_locator});
                if (!el) return null;
                el.scrollIntoView({{ block: 'center', behavior: 'instant' }});
                const r = el.getBoundingClientRect();
                return [r.left + r.width / 2, r.top + r.height / 2];
            }})()"""
        )
        if not pt:
            raise RuntimeError(f"Locator not found: {js_locator}")
        return float(pt[0]), float(pt[1])

    async def snap(self, out_dir: Path, idx: int, events: list[dict]) -> int:
        res = await self.cdp("Page.captureScreenshot", {"format": "png"})
        data = base64.b64decode(res["data"])
        (out_dir / f"f_{idx:04d}.png").write_bytes(data)
        events.append({"frame": idx, "x": round(self.cursor[0], 1), "y": round(self.cursor[1], 1)})
        return idx + 1

    async def glide(self, out_dir: Path, idx: int, events: list[dict], tx: float, ty: float, steps: int = 8) -> int:
        sx, sy = self.cursor
        for i in range(1, steps + 1):
            p = i / steps
            # smoothstep
            e = p * p * (3 - 2 * p)
            cx = sx + (tx - sx) * e
            cy = sy + (ty - sy) * e
            self.cursor = [cx, cy]
            await self.cdp("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": cx, "y": cy})
            idx = await self.snap(out_dir, idx, events)
        return idx

    async def click_at(self, out_dir: Path, idx: int, events: list[dict], x: float, y: float) -> int:
        idx = await self.glide(out_dir, idx, events, x, y, steps=7)
        await self.cdp("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1})
        await asyncio.sleep(0.05)
        await self.cdp("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1})
        events[-1]["click"] = True
        await asyncio.sleep(0.25)
        idx = await self.snap(out_dir, idx, events)
        return idx

    async def scroll_smooth(self, out_dir: Path, idx: int, events: list[dict], dy_total: float, steps: int = 8) -> int:
        per = dy_total / steps
        for _ in range(steps):
            await self.eval_js(f"window.scrollBy(0, {per})")
            await asyncio.sleep(0.04)
            idx = await self.snap(out_dir, idx, events)
        return idx

    async def scroll_drawer(self, out_dir: Path, idx: int, events: list[dict], dy_total: float, steps: int = 8) -> int:
        per = dy_total / steps
        for _ in range(steps):
            await self.eval_js(
                f"""(() => {{
                    const dlg = document.querySelector('[role=dialog]');
                    if (!dlg) return;
                    const els = [dlg, ...dlg.querySelectorAll('*')].filter(el => el.scrollHeight > el.clientHeight + 20);
                    const sc = els.sort((a, b) => (b.scrollHeight - b.clientHeight) - (a.scrollHeight - a.clientHeight))[0];
                    if (sc) sc.scrollBy(0, {per});
                }})()"""
            )
            await asyncio.sleep(0.05)
            idx = await self.snap(out_dir, idx, events)
        return idx

    async def hold(self, out_dir: Path, idx: int, events: list[dict], frames: int = 6, sleep_s: float = 0.08) -> int:
        for _ in range(frames):
            await asyncio.sleep(sleep_s)
            idx = await self.snap(out_dir, idx, events)
        return idx

    async def run_capture(self) -> None:
        CAP_DIR.mkdir(parents=True, exist_ok=True)
        temp_run_id = None

        # 1. Dashboard (Scene 3C)
        d = CAP_DIR / "cap_dashboard"
        d.mkdir(parents=True, exist_ok=True)
        ev, idx = [], 0
        await self.goto(f"{FRONTEND_URL}/", 1.2)
        idx = await self.snap(d, idx, ev)
        idx = await self.hold(d, idx, ev, frames=8)
        idx = await self.scroll_smooth(d, idx, ev, 240, steps=6)
        idx = await self.hold(d, idx, ev, frames=6)
        self.manifest["cap_dashboard"] = {"dir": str(d), "frames": idx, "events": ev}
        print("Captured cap_dashboard:", idx, "frames")

        # 2. Verify Workspace + Load Set 1 + Enable arXiv + Parse Preview + Live Run -> V01 (Scenes 5A & 5B)
        d = CAP_DIR / "cap_verify_parse"
        d.mkdir(parents=True, exist_ok=True)
        ev, idx = [], 0
        vx, vy = await self.find_center("Array.from(document.querySelectorAll('a')).find(a => a.textContent.trim() === 'Verify')")
        idx = await self.click_at(d, idx, ev, vx, vy)
        await asyncio.sleep(0.7)
        idx = await self.hold(d, idx, ev, frames=5)

        bx, by = await self.find_center("Array.from(document.querySelectorAll('button')).find(b => b.textContent.trim() === 'Bibliography')")
        idx = await self.click_at(d, idx, ev, bx, by)

        sx, sy = await self.find_center("Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Set 1'))")
        idx = await self.click_at(d, idx, ev, sx, sy)
        await asyncio.sleep(0.3)

        # Ensure arXiv is checked
        arxiv_checked = await self.eval_js("document.body.innerText.includes('arXiv') && Array.from(document.querySelectorAll('[role=checkbox], input[type=checkbox]')).some(el => (el.parentElement?.innerText || '').includes('arXiv') && (el.getAttribute('data-state')==='checked' || el.checked))")
        if not arxiv_checked:
            ax, ay = await self.find_center("Array.from(document.querySelectorAll('button[role=checkbox], label')).find(el => el.innerText.includes('arXiv'))")
            idx = await self.click_at(d, idx, ev, ax, ay)

        px, py = await self.find_center("Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Preview parsed entries'))")
        idx = await self.click_at(d, idx, ev, px, py)
        await asyncio.sleep(0.8)
        idx = await self.scroll_smooth(d, idx, ev, 440, steps=7)
        idx = await self.hold(d, idx, ev, frames=8)
        self.manifest["cap_verify_parse"] = {"dir": str(d), "frames": idx, "events": ev}
        print("Captured cap_verify_parse:", idx, "frames")

        # Click Run verification and land on live Run Results for V01
        d = CAP_DIR / "cap_verify_run_v01"
        d.mkdir(parents=True, exist_ok=True)
        ev, idx = [], 0
        rx, ry = await self.find_center("Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Run verification'))")
        idx = await self.click_at(d, idx, ev, rx, ry)
        for _ in range(30):
            await asyncio.sleep(0.35)
            idx = await self.snap(d, idx, ev)
            url = await self.eval_js("window.location.href")
            if "/runs/" in url:
                temp_run_id = url.split("/runs/")[1].split("?")[0].split("/")[0]
                await asyncio.sleep(0.6)
                break
        # Open V01 inspector row and scroll through fields, citation corrections & sources
        row_x, row_y = await self.find_center("document.querySelector('tbody tr') || Array.from(document.querySelectorAll('tr, button')).find(e => e.innerText.includes('Fabrication and errors'))")
        idx = await self.click_at(d, idx, ev, row_x, row_y)
        await asyncio.sleep(0.6)
        idx = await self.hold(d, idx, ev, frames=8)
        idx = await self.scroll_drawer(d, idx, ev, 420, steps=6)
        idx = await self.hold(d, idx, ev, frames=8)
        idx = await self.scroll_drawer(d, idx, ev, 420, steps=6)
        idx = await self.hold(d, idx, ev, frames=8)
        self.manifest["cap_verify_run_v01"] = {"dir": str(d), "frames": idx, "events": ev, "temp_run_id": temp_run_id}
        print("Captured cap_verify_run_v01:", idx, "frames | temp_run_id=", temp_run_id)

        # 3. F01 Metadata Mismatch (Scene 5C)
        d = CAP_DIR / "cap_tc03_f01"
        d.mkdir(parents=True, exist_ok=True)
        ev, idx = [], 0
        await self.goto(f"{FRONTEND_URL}/runs/{RUN_IDS['set03']}", 1.0)
        idx = await self.snap(d, idx, ev)
        r0x, r0y = await self.find_center("Array.from(document.querySelectorAll('tbody tr')).find(r => r.innerText.includes('Attention Is All You Need')) || document.querySelector('tbody tr')")
        idx = await self.click_at(d, idx, ev, r0x, r0y)
        await asyncio.sleep(0.5)
        idx = await self.hold(d, idx, ev, frames=8)
        idx = await self.scroll_drawer(d, idx, ev, 450, steps=6)
        idx = await self.hold(d, idx, ev, frames=10)
        self.manifest["cap_tc03_f01"] = {"dir": str(d), "frames": idx, "events": ev}
        print("Captured cap_tc03_f01:", idx, "frames")

        # 4. I01 Incomplete + U01 Unresolved + Provider Traces (Scene 5D)
        d = CAP_DIR / "cap_i01_u01"
        d.mkdir(parents=True, exist_ok=True)
        ev, idx = [], 0
        await self.goto(f"{FRONTEND_URL}/runs/{RUN_IDS['set02']}", 1.0)
        r0x, r0y = await self.find_center("document.querySelector('tbody tr')")
        idx = await self.click_at(d, idx, ev, r0x, r0y)
        await asyncio.sleep(0.5)
        idx = await self.hold(d, idx, ev, frames=8)
        idx = await self.scroll_drawer(d, idx, ev, 360, steps=5)
        idx = await self.hold(d, idx, ev, frames=6)
        await self.goto(f"{FRONTEND_URL}/runs/{RUN_IDS['set04']}", 1.0)
        u0x, u0y = await self.find_center("document.querySelector('tbody tr')")
        idx = await self.click_at(d, idx, ev, u0x, u0y)
        await asyncio.sleep(0.5)
        idx = await self.hold(d, idx, ev, frames=6)
        idx = await self.scroll_drawer(d, idx, ev, 680, steps=7)
        idx = await self.hold(d, idx, ev, frames=10)
        self.manifest["cap_i01_u01"] = {"dir": str(d), "frames": idx, "events": ev}
        print("Captured cap_i01_u01:", idx, "frames")

        # 5. E02 Retraction Integrity (Scene 5E)
        d = CAP_DIR / "cap_tc05_e02"
        d.mkdir(parents=True, exist_ok=True)
        ev, idx = [], 0
        await self.goto(f"{FRONTEND_URL}/runs/{RUN_IDS['set05']}", 1.0)
        e2x, e2y = await self.find_center("Array.from(document.querySelectorAll('tbody tr')).find(r => r.innerText.includes('Lancet') || r.innerText.includes('Wakefield'))")
        idx = await self.click_at(d, idx, ev, e2x, e2y)
        await asyncio.sleep(0.6)
        idx = await self.hold(d, idx, ev, frames=8)
        idx = await self.scroll_drawer(d, idx, ev, 360, steps=5)
        idx = await self.hold(d, idx, ev, frames=10)
        self.manifest["cap_tc05_e02"] = {"dir": str(d), "frames": idx, "events": ev}
        print("Captured cap_tc05_e02:", idx, "frames")

        # 6. Post-audit APA7/IEEE/BibTeX copy + export menu on Set 1 (Scene 5F)
        d = CAP_DIR / "cap_post_audit"
        d.mkdir(parents=True, exist_ok=True)
        ev, idx = [], 0
        await self.goto(f"{FRONTEND_URL}/runs/{RUN_IDS['set01']}", 1.0)
        r0x, r0y = await self.find_center("document.querySelector('tbody tr')")
        idx = await self.click_at(d, idx, ev, r0x, r0y)
        await asyncio.sleep(0.4)
        idx = await self.scroll_drawer(d, idx, ev, 720, steps=6)
        idx = await self.hold(d, idx, ev, frames=6)
        cx, cy = await self.find_center("Array.from(document.querySelectorAll('[role=dialog] button')).find(b => b.innerText.includes('Close'))")
        idx = await self.click_at(d, idx, ev, cx, cy)
        await asyncio.sleep(0.3)
        ex, ey = await self.find_center("Array.from(document.querySelectorAll('button')).find(b => b.textContent.trim().startsWith('Export'))")
        idx = await self.click_at(d, idx, ev, ex, ey)
        await asyncio.sleep(0.4)
        idx = await self.hold(d, idx, ev, frames=8)
        self.manifest["cap_post_audit"] = {"dir": str(d), "frames": idx, "events": ev}
        print("Captured cap_post_audit:", idx, "frames")

        # 7. Prompt Lab UI — click Run comparison to render real cards! (Scene 6)
        d = CAP_DIR / "cap_prompt_lab"
        d.mkdir(parents=True, exist_ok=True)
        ev, idx = [], 0
        await self.goto(f"{FRONTEND_URL}/prompts", 1.1)
        idx = await self.hold(d, idx, ev, frames=5)
        plx, ply = await self.find_center("Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Run dry run') || b.innerText.includes('Compare') || b.innerText.includes('Run'))")
        idx = await self.click_at(d, idx, ev, plx, ply)
        await asyncio.sleep(2.2)
        idx = await self.scroll_smooth(d, idx, ev, 480, steps=7)
        idx = await self.hold(d, idx, ev, frames=10)
        self.manifest["cap_prompt_lab"] = {"dir": str(d), "frames": idx, "events": ev}
        print("Captured cap_prompt_lab:", idx, "frames")

        # Clean up temporary duplicate verify run so pre-existing SQLite audit table counts stay preserved cleanly
        if temp_run_id and temp_run_id not in RUN_IDS.values():
            with httpx.Client(trust_env=False, timeout=10.0) as client:
                client.delete(f"{BACKEND_URL}/api/runs/{temp_run_id}")
            print("Cleaned up temporary recording run:", temp_run_id)

        # 8. History + Filter + Reload (Scene 8)
        d = CAP_DIR / "cap_history"
        d.mkdir(parents=True, exist_ok=True)
        ev, idx = [], 0
        await self.goto(f"{FRONTEND_URL}/history", 1.1)
        idx = await self.hold(d, idx, ev, frames=6)
        sx, sy = await self.find_center("document.querySelector('input[placeholder*=\"Search\"]')")
        idx = await self.click_at(d, idx, ev, sx, sy)
        await self.cdp("Input.insertText", {"text": "CS33"})
        await asyncio.sleep(0.4)
        idx = await self.hold(d, idx, ev, frames=6)
        await self.cdp("Page.reload")
        await asyncio.sleep(1.1)
        idx = await self.hold(d, idx, ev, frames=8)
        self.manifest["cap_history"] = {"dir": str(d), "frames": idx, "events": ev}
        print("Captured cap_history:", idx, "frames")

        (CAP_DIR / "capture_manifest.json").write_text(json.dumps(self.manifest, indent=2), encoding="utf-8")


async def main() -> None:
    drv = CDPDriver()
    await drv.start()
    try:
        await drv.run_capture()
    finally:
        await drv.stop()


if __name__ == "__main__":
    asyncio.run(main())
