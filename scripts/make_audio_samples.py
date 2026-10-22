"""Create sample call recordings with offline TTS (pyttsx3 / Windows SAPI, espeak on Linux, NSSpeech on Mac).

Run: python scripts/make_audio_samples.py  -> data/samples/audio/*.wav
Only English voices are usually installed, so Hinglish samples are read with an English voice.
"""
from pathlib import Path

import pyttsx3

OUT = Path(__file__).resolve().parents[1] / "data" / "samples" / "audio"
SAMPLES = {
    "scam_digital_arrest_en.wav": "Hello, I am calling from the CBI cyber crime branch. A parcel in your name with drugs was seized in Mumbai. "
    "You are now under digital arrest. Do not disconnect this call and do not tell your family. "
    "To verify your funds, transfer two lakh rupees to the RBI safe account immediately.",
    "scam_kyc_hinglish.wav": "Sir main bank se bol raha hoon. Aapka KYC expire ho gaya hai, aaj account block ho jayega. "
    "Abhi jo OTP aaya hai wo bataiye, jaldi.",
    "legit_delivery_en.wav": "Hi, this is the delivery person from Amazon. I am outside your gate with your parcel. "
    "Can you please come down and collect it? Thank you.",
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    eng = pyttsx3.init()
    eng.setProperty("rate", 165)
    for name, text in SAMPLES.items():
        eng.save_to_file(text, str(OUT / name))
    eng.runAndWait()
    for name in SAMPLES:
        p = OUT / name
        print(p, p.stat().st_size if p.exists() else "MISSING")


if __name__ == "__main__":
    main()
