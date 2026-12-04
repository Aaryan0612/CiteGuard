from __future__ import annotations

import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
WORK = BASE / "work"
TIMELINE = json.loads((WORK / "timeline.json").read_text(encoding="utf-8"))


def tc(value: float) -> str:
    ms = int(round(value * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def fmt_scene_name(name: str) -> str:
    return {
        "scene1": "Scene 1 — Cinematic Hook & Launch Opening",
        "scene2": "Scene 2 — The Citation Identity Card",
        "scene3": "Scene 3 — Introducing CiteGuard",
        "scene4": "Scene 4 — How CiteGuard Works",
        "scene5a": "Scene 5A — Open Verify & Choose Input",
        "scene5b": "Scene 5B — Genuine Match (V01)",
        "scene5c": "Scene 5C — Incorrect Metadata (F01)",
        "scene5d": "Scene 5D — Incomplete vs Unresolved",
        "scene5e": "Scene 5E — Retraction Integrity (E02)",
        "scene5f": "Scene 5F — Review & Export",
        "scene6": "Scene 6 — Prompt Engineering Lab",
        "scene7": "Scene 7 — Controlled Evaluation",
        "scene8": "Scene 8 — Verification History",
        "scene9": "Scene 9 — Technical Architecture",
        "scene10": "Scene 10 — Limitations & Closing",
    }[name]


def write_script() -> None:
    teaser = TIMELINE["teaser_segments"]
    scenes = TIMELINE["scenes"]
    total_words = TIMELINE["total_words"]
    cues = sum(1 for _ in re.finditer(r"(?m)^\d+$", (BASE / "CiteGuard_Demo_Captions.srt").read_text(encoding="utf-8")))
    out = [
        "# CiteGuard — Video Narration & Caption Script",
        "",
        "**Voice:** Sarvam AI Bulbul v4 Flash, `shubh_en_narration`, English (India); generated in short segments and pitch-preservingly accelerated in post.  ",
        "**Audio:** Original D-major piano/strings score, more present under narration, with restrained event cues and a -1.5 dB true-peak ceiling.  ",
        f"**Master runtime:** `{TIMELINE['master_duration']:.2f}s` ({TIMELINE['master_duration']/60:.2f} min); **{total_words} spoken words**.  ",
        f"**Teaser runtime:** `{TIMELINE['teaser_duration']:.2f}s`; **{sum(len(s['text'].split()) for s in teaser)} spoken words**.  ",
        f"**Captions:** [CiteGuard_Demo_Captions.srt](CiteGuard_Demo_Captions.srt), {cues} synchronized cues; matching readable text is on screen.",
        "",
        "---",
        "",
        "## Launch Teaser",
        "",
    ]
    for seg in teaser:
        out.append(f"> **{seg['id']} (`{tc(seg['start'])}–{tc(seg['end'])}`):** {seg['text']}")
        out.append("")
    out.extend(["---", "", "## Submission Demonstration", ""])
    for scene in scenes:
        out.append(f"### {fmt_scene_name(scene['scene'])} (`{tc(scene['start'])}–{tc(scene['end'])}`)")
        out.append("")
        for seg in scene["segments"]:
            out.append(f"- **{seg['id']} (`{tc(seg['start'])}–{tc(seg['end'])}`):** {seg['text']}")
        out.append("")
    (BASE / "CiteGuard_Video_Script.md").write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")


def update_storyboard_windows() -> None:
    p = BASE / "CiteGuard_Storyboard.md"
    text = p.read_text(encoding="utf-8")
    by = {sc["scene"]: sc for sc in TIMELINE["scenes"]}
    windows = [
        ("1", by["scene1"]["start"], by["scene1"]["end"]),
        ("2", by["scene2"]["start"], by["scene2"]["end"]),
        ("3", by["scene3"]["start"], by["scene3"]["end"]),
        ("4", by["scene4"]["start"], by["scene4"]["end"]),
        ("5A", by["scene5a"]["start"], by["scene5a"]["end"]),
        ("5B", by["scene5b"]["start"], by["scene5b"]["end"]),
        ("5C", by["scene5c"]["start"], by["scene5c"]["end"]),
        ("5D", by["scene5d"]["start"], by["scene5d"]["end"]),
        ("5E", by["scene5e"]["start"], by["scene5e"]["end"]),
        ("5F", by["scene5f"]["start"], by["scene5f"]["end"]),
        ("6", by["scene6"]["start"], by["scene6"]["end"]),
        ("7", by["scene7"]["start"], by["scene7"]["end"]),
        ("8", by["scene8"]["start"], by["scene8"]["end"]),
        ("9", by["scene9"]["start"], by["scene9"]["end"]),
        ("10", by["scene10"]["start"], by["scene10"]["end"]),
    ]
    for label, start, end in windows:
        prefix = f"| **{label}** |"
        updated = []
        for line in text.splitlines():
            if line.startswith(prefix):
                line = re.sub(r"`[^`]+`", f"`{tc(start)}–{tc(end)}`", line, count=1)
                line = re.sub(r"\(`[^`]+`\)", f"(`{end-start:.2f}s`)", line, count=1)
            updated.append(line)
        text = "\n".join(updated)
    p.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    write_script()
    update_storyboard_windows()
    print("Synchronized script and storyboard timings with Sarvam-generated audio.")
