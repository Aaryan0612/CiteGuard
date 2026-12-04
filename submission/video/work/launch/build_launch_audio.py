from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from sarvamai import SarvamAI
from sarvamai.play import save

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "work"
OUT = WORK / "launch"
RAW = OUT / "vo"
LINES = [
    (0.30, 4.00, "A citation can look perfect. And still be wrong."),
    (4.25, 8.75, "The author. The year. The venue. Even the D O I."),
    (9.15, 15.30, "CiteGuard checks every field against scholarly records."),
    (16.00, 21.90, "Compare the metadata. Follow the evidence to its source."),
    (23.75, 30.30, "No record is not proof of fabrication. Uncertainty stays visible."),
    (32.00, 38.00, "CiteGuard. Verify the reference. Inspect the evidence."),
]


def duration(path: Path) -> float:
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)
    ], text=True).strip())


def main() -> None:
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        raise SystemExit("SARVAM_API_KEY is missing from the environment.")
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    client = SarvamAI(api_subscription_key=key)
    timeline = []
    inputs = ["-f", "lavfi", "-t", "40", "-i", "anullsrc=r=48000:cl=stereo"]
    filters = ["[0:a]anull[base]"]
    labels = ["[base]"]
    for i, (start, end, text) in enumerate(LINES, 1):
        path = RAW / f"L{i:02}.wav"
        if not path.exists():
            resp = client.text_to_speech.convert(
                text=text, model="bulbul:v4-flash", speaker="shubh_en_narration",
                language_code="en-IN", pace=0.98, temperature=0.72,
                output_audio_codec="wav", speech_sample_rate=48000,
            )
            save(resp, str(path))
        raw_dur = duration(path)
        slot = end - start
        speed = max(1.0, min(1.14, raw_dur / slot))
        tuned = OUT / f"L{i:02}_timed.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-af", f"atempo={speed:.5f},apad,atrim=0:{slot:.3f}", "-ar", "48000", "-ac", "2", str(tuned)], check=True)
        actual = duration(tuned)
        inputs.extend(["-i", str(tuned)])
        idx = i
        delay = round(start * 1000)
        filters.append(f"[{idx}:a]adelay={delay}|{delay}[v{idx}]")
        labels.append(f"[v{idx}]")
        timeline.append({"start": start, "end": end, "text": text.replace("D O I", "DOI"), "audio_seconds": round(raw_dur, 3), "placed_seconds": round(actual, 3)})
    filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,atrim=0:40,aresample=48000[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[out]", "-c:a", "pcm_s16le", str(OUT / "launch_vo.wav")], check=True)
    (OUT / "timing.json").write_text(json.dumps(timeline, indent=2) + "\n")
    print(f"Sarvam voice segments: {len(timeline)}; total characters: {sum(len(x[2]) for x in LINES)}")
    for item in timeline:
        print(f"{item['start']:.2f}-{item['end']:.2f}s | {item['text']}")


if __name__ == "__main__":
    main()
