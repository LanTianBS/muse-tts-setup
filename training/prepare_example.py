from pathlib import Path
import wave

root = Path(__file__).resolve().parent.parent
audio = root / "examples" / "kokoro-reference.wav"
transcript = (root / "examples" / "kokoro-reference.txt").read_text(encoding="utf-8-sig").strip()
if not transcript or any(c in transcript for c in "|\r\n"):
    raise ValueError("The transcript must be one nonempty line without |.")
with wave.open(str(audio), "rb") as sound:
    if sound.getnchannels() != 1 or sound.getsampwidth() != 2 or not 3 <= sound.getnframes() / sound.getframerate() <= 10:
        raise ValueError("The sample must be mono 16-bit PCM and 3–10 seconds long.")
output = root / "training" / "example.list"
output.write_text(f"{audio}|kokoro|ja|{transcript}\n", encoding="utf-8")
print(f"Created {output}")
