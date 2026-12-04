from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from sarvamai import SarvamAI
from sarvamai.play import save

WORK = Path("/Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/AI_tools/CiteGuard/submission/video/work")
AUDIO_DIR = WORK / "audio"
VO_DIR = AUDIO_DIR / "vo"
VIDEO_DIR = Path("/Users/aaryan_kuchekar/Documents/ITM/Sem3/sprint2/AI_tools/CiteGuard/submission/video")

MODEL = "bulbul:v4-flash"
SPEAKER = "shubh_en_narration"
LANGUAGE = "en-IN"
PACE = 0.94
TEMPERATURE = 0.72

# (id, scene, gap_before_s, subtitle_display_text, tts_phonetic_text)
TEASER_LINES = [
    ("T01", "hook", 0.30, "AI citations look real. Correct layout, believable journals, even a DOI.", "A I citations look real. Correct layout, believable journals, even a D O I."),
    ("T02", "tension", 0.38, "Until the author is wrong, the year slips, or the link breaks.", "Until the author is wrong, the year slips, or the link breaks."),
    ("T03", "reveal", 0.38, "Meet CiteGuard. It checks Crossref, OpenAlex, and arXiv, field by field.", "Meet CiteGuard. It checks Crossref, OpenAlex, and archive, field by field."),
    ("T04", "outro", 0.32, "CiteGuard. Verify the reference. Inspect the evidence.", "CiteGuard. Verify the reference. Inspect the evidence."),
]

