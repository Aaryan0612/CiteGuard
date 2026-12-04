"""Minimal Sarvam TTS smoke call for the CiteGuard film."""

import os
from pathlib import Path

from sarvamai import SarvamAI
from sarvamai.play import save


OUTPUT = Path(__file__).resolve().parent / "audio" / "sarvam_first_call.wav"
TEXT = "A citation can look right. CiteGuard checks the evidence, field by field."


def main() -> None:
    api_key = os.environ.get("SARVAM_API_KEY")
    if not api_key:
        raise SystemExit("SARVAM_API_KEY is missing from the environment.")

    client = SarvamAI(api_subscription_key=api_key)
    response = client.text_to_speech.convert(
        text=TEXT,
        model="bulbul:v4-flash",
        speaker="shubh_en_narration",
        language_code="en-IN",
        pace=0.94,
        temperature=0.72,
        output_audio_codec="wav",
        speech_sample_rate=48000,
    )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    save(response, str(OUTPUT))

    print(f"request_id={response.request_id}")
    print(f"characters={len(TEXT)}")
    print(f"audio={OUTPUT}")


if __name__ == "__main__":
    main()
