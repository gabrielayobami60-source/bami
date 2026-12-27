"""Speech: ElevenLabs when ELEVENLABS_API_KEY is set in .env, else the local Kokoro voice (bami_ext/kokoro_server.py,
launchd local.bami.kokoro), else macOS `say`.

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


KOKORO_URL = os.environ.get("BAMI_KOKORO_URL", "http://127.0.0.1:4181/tts")


def _kokoro(text):
    if not KOKORO_URL:
        return None
    req = urllib.request.Request(KOKORO_URL, data=text.encode(), headers={"Content-Type": "text/plain"})
    with urllib.request.urlopen(req, timeout=30) as r:
        audio = r.read()
    f = tempfile.NamedTemporaryFile(prefix="bami-", suffix=".wav", delete=False)
    f.write(audio)
    f.close()
    return f.name


_AHEAD = {}  # text -> Future of the audio file, made while the previous sentence is playing
_POOL = None


def prefetch(texts):
    """Start making audio for the sentences queued next, so there is no wait between them."""
    global _POOL
    if os.environ.get("ELEVENLABS_API_KEY", "").strip():
        fn = _eleven
    elif KOKORO_URL:
        fn = _kokoro
    else:
        return
    if _POOL is None:
        from concurrent.futures import ThreadPoolExecutor

        _POOL = ThreadPoolExecutor(max_workers=2)
    for t in texts[:3]:
        if t and t not in _AHEAD:
            _AHEAD[t] = (fn.__name__, _POOL.submit(fn, t))


def _cleanup(keep):
    """Delete earlier clips (each sentence is one small mp3 in the temp folder)."""
    d = os.path.dirname(keep)
    for n in os.listdir(d):
        if n.startswith("bami-") and n.endswith((".mp3", ".wav")) and os.path.join(d, n) != keep:
            try:
                if os.path.getmtime(os.path.join(d, n)) < os.path.getmtime(keep) - 120:
                    os.remove(os.path.join(d, n))
            except OSError:
                pass


def start(text, voice):
    ahead = _AHEAD.pop(text, None)
    if ahead:
        try:
            path = ahead[1].result(timeout=30)
            if path:
                _cleanup(path)
                return subprocess.Popen(["afplay", path])
        except Exception as exc:
            print("prefetched voice failed, making it again:", exc, flush=True)
    for name, fn in (("ElevenLabs", _eleven), ("Kokoro", _kokoro)):
        try:
            path = fn(text)
            if path:
                _cleanup(path)
                return subprocess.Popen(["afplay", path])  # killed directly by Titan's interrupt
        except Exception as exc:
            print(f"{name} voice failed, trying the next one:", exc, flush=True)
    return subprocess.Popen(["say", "-v", voice, text])