MASTER_LINES = [
    # Scene 1: 00:00 - 00:25
    ("S01a", "scene1", 0.55, "Imagine preparing a research assignment. You ask an AI tool for academic references, and the list looks completely genuine.", "Imagine preparing a research assignment. You ask an A I tool for academic references, and the list looks completely genuine."),
    ("S01b", "scene1", 0.45, "But what if an author is wrong, the journal doesn't match, or the paper isn't in your sources?", "But what if an author is wrong, the journal doesn't match, or the paper isn't in your sources?"),
    ("S01c", "scene1", 0.45, "Meet CiteGuard — an evidence-first academic reference verifier.", "Meet CiteGuard: an evidence-first academic reference verifier."),
    # Scene 2: Identity card problem (~35s)
    ("S02a", "scene2", 1.35, "Think of a citation as a research paper's identity card. It tells readers which published study we are talking about.", "Think of a citation as a research paper's identity card. It tells readers which published study we are talking about."),
    ("S02b", "scene2", 0.45, "Every academic citation carries bibliographic metadata: the paper's title, author names, publication year, journal or conference, and a persistent DOI — a permanent serial number for a digital publication — or an arXiv ID.", "Every academic citation carries bibliographic metadata: the paper's title, author names, publication year, journal or conference, and a persistent D O I, a permanent serial number for a digital publication, or an archive I D."),
    ("S02c", "scene2", 0.45, "Just like an altered ID card, a citation can display a genuine paper title paired with a wrong author, wrong year, swapped journal, or broken DOI.", "Just like an altered I D card, a citation can display a genuine paper title paired with a wrong author, wrong year, swapped journal, or broken D O I."),
    ("S02d", "scene2", 0.45, "Before trusting a reference in your own work, you need to verify those details against the original scholarly record.", "Before trusting a reference in your own work, you need to verify those details against the original scholarly record."),
    # Scene 3: Introducing CiteGuard (~26s)
    ("S03a", "scene3", 1.35, "That is why we built CiteGuard: an evidence-first academic reference verification system designed to help students and researchers check bibliographies before submitting.", "That is why we built CiteGuard: an evidence-first academic reference verification system designed to help students and researchers check bibliographies before submitting."),
    ("S03b", "scene3", 0.45, "University students, research scholars, academic reviewers, and anyone checking references can inspect real evidence instead of guessing.", "University students, research scholars, academic reviewers, and anyone checking references can inspect real evidence instead of guessing."),
    ("S03c", "scene3", 0.45, "Here on the live CiteGuard Dashboard, saved audits, provider coverage, and clear status summaries are immediately accessible.", "Here on the live CiteGuard Dashboard, saved audits, provider coverage, and clear status summaries are immediately accessible."),
    # Scene 4: How CiteGuard works (~28s)
    ("S04a", "scene4", 1.35, "Behind the dashboard runs a clean five-step workflow. Paste your reference or bibliography, and CiteGuard extracts its metadata cleanly while preserving your original text unchanged.", "Behind the dashboard runs a clean five-step workflow. Paste your reference or bibliography, and CiteGuard extracts its metadata cleanly while preserving your original text unchanged."),
    ("S04b", "scene4", 0.45, "Crossref, OpenAlex, and arXiv work like large academic catalogues. CiteGuard searches these catalogues, retrieves publication information, and compares submitted fields against recorded metadata.", "Crossref, OpenAlex, and archive work like large academic catalogues. CiteGuard searches these catalogues, retrieves publication information, and compares submitted fields against recorded metadata."),
    ("S04c", "scene4", 0.45, "Optional Gemini extraction assists with messy formatting, while deterministic matching rules using scholarly records always decide the verification result.", "Optional Gemini extraction assists with messy formatting, while deterministic matching rules using scholarly records always decide the verification result."),
    # Scene 5A: Open Verify (~26s)
    ("S05a", "scene5a", 1.35, "Let's explore the live application. From the Dashboard, we navigate to Verify.", "Let's explore the live application. From the Dashboard, we navigate to Verify."),
    ("S05b", "scene5a", 0.45, "You can paste a single DOI, a paper title, an arXiv ID, BibTeX, or a full reference list up to twenty citations. CiteGuard audits pasted reference text rather than uploading complete research-paper PDFs.", "You can paste a single D O I, a paper title, an archive I D, bib-teck, or a full reference list up to twenty citations. CiteGuard audits pasted reference text rather than uploading complete research paper P D Fs."),
    ("S05c", "scene5a", 0.45, "Selecting Bibliography mode, we load Set One Valid, enable arXiv alongside Crossref and OpenAlex, and preview parsed entries cleanly at zero API cost.", "Selecting Bibliography mode, we load Set One Valid, enable archive alongside Crossref and OpenAlex, and preview parsed entries cleanly at zero A P I cost."),
    # Scene 5B: Valid reference V01 (~32s)
    ("S05d", "scene5b", 1.25, "Clicking Run Verification queries the live scholarly catalogues. Opening Reference Zero One — Walters and Wilder, 2023 — shows Verified Match.", "Clicking Run Verification queries the live scholarly catalogues. Opening Reference Zero One, Walters and Wilder, twenty twenty-three, shows Verified Match."),
    ("S05e", "scene5b", 0.45, "The system found a strong matching publication record, and every comparable field agrees: title, authors, year, Scientific Reports volume 13 issue 1 article 14045, and the resolved DOI.", "The system found a strong matching publication record, and every comparable field agrees: title, authors, year, Scientific Reports volume thirteen issue one article fourteen zero four five, and the resolved D O I."),
    ("S05f", "scene5b", 0.45, "Direct evidence links to Crossref and OpenAlex sit beside the comparison so any human reviewer can verify the underlying publication record.", "Direct evidence links to Crossref and OpenAlex sit beside the comparison so any human reviewer can verify the underlying publication record."),
    # Scene 5C: Metadata mismatch F01 (~31s)
    ("S05g", "scene5c", 1.25, "Next, let's check an altered reference: Vaswani and Smith, 2019, Attention Is All You Need, Nature. CiteGuard returns Metadata Mismatch.", "Next, let's check an altered reference: Vaswani and Smith, twenty nineteen, Attention Is All You Need, Nature. CiteGuard returns Metadata Mismatch."),
    ("S05h", "scene5c", 0.45, "Notice something important. CiteGuard does not simply search for the title and stop when it finds something similar. It compares individual fields to catch a real paper cited inaccurately.", "Notice something important. CiteGuard does not simply search for the title and stop when it finds something similar. It compares individual fields to catch a real paper cited inaccurately."),
    ("S05i", "scene5c", 0.45, "Against live arXiv record 1706.03762, CiteGuard clearly exposes the author mismatch for J. Smith, year 2019 versus 2017, and venue Nature.", "Against live archive record seventeen zero six dot zero three seven six two, CiteGuard clearly exposes the author mismatch for J. Smith, year twenty nineteen versus twenty seventeen, and venue Nature."),
    # Scene 5D: Incomplete & Unresolved (~30s)
    ("S05j", "scene5d", 1.25, "Next, compare two distinct outcomes. Submitting Walters and Wilder without year, journal, or DOI yields Incomplete while preserving the raw citation unchanged.", "Next, compare two distinct outcomes. Submitting Walters and Wilder without year, journal, or D O I yields Incomplete while preserving the raw citation unchanged."),
    ("S05k", "scene5d", 0.45, "By contrast, our synthetic Kulkarni and Vance reference returns Unresolved. Incomplete means details are missing. Unresolved means no reliable match was established in searched sources — never proof of fabrication.", "By contrast, our synthetic Kulkarni and Vance reference returns Unresolved. Incomplete means details are missing. Unresolved means no reliable match was established in searched sources, never proof of fabrication."),
    ("S05l", "scene5d", 0.45, "Opening provider traces confirms Crossref and OpenAlex ran title searches plus a 404 DOI lookup cleanly.", "Opening provider traces confirms Crossref and OpenAlex ran title searches plus a four zero four D O I lookup cleanly."),
    # Scene 5E: Retraction integrity E02 (~25s)
    ("S05m", "scene5e", 1.25, "Now inspect Wakefield and colleagues, 1998 in The Lancet. CiteGuard assigns Verified Match for identity alongside a separate Retraction Notice flag.", "Now inspect Wakefield and colleagues, nineteen ninety-eight in The Lancet. CiteGuard assigns Verified Match for identity alongside a separate Retraction Notice flag."),
    ("S05n", "scene5e", 0.45, "This distinction matters. A publication can genuinely exist and still have been retracted. CiteGuard keeps identity status separate from integrity flags and links the retraction DOI.", "This distinction matters. A publication can genuinely exist and still have been retracted. CiteGuard keeps identity status separate from integrity flags and links the retraction D O I."),
    # Scene 5F: After verification (~16s)
    ("S05o", "scene5f", 1.20, "After inspecting evidence, users review field mismatches, compare retrieved candidates, copy verified APA 7, IEEE, or BibTeX corrections only when unambiguous, log human notes, and export a complete report.", "After inspecting evidence, users review field mismatches, compare retrieved candidates, copy verified A P A seven, I triple E, or bib-teck corrections only when unambiguous, log human notes, and export a complete report."),
    # Scene 6: Prompt Lab (~48s)
    ("S06a", "scene6", 1.35, "Inside CiteGuard's Prompt Lab, we tested three prompt designs across five references on live Gemini 3.5 Flash Lite.", "Inside CiteGuard's Prompt Lab, we tested three prompt designs across five references on live Gemini three point five Flash Lite."),
    ("S06b", "scene6", 0.45, "V1 used a minimal naive instruction. V2 added structured auditor constraints. V3 injected live Crossref, OpenAlex, and arXiv candidate records right into the prompt.", "V1 used a minimal naive instruction. V2 added structured auditor constraints. V3 injected live Crossref, OpenAlex, and archive candidate records right into the prompt."),
    ("S06c", "scene6", 0.45, "An AI model can sound confident even when wrong. Better prompts improve clarity and formatting, yet prompts alone cannot establish scholarly truth.", "An A I model can sound confident even when wrong. Better prompts improve clarity and formatting, yet prompts alone cannot establish scholarly truth."),
    ("S06d", "scene6", 0.45, "In sequential live testing, 14 of 15 outputs completed alongside one transient service error. V1 matched just 2 of 5 labels and invented a wrong journal. V2 matched 5 completed runs yet speculated on synthetic text. V3 stayed record-grounded yet called incomplete I01 verified match — proving deterministic rules remain essential.", "In sequential live testing, fourteen of fifteen outputs completed alongside one transient service error. V1 matched just two of five labels and invented a wrong journal. V2 matched five completed runs yet speculated on synthetic text. V3 stayed record-grounded yet called incomplete I zero one verified match, proving deterministic rules remain essential."),
    # Scene 7: Evaluation & results (~35s)
    ("S07a", "scene7", 1.35, "To evaluate CiteGuard rigorously, we tested five reference sets of three entries each: Valid, Incomplete, Incorrect Frankenstein, Unresolved Synthetic, and Edge Cases — 15 references and five formal tests.", "To evaluate CiteGuard rigorously, we tested five reference sets of three entries each: Valid, Incomplete, Incorrect Frankenstein, Unresolved Synthetic, and Edge Cases: fifteen references and five formal tests."),
    ("S07b", "scene7", 0.45, "Across this controlled evaluation, all five formal tests TC01 through TC05 passed, and all 15 primary classifications matched our frozen ground truth with zero false positives.", "Across this controlled evaluation, all five formal tests T C zero one through T C zero five passed, and all fifteen primary classifications matched our frozen ground truth with zero false positives."),
    ("S07c", "scene7", 0.45, "These results describe our small, controlled evaluation dataset. They should not be interpreted as proof of 100 percent accuracy across all academic references.", "These results describe our small, controlled evaluation dataset. They should not be interpreted as proof of one hundred percent accuracy across all academic references."),
    # Scene 8: History & SQLite (~25s)
    ("S08a", "scene8", 1.35, "Opening History shows persistence across sessions. CiteGuard saves every audit using SQLite — a self-contained database right on disk — so earlier checks survive reloads and restarts.", "Opening History shows persistence across sessions. CiteGuard saves every audit using S Q Lite, a self-contained database right on disk, so earlier checks survive reloads and restarts."),
    ("S08b", "scene8", 0.45, "Every saved run retains submitted text, field differences, source snapshots, provider traces, human review history, and reproducible JSON, CSV, and PDF exports.", "Every saved run retains submitted text, field differences, source snapshots, provider traces, human review history, and reproducible J SON, C S V, and P D F exports."),
    # Scene 9: Simple Technical Architecture (~20s)
    ("S09a", "scene9", 1.35, "At the system level, five clean layers work together: React renders the interface, FastAPI handles backend requests, Crossref, OpenAlex, and arXiv serve as academic catalogues, deterministic rules classify every citation, and SQLite stores the full audit trail.", "At the system level, five clean layers work together: React renders the interface, Fast A P I handles backend requests, Crossref, OpenAlex, and archive serve as academic catalogues, deterministic rules classify every citation, and S Q Lite stores the full audit trail."),
    # Scene 10: Limitations & closing (~34s)
    ("S10a", "scene10", 1.35, "Before closing, let's note honest limitations. CiteGuard checks bibliographic identity and metadata rather than whether a paper supports in-text scientific claims. Full PDF upload is not implemented, coverage depends on enabled sources, unresolved never proves fabrication, ranking match scores are heuristics rather than probabilities, and Gemini stays optional.", "Before closing, let's note honest limitations. CiteGuard checks bibliographic identity and metadata rather than whether a paper supports in-text scientific claims. Full P D F upload is not implemented, coverage depends on enabled sources, unresolved never proves fabrication, ranking match scores are heuristics rather than probabilities, and Gemini stays optional."),
    ("S10b", "scene10", 0.75, "Academic work depends on trustworthy sources. CiteGuard helps make reference verification transparent by showing not just a verdict, but the evidence behind it. CiteGuard. Verify the reference. Inspect the evidence. Research with confidence.", "Academic work depends on trustworthy sources. CiteGuard helps make reference verification transparent by showing not just a verdict, but the evidence behind it. CiteGuard. Verify the reference. Inspect the evidence. Research with confidence."),
]


