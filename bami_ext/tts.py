"""Speech: ElevenLabs when ELEVENLABS_API_KEY is set in .env, else macOS `say`.

start(text, voice) returns a running Popen (afplay or say) so Titan's interrupt can kill it as before.
Any ElevenLabs failure falls back to `say` for that sentence, so Bami never goes silent.
"""

import json
import os
import subprocess
import tempfile
import urllib.request

VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "6WwXjDDEMyNmFG95zycZ")
MODEL = os.environ.get("ELEVENLABS_MODEL", "eleven_flash_v2_5")


def _eleven(text):
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key:
        return None
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": MODEL}).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        audio = r.read()
    f = tempfile.NamedTemporaryFile(prefix="bami-", suffix=".mp3", delete=False)
    f.write(audio)
    f.close()
    return f.name


def _cleanup(keep):
    """Delete earlier clips (each sentence is one small mp3 in the temp folder)."""
    d = os.path.dirname(keep)
    for n in os.listdir(d):
        if n.startswith("bami-") and n.endswith(".mp3") and os.path.join(d, n) != keep:
            try:
                if os.path.getmtime(os.path.join(d, n)) < os.path.getmtime(keep) - 120:
                    os.remove(os.path.join(d, n))
            except OSError:
                pass


def start(text, voice):
    try:
        path = _eleven(text)
        if path:
            _cleanup(path)
            return subprocess.Popen(["afplay", path])  # killed directly by Titan's interrupt
    except Exception as exc:
        print("ElevenLabs failed, using say:", exc, flush=True)
    return subprocess.Popen(["say", "-v", voice, text])
