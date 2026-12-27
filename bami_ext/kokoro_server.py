"""Local Kokoro voice for Bami: keeps the model loaded and turns text into speech on request.

Runs with a Python that has `kokoro` installed (OpenJarvis's venv). Localhost only.
  POST http://127.0.0.1:4181/tts   body: text (utf-8)   ->  audio/wav
Settings: BAMI_KOKORO_VOICE (default bm_george), BAMI_KOKORO_SPEED (default 1.05), BAMI_KOKORO_PORT (4181).
"""

import io
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
import soundfile as sf
from kokoro import KPipeline

VOICE = os.environ.get("BAMI_KOKORO_VOICE", "bm_george")
SPEED = float(os.environ.get("BAMI_KOKORO_SPEED", "1.05"))
PORT = int(os.environ.get("BAMI_KOKORO_PORT", "4181"))

PIPE = KPipeline(lang_code="b", repo_id="hexgrad/Kokoro-82M")  # b = British English
LOCK = threading.Lock()


def synth(text):
    with LOCK:
        parts = [a for _, _, a in PIPE(text, voice=VOICE, speed=SPEED) if a is not None]
    audio = np.concatenate([np.asarray(p) for p in parts]) if parts else np.zeros(2400)
    buf = io.BytesIO()
    sf.write(buf, audio, 24000, format="WAV")
    return buf.getvalue()


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/tts" or self.client_address[0] != "127.0.0.1":
            self.send_error(404)
            return
        n = min(int(self.headers.get("Content-Length", 0)), 4000)
        text = self.rfile.read(n).decode("utf-8", "replace").strip()
        try:
            wav = synth(text)
        except Exception as exc:
            self.send_error(500, str(exc)[:200])
            return
        self.send_response(200)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(wav)))
        self.end_headers()
        self.wfile.write(wav)

    def do_GET(self):
        self.send_response(200 if self.path == "/health" else 404)
        self.end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    synth("Ready.")  # warm up so the first real sentence is fast
    print(f"Kokoro voice {VOICE} on http://127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