def probe_dur(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        text=True,
    ).strip()
    return float(out)


def fmt_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs = ms_total // 3600000
    rem = ms_total % 3600000
    mins = rem // 60000
    rem %= 60000
    secs = rem // 1000
    ms = rem % 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def split_caption_chunks(text: str, start: float, end: float) -> list[tuple[float, float, str]]:
    words = text.split()
    max_words = 11
    if len(words) <= max_words:
        return [(start, end, text)]
    chunks = [" ".join(words[i : i + max_words]) for i in range(0, len(words), max_words)]
    total_w = len(words)
    dur = end - start
    out = []
    cur = start
    for c in chunks:
        cw = len(c.split())
        cdur = dur * (cw / total_w)
        out.append((cur, min(end, cur + cdur), c))
        cur += cdur
    return out


def synthesize_batch(lines: list[tuple[str, str, float, str, str]]) -> tuple[list[dict], float]:
    VO_DIR.mkdir(parents=True, exist_ok=True)
    raw_dir = VO_DIR / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    api_key = os.environ.get("SARVAM_API_KEY")
    if not api_key:
        raise SystemExit("SARVAM_API_KEY is missing from the environment.")
    client = SarvamAI(api_subscription_key=api_key)
    pace_factor = 1.30 if lines is TEASER_LINES else 1.22

    segments = []
    cur_t = 0.0
    for lid, scene, gap, disp, spoken in lines:
        raw_wav = raw_dir / f"{lid}.wav"
        clean_wav = VO_DIR / f"{lid}.wav"
        if not raw_wav.exists() or raw_wav.stat().st_size < 1_000:
            response = client.text_to_speech.convert(
                text=spoken,
                model=MODEL,
                speaker=SPEAKER,
                language_code=LANGUAGE,
                pace=PACE,
                temperature=TEMPERATURE,
                output_audio_codec="wav",
                speech_sample_rate=48000,
            )
            save(response, str(raw_wav))
        else:
            print(f"Reusing generated Sarvam audio: {lid}")
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", "-i", str(raw_wav),
                "-af",
                "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,areverse,"
                f"silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,atempo={pace_factor:.2f},"
                "afade=t=in:st=0:d=0.008,loudnorm=I=-16:TP=-2:LRA=9",
                "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(clean_wav),
            ],
            check=True,
        )
        dur = probe_dur(clean_wav)
        start = cur_t + gap
        end = start + dur
        cur_t = end
        segments.append(
            {
                "id": lid,
                "scene": scene,
                "start": round(start, 3),
                "end": round(end, 3),
                "duration": round(dur, 3),
                "text": disp,
                "wav": str(clean_wav),
            }
        )
        print(f"{lid:5s} ({scene:7s}): {start:6.2f}s -> {end:6.2f}s ({dur:5.2f}s) | words={len(disp.split())}")
    return segments, cur_t


