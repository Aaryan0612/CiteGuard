from __future__ import annotations

import json
import subprocess
from pathlib import Path

WORK = Path("/Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/AI_tools/CiteGuard/submission/video/work")
AUDIO = WORK / "audio"
SFX = AUDIO / "sfx"


def build_sfx_track(cues: list[tuple[float, str, float]], total_dur: float, out_wav: Path) -> None:
    """Place deterministic procedural SFX hits onto a stereo timeline."""
    inputs = ["-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    filters = []
    labels = ["[0:a]"]
    for idx, (at_s, kind, vol_db) in enumerate(cues, start=1):
        wav = SFX / f"{kind}.wav"
        if not wav.exists():
            continue
        inputs.extend(["-i", str(wav)])
        ms = max(0, int(round(at_s * 1000)))
        filters.append(f"[{idx}:a]volume={vol_db}dB,adelay={ms}|{ms}[s{idx}]")
        labels.append(f"[s{idx}]")
    filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,aresample=48000[sfx]")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[sfx]", "-c:a", "pcm_s16le", "-ac", "2", str(out_wav)],
        check=True,
    )


def mix_ducked(vo_wav: Path, bed_wav: Path, sfx_wav: Path, dur: float, out_wav: Path) -> None:
    """Mix voice + sidechain-ducked music bed + subtle SFX with -1.5 dBTP limiter."""
    fc = (
        f"[0:a]aresample=48000,asplit=2[vo_sc][vo_mix];"
        f"[1:a]aresample=48000,volume=-7dB,afade=t=in:st=0:d=1.8,afade=t=out:st={max(0.5, dur - 3.0):.3f}:d=3.0[bed];"
        f"[bed][vo_sc]sidechaincompress=threshold=0.015:ratio=6:attack=35:release=420:makeup=1[ducked];"
        f"[2:a]aresample=48000,volume=-2dB[sfx_lvl];"
        f"[vo_mix][ducked][sfx_lvl]amix=inputs=3:normalize=0,volume=2dB,alimiter=limit=0.84:attack=5:release=50:level=false[out]"
    )
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(vo_wav), "-i", str(bed_wav), "-i", str(sfx_wav),
            "-filter_complex", fc, "-map", "[out]",
            "-t", f"{dur:.3f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav),
        ],
        check=True,
    )
    # Check loudness & peak via ffmpeg ebur128
    res = subprocess.run(
        ["ffmpeg", "-i", str(out_wav), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    lines = [ln.strip() for ln in res.stderr.splitlines() if any(k in ln for k in ("I:", "LRA:", "Peak:"))]
    print(out_wav.name, "->", " | ".join(lines[-4:]))


def main() -> None:
    tl = json.loads((WORK / "timeline.json").read_text())

    # Teaser cues reinforce the field reveal, live evidence and settled close.
    t_dur = tl["teaser_duration"]
    t_cues = [
        (0.05, "slide", -1.0),
        (5.55, "tick", -2.0),
        (6.30, "pop", -2.0),
        (8.85, "tick", -2.0),
        (10.20, "swish", -1.0),
        (10.45, "confirm", -1.5),
        (15.75, "glint", -2.0),
        (19.45, "confirm", -1.5),
    ]
    build_sfx_track(t_cues, t_dur, AUDIO / "teaser_sfx.wav")
    mix_ducked(AUDIO / "teaser_vo.wav", AUDIO / "teaser_bed.wav", AUDIO / "teaser_sfx.wav", t_dur, AUDIO / "teaser_mix.wav")

    # Master SFX cues: soft scene handoffs plus clear, sparse proof moments.
    m_dur = tl["master_duration"]
    scene_by_id = {sc["scene"]: sc for sc in tl["scenes"]}
    m_cues = [(0.05, "slide", -1.0)]
    for sc in tl["scenes"][1:]:
        m_cues.append((max(0.0, sc["start"] + 0.08), "swish", -5.0))
    moments = {
        "scene1": [(3.2, "tick", -3.0), (7.2, "pop", -1.0), (10.0, "tick", -3.0)],
        "scene2": [(7.0, "tick", -4.0), (9.8, "tick", -4.0), (12.2, "tick", -4.0), (14.4, "tick", -4.0), (16.8, "glint", -3.0), (22.0, "swish", -2.0)],
        "scene3": [(18.0, "confirm", -2.0)],
        "scene4": [(1.0, "tick", -3.0), (4.5, "tick", -3.0), (11.5, "tick", -3.0), (17.5, "tick", -3.0), (22.0, "confirm", -2.0)],
        "scene5a": [(5.0, "tick", -4.0), (16.0, "pop", -3.0)],
        "scene5b": [(8.0, "glint", -2.0), (20.0, "confirm", -2.0)],
        "scene5c": [(8.0, "pop", -1.0), (16.0, "tick", -2.0), (25.0, "tick", -2.0)],
        "scene5d": [(11.0, "tick", -3.0), (18.0, "pop", -2.0)],
        "scene5e": [(9.0, "glint", -2.0), (14.0, "pop", -2.0)],
        "scene5f": [(10.0, "confirm", -2.0)],
        "scene6": [(8.0, "tick", -3.0), (27.0, "pop", -2.0)],
        "scene7": [(7.0, "tick", -3.0), (17.0, "confirm", -1.0), (28.0, "glint", -2.0)],
        "scene8": [(5.0, "pop", -3.0), (16.0, "tick", -3.0)],
        "scene9": [(4.0, "tick", -3.0), (12.0, "confirm", -2.0)],
        "scene10": [(1.0, "swish", -3.0), (25.0, "confirm", -1.0)],
    }
    for scene_id, cues in moments.items():
        start = scene_by_id[scene_id]["start"]
        m_cues.extend((start + offset, kind, gain) for offset, kind, gain in cues)

    build_sfx_track(m_cues, m_dur, AUDIO / "master_sfx.wav")
    mix_ducked(AUDIO / "master_vo.wav", AUDIO / "master_bed.wav", AUDIO / "master_sfx.wav", m_dur, AUDIO / "master_mix.wav")


if __name__ == "__main__":
    main()
