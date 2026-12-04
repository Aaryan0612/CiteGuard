# CiteGuard — Video Quality-Control Report

**QA date:** 2026-12-05  
**Primary cinematic cut:** `CiteGuard_Launch_Film.mp4`  
**Supporting cuts:** `CiteGuard_Launch_Teaser.mp4` and `CiteGuard_Submission_Demo.mp4`

## Export checks

| File | Duration | Picture | Audio | Result |
|---|---:|---|---|---|
| `CiteGuard_Launch_Film.mp4` | 40.00 s | H.264, 1920×1080, 30 fps, 1,200 frames | AAC stereo, 40.00 s | Technical PASS |
| `CiteGuard_Launch_Teaser.mp4` | 22.00 s | H.264, 1920×1080, 30 fps, 660 frames | AAC stereo | Technical PASS |
| `CiteGuard_Submission_Demo.mp4` | 483.99 s | H.264, 1920×1080, 30 fps, 14,520 frames | AAC stereo; embedded `mov_text` captions | Technical PASS |

The master SRT contains 105 caption cues. Its final caption ends before the settled outro. The teaser and launch film render captions into the picture. The poster is sampled from the launch film at 39.20 s.

## Audio meter

Take One's final-film audio check on `CiteGuard_Launch_Film.mp4` reported:

- Integrated loudness: **−14.0 LUFS** (ffmpeg comparison −14.0 LUFS; 0.04 LU difference)
- Loudness range: **8.5 LU** (ffmpeg reports 8.6 LU)
- True peak: **−1.2 dBTP**
- Meter verdict: **PASS** (−14 LUFS ±1 LU; true peak at or below −1 dBTP)

Sarvam Bulbul v4 Flash supplies the narration (`shubh_en_narration`, en-IN). A piano/strings bed ducks under speech; restrained ticks, transitions, and confirmation sounds punctuate field checks and evidence. Narration is split into six short phrases with on-screen captions.

Earlier cuts were also measured: master −14.7 LUFS / 2.2 LU LRA / −1.7 dBTP; teaser −14.6 LUFS / 1.3 LU LRA / −1.3 dBTP.

## Picture and content checks

- Master black-frame scan at a 0.5 s threshold found no black gaps.
- Launch film opening explicitly labels the altered citation as an illustrative test entry.
- Product proof uses recorded CiteGuard screens and source evidence. No result claims were invented for the launch film.
- Unresolved is explicitly separated from fabricated; source coverage and metadata comparisons are shown.
- The poster and final exports are H.264/AAC-ready 1080p MP4 deliverables.

## Independent visual review

The eight-minute demonstration received a fresh review and **RETURN** verdict. Its scores were: hook 7, 360 px readability 4, motion 3, variety 4, composition 6, data accuracy 7, sound sync 7, overall 4. The reviewer found it too long and too static to function as a launch film. It remains a detailed product walkthrough.

Three independent reviews were run on successive 40-second launch-film cuts. The last scored hook 9, readability 7, motion 8, variety 7, composition 7, data accuracy 8, sound sync 8, overall 7: **RETURN** under the Take One threshold (every axis must reach 8). The last reviewer noted dense phone-size UI text, a static middle and a closing overlay. The final export removes that overlay and changes the seven-second product hold into a live-capture beat followed by an animated field comparison. Those last changes were not independently re-reviewed. Phone-size UI detail and the restrained movement remain known limits; no PASS is claimed.

## Final status

**Technical export: PASS. Creative reviewer gate: RETURN on the last independently reviewed cut; final small visual fixes are unreviewed.** The 40-second launch film is the short cinematic version. The eight-minute video is the supporting walkthrough.
