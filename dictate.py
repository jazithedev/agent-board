"""The board's default speech-to-text command: `python3 dictate.py recording.wav` prints what was said.

`python3 dictate.py --live recording.wav` is the live mode the board runs while the microphone is open: it loads the model once,
prints `partial <text so far>` about once a second as the recording grows, and `final <text>` once its stdin closes.

It needs `pip install faster-whisper`, and is only a default: the board runs whatever command you set under *Dictation command*
(`ctrl+s`), so any client that takes an audio file and prints the text on stdout works instead (without the live text).
"""

from __future__ import annotations

import os
import struct
import sys
import threading
import time

MODEL = os.environ.get("AGENT_BOARD_WHISPER_MODEL", "base")  # tiny / base / small / medium / large-v3: bigger is slower and more exact
LANGUAGE = os.environ.get("AGENT_BOARD_WHISPER_LANGUAGE") or None  # None lets the model detect it
VAD = {"threshold": 0.2, "speech_pad_ms": 600}  # far softer than the default 0.5, so quiet speech into a headset is not cut as silence
RATE = 16000
LIVE_EVERY = 0.5  # seconds from the start of one pass over the growing recording to the next, when a pass is quicker
LIVE_STEP = RATE // 4  # a pass needs at least this many new samples (a quarter second)


def load_model():
    from faster_whisper import WhisperModel  # imported here so the board itself never needs it

    return WhisperModel(MODEL, device="cpu", compute_type="int8")


def transcribe(audio, model=None) -> str:
    """The text in a file path or an array of 16 kHz samples."""
    segments, _ = (model or load_model()).transcribe(audio, language=LANGUAGE, vad_filter=True, vad_parameters=VAD)
    return " ".join(" ".join(seg.text.split()) for seg in segments).strip()


def read_samples(path: str):
    """The samples recorded so far as floats, or None when the file is not 16 kHz mono 16-bit PCM (then only the final pass runs)."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return None
    if len(data) < 44 or data[:4] != b"RIFF" or data[8:12] != b"WAVE" or data[36:40] != b"data":
        return None
    fmt, channels, rate, _, _, bits = struct.unpack("<HHIIHH", data[20:36])
    if (fmt, channels, rate, bits) != (1, 1, RATE, 16):
        return None
    import numpy as np  # comes with faster-whisper

    raw = data[44 : 44 + (len(data) - 44) // 2 * 2]  # arecord keeps writing: stop on a whole sample
    return np.frombuffer(raw, "<i2").astype(np.float32) / 32768


def live(path: str, stdin=None, out=None, model=None, every: float = LIVE_EVERY) -> int:
    """Transcribes the growing recording until stdin closes, then the whole file once more for the final text."""
    stdin, out = stdin or sys.stdin, out or sys.stdout
    model = model or load_model()
    closed = threading.Event()
    threading.Thread(target=lambda: (stdin.read(), closed.set()), daemon=True).start()
    done, started = 0, time.monotonic()
    while not closed.wait(max(0.05, every - (time.monotonic() - started))):  # a slow pass is followed by the next one at once
        started = time.monotonic()
        samples = read_samples(path)
        if samples is None or len(samples) - done < LIVE_STEP:
            continue
        done = len(samples)
        print("partial", transcribe(samples, model), file=out, flush=True)
    print("final", transcribe(path, model), file=out, flush=True)  # the recorder has stopped: the file is complete
    return 0


def main(argv: list[str]) -> int:
    args = argv[1:]
    is_live = args[:1] == ["--live"]
    if is_live:
        args = args[1:]
    if len(args) != 1:
        print("usage: dictate.py [--live] AUDIO_FILE", file=sys.stderr)
        return 2
    try:
        if is_live:
            return live(args[0])
        print(transcribe(args[0]))
    except ImportError:
        print("faster-whisper is not installed: pip install faster-whisper", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