def build_voice_track(segments: list[dict], total_dur: float, out_wav: Path) -> None:
    inputs = ["-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=48000:cl=mono"]
    filters = []
    mix_labels = ["[0:a]"]
    for idx, seg in enumerate(segments, start=1):
        inputs.extend(["-i", seg["wav"]])
        ms = int(round(seg["start"] * 1000))
        filters.append(f"[{idx}:a]adelay={ms}|{ms}[d{idx}]")
        mix_labels.append(f"[d{idx}]")
    filters.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:normalize=0,aresample=48000[vo]")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[vo]", "-c:a", "pcm_s16le", "-ac", "2", str(out_wav)],
        check=True,
    )


def write_srt(segments: list[dict], srt_path: Path) -> None:
    srt_lines = []
    counter = 1
    for seg in segments:
        for st, en, txt in split_caption_chunks(seg["text"], seg["start"], seg["end"]):
            srt_lines.append(f"{counter}\n{fmt_srt_time(st)} --> {fmt_srt_time(en)}\n{txt}\n")
            counter += 1
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")


def main() -> None:
    print(f"=== Sarvam {MODEL} / {SPEAKER}: teaser ===")
    teaser_segs, t_end = synthesize_batch(TEASER_LINES)
    teaser_dur = max(22.0, round(t_end + 1.6, 2))
    build_voice_track(teaser_segs, teaser_dur, AUDIO_DIR / "teaser_vo.wav")
    write_srt(teaser_segs, WORK / "teaser" / "teaser_captions.srt")

    print(f"\n=== Sarvam {MODEL} / {SPEAKER}: master ===")
    master_segs, m_end = synthesize_batch(MASTER_LINES)
    master_dur = round(m_end + 3.4, 2)
    build_voice_track(master_segs, master_dur, AUDIO_DIR / "master_vo.wav")
    write_srt(master_segs, VIDEO_DIR / "CiteGuard_Demo_Captions.srt")

    scenes = []
    scene_order = []
    by_scene: dict[str, list[dict]] = {}
    for seg in master_segs:
        sc = seg["scene"]
        if sc not in by_scene:
            by_scene[sc] = []
            scene_order.append(sc)
        by_scene[sc].append(seg)

    for idx, sc in enumerate(scene_order):
        segs = by_scene[sc]
        start_t = 0.0 if idx == 0 else round(max(0.0, segs[0]["start"] - 0.65), 3)
        if idx + 1 < len(scene_order):
            next_segs = by_scene[scene_order[idx + 1]]
            end_t = round(max(segs[-1]["end"] + 0.55, next_segs[0]["start"] - 0.65), 3)
        else:
            end_t = master_dur
        scenes.append({"scene": sc, "start": start_t, "end": end_t, "duration": round(end_t - start_t, 3), "segments": segs})

    timeline = {
        "teaser_duration": teaser_dur,
        "teaser_segments": teaser_segs,
        "master_duration": master_dur,
        "total_words": sum(len(s["text"].split()) for s in master_segs),
        "wpm": round(sum(len(s["text"].split()) for s in master_segs) / (master_dur / 60.0), 1),
        "scenes": scenes,
    }
    (WORK / "timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    print(f"\nTeaser duration: {teaser_dur:.2f}s | Master duration: {master_dur:.2f}s ({timeline['total_words']} words, {timeline['wpm']} WPM)")


if __name__ == "__main__":
    main()
