#!/usr/bin/env python3
"""
Dictado por voz completo:
  "hey jarvis" → empieza a grabar
  "alexa"      → para, transcribe y escribe el texto
Silencio de SILENCE_SECONDS seg también para la grabación.
"""

import os
import sys
import time
import socket
import subprocess
import tempfile
import wave
import numpy as np
import pyaudio
from pathlib import Path
from openwakeword.model import Model

# ── Configuración ──────────────────────────────────────────────────────────────
MODEL_DIR = next(
    (Path(__file__).parent / "venv/lib").glob(
        "python*/site-packages/openwakeword/resources/models"
    )
)
CUSTOM_MODELS = Path(__file__).parent.parent / "voces"
WAKE_MODEL    = str(CUSTOM_MODELS / "Hermes.onnx")
JARVIS_MODEL  = str(MODEL_DIR / "hey_jarvis_v0.1.onnx")
STOP_MODEL    = str(MODEL_DIR / "alexa_v0.1.onnx")

# Palabras que ARRANCAN la grabación (cualquiera de ellas dispara)
WAKE_WORDS  = ["Hermes", "hey_jarvis_v0.1"]
STOP_WORD   = "alexa_v0.1"

THRESHOLD       = 0.5
SILENCE_SECONDS = 4      # segundos de silencio para auto-parar
SILENCE_RMS     = 200    # RMS por debajo de este valor = silencio
COOLDOWN        = 3      # segundos tras terminar antes de escuchar de nuevo

TRANSCRIBIR = str(Path(__file__).parent.parent / "transcribir.py")
VENV_PYTHON = str(Path(__file__).parent.parent / "venv/bin/python3")
SOCKET_PATH = "/tmp/dictado_indicador.sock"

def notificar(estado):
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(SOCKET_PATH)
        s.send(estado.encode())
        s.close()
    except Exception:
        pass

RATE  = 16000
CHUNK = 1280   # 80ms
FORMAT = pyaudio.paInt16

# ── Audio ──────────────────────────────────────────────────────────────────────
pa = pyaudio.PyAudio()
stream = pa.open(format=FORMAT, channels=1, rate=RATE,
                 input=True, frames_per_buffer=CHUNK)

oww = Model(wakeword_model_paths=[WAKE_MODEL, JARVIS_MODEL, STOP_MODEL])

# ── Escritura de texto ─────────────────────────────────────────────────────────
YDOTOOL_SOCKET = f"/run/user/{os.getuid()}/.ydotool_socket"

def escribir(texto):
    subprocess.run(["wl-copy", "--"], input=texto.encode())
    subprocess.run(["wl-copy", "--primary", "--"], input=texto.encode())
    time.sleep(0.1)
    if os.path.exists(YDOTOOL_SOCKET):
        subprocess.run(
            ["ydotool", "key", "42:1", "110:1", "110:0", "42:0"],
            env={**os.environ, "YDOTOOL_SOCKET": YDOTOOL_SOCKET}
        )
    else:
        notify("📋 Pegá con Ctrl+V", texto)

def notify(titulo, msg=""):
    subprocess.Popen(["notify-send", "-t", "3000", titulo, msg])

# ── Bucle principal ────────────────────────────────────────────────────────────
def transcribir(wavfile):
    result = subprocess.run(
        [VENV_PYTHON, TRANSCRIBIR, wavfile],
        capture_output=True, text=True
    )
    return result.stdout.strip()

print("Listo. Di 'hermes' o 'hey jarvis' para empezar a grabar.")
print("        Di 'alexa' o callate para parar.\n")

last_end = 0

try:
    while True:
        # ── FASE 1: esperar wake word ──────────────────────────────────────────
        if time.time() - last_end < COOLDOWN:
            stream.read(CHUNK, exception_on_overflow=False)
            continue

        audio = stream.read(CHUNK, exception_on_overflow=False)
        audio_np = np.frombuffer(audio, dtype=np.int16)
        pred = oww.predict(audio_np)

        # Arranca si CUALQUIER wake word supera el umbral
        disparada = next((w for w in WAKE_WORDS if pred.get(w, 0) >= THRESHOLD), None)
        if disparada is None:
            continue

        print(f"🎙  Grabando (oí '{disparada}')... (di 'alexa' o callá para parar)")
        notificar("grabando")
        oww.reset()

        # ── FASE 2: grabar hasta stop word o silencio ─────────────────────────
        frames = []
        silence_chunks = 0
        max_silence = int(SILENCE_SECONDS * RATE / CHUNK)
        min_chunks = int(1.0 * RATE / CHUNK)  # mínimo 1 segundo grabado

        while True:
            audio = stream.read(CHUNK, exception_on_overflow=False)
            frames.append(audio)
            audio_np = np.frombuffer(audio, dtype=np.int16)

            # Detección de silencio
            rms = np.sqrt(np.mean(audio_np.astype(np.float32) ** 2))
            if rms < SILENCE_RMS:
                silence_chunks += 1
                if silence_chunks >= max_silence:
                    print("🔇 Silencio detectado — parando")
                    break
            else:
                silence_chunks = 0

            # Detección de stop word (solo después del mínimo)
            pred = oww.predict(audio_np)
            if len(frames) >= min_chunks and pred.get(STOP_WORD, 0) >= THRESHOLD:
                print(f"🛑 Stop word detectada")
                oww.reset()
                break

        # ── FASE 3: transcribir y escribir ────────────────────────────────────
        notificar("transcribiendo")
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            wavfile = f.name

        with wave.open(wavfile, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(pa.get_sample_size(FORMAT))
            wf.setframerate(RATE)
            wf.writeframes(b"".join(frames))

        texto = transcribir(wavfile)
        os.unlink(wavfile)

        if texto:
            print(f"📝 {texto}")
            escribir(texto)
        else:
            notify("❌ No se entendió el audio")
        notificar("listo")

        last_end = time.time()
        oww.reset()
        print("\nEscuchando de nuevo...\n")

except KeyboardInterrupt:
    print("\nDetenido.")
finally:
    stream.stop_stream()
    stream.close()
    pa.terminate()
