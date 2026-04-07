#!/usr/bin/env python3
"""
whisper-dictation server
Persistent GPU-accelerated transcription server with VAD streaming.
"""
import os
import socket
import struct
import wave
import tempfile
import threading
import webrtcvad
import pyaudio

# Clear proxy env vars that may interfere with library loading
for key in ['all_proxy', 'ALL_PROXY', 'http_proxy', 'HTTP_PROXY', 'https_proxy', 'HTTPS_PROXY']:
    os.environ.pop(key, None)

from faster_whisper import WhisperModel

# ── Config ────────────────────────────────────────────────────────────────────
MODEL_PATH        = os.path.expanduser("~/dictation/model")
DEVICE            = "cuda"          # "cuda" or "cpu"
COMPUTE_TYPE      = "int8_float16"  # "float16", "int8_float16", "int8"
LANGUAGE          = "en"            # None for auto-detect
SOCKET_PATH       = "/tmp/whisper.sock"

# Audio settings
RATE              = 16000
CHUNK_MS          = 30              # VAD chunk size in ms
CHUNK_SIZE        = int(RATE * CHUNK_MS / 1000)

# VAD sensitivity (0=least aggressive, 3=most aggressive)
VAD_MODE          = 3

# Silence padding before end-of-speech is declared
PADDING_MS        = 600
NUM_PADDING       = int(PADDING_MS / CHUNK_MS)

# Speech trigger thresholds
TRIGGER_ON        = 0.75            # fraction of ring buffer that must be voiced
TRIGGER_OFF       = 0.1             # fraction of ring buffer that must be unvoiced
# ─────────────────────────────────────────────────────────────────────────────

print("Loading model on GPU...", flush=True)
try:
    model = WhisperModel(MODEL_PATH, device=DEVICE, compute_type=COMPUTE_TYPE)
    print(f"Model ready! [{DEVICE}/{COMPUTE_TYPE}]", flush=True)
except Exception as e:
    print(f"GPU failed ({e}), falling back to CPU...", flush=True)
    model = WhisperModel(MODEL_PATH, device="cpu", compute_type="int8")
    print("Model ready! [cpu/int8]", flush=True)

vad = webrtcvad.Vad(VAD_MODE)


def transcribe_frames(frames):
    """Write frames to temp wav and transcribe."""
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
        path = f.name
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
        wf.writeframes(b''.join(frames))
    segments, _ = model.transcribe(
        path,
        beam_size=5,
        language=LANGUAGE,
        vad_filter=True
    )
    text = " ".join(s.text.strip() for s in segments)
    os.unlink(path)
    return text


def transcribe_file(path):
    """Transcribe a single audio file (legacy mode)."""
    segments, _ = model.transcribe(
        path,
        beam_size=5,
        language=LANGUAGE,
        vad_filter=True
    )
    return " ".join(s.text.strip() for s in segments)


def handle_stream(conn):
    """Handle a streaming VAD session."""
    print("Streaming session started", flush=True)
    audio = pyaudio.PyAudio()
    stream = audio.open(
        format=pyaudio.paInt16,
        channels=1,
        rate=RATE,
        input=True,
        frames_per_buffer=CHUNK_SIZE
    )

    triggered = False
    voiced_frames = []
    ring_buffer = []

    try:
        while True:
            # Non-blocking check for stop signal from client
            conn.setblocking(False)
            try:
                data = conn.recv(1)
                if data == b'X':
                    print("Stop signal received", flush=True)
                    break
            except BlockingIOError:
                pass
            conn.setblocking(True)

            chunk = stream.read(CHUNK_SIZE, exception_on_overflow=False)
            is_speech = vad.is_speech(chunk, RATE)

            if not triggered:
                ring_buffer.append((chunk, is_speech))
                if len(ring_buffer) > NUM_PADDING:
                    ring_buffer.pop(0)
                num_voiced = sum(1 for _, s in ring_buffer if s)
                if num_voiced > TRIGGER_ON * NUM_PADDING:
                    triggered = True
                    voiced_frames = [c for c, _ in ring_buffer]
                    ring_buffer = []
            else:
                voiced_frames.append(chunk)
                ring_buffer.append((chunk, is_speech))
                if len(ring_buffer) > NUM_PADDING:
                    ring_buffer.pop(0)
                num_unvoiced = sum(1 for _, s in ring_buffer if not s)
                if num_unvoiced > TRIGGER_OFF * NUM_PADDING:
                    triggered = False
                    ring_buffer = []
                    text = transcribe_frames(voiced_frames)
                    voiced_frames = []
                    if text.strip():
                        print(f"Result: {text}", flush=True)
                        try:
                            conn.sendall((text.strip() + "\n").encode())
                        except BrokenPipeError:
                            break
    finally:
        stream.stop_stream()
        stream.close()
        audio.terminate()
        conn.close()
        print("Streaming session ended", flush=True)


def handle_file(conn, first_byte):
    """Handle a single-file transcription request (legacy mode)."""
    rest = conn.recv(1023)
    path = (first_byte + rest).decode().strip()
    if path:
        print(f"Transcribing file: {path}", flush=True)
        text = transcribe_file(path)
        print(f"Result: {text}", flush=True)
        try:
            conn.sendall(text.encode())
        except BrokenPipeError:
            pass
    conn.close()


# ── Server loop ───────────────────────────────────────────────────────────────
if os.path.exists(SOCKET_PATH):
    os.remove(SOCKET_PATH)

server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
server.bind(SOCKET_PATH)
server.listen(5)
print(f"Listening on {SOCKET_PATH}", flush=True)

try:
    while True:
        try:
            conn, _ = server.accept()
            mode = conn.recv(1)
            if mode == b'S':
                t = threading.Thread(target=handle_stream, args=(conn,), daemon=True)
                t.start()
            else:
                t = threading.Thread(target=handle_file, args=(conn, mode), daemon=True)
                t.start()
        except Exception as e:
            print(f"Error: {e}", flush=True)
except KeyboardInterrupt:
    print("\nShutting down...", flush=True)
finally:
    server.close()
    if os.path.exists(SOCKET_PATH):
        os.remove(SOCKET_PATH)
