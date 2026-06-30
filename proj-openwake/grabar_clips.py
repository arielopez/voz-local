#!/usr/bin/env python3
"""Graba 30 clips de tu wake word para re-entrenar el modelo."""

import pyaudio
import wave
import os

OUTPUT_DIR = os.path.expanduser("~/voz-local/voces/clips_hermes")
N_CLIPS = 30
DURATION = 2  # segundos
RATE = 16000
CHUNK = 1024
FORMAT = pyaudio.paInt16

os.makedirs(OUTPUT_DIR, exist_ok=True)

pa = pyaudio.PyAudio()

print(f"Vas a grabar {N_CLIPS} clips de {DURATION}s cada uno.")
print(f"Se guardan en: {OUTPUT_DIR}\n")

for i in range(1, N_CLIPS + 1):
    input(f"[{i}/{N_CLIPS}] Presioná Enter y decí 'ermes'... ")

    stream = pa.open(format=FORMAT, channels=1, rate=RATE,
                     input=True, frames_per_buffer=CHUNK)

    frames = []
    for _ in range(int(RATE / CHUNK * DURATION)):
        frames.append(stream.read(CHUNK))

    stream.stop_stream()
    stream.close()

    filename = os.path.join(OUTPUT_DIR, f"hermes_{i:02d}.wav")
    with wave.open(filename, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(pa.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(b"".join(frames))

    print(f"  ✓ Guardado: {filename}")

pa.terminate()
print(f"\n¡Listo! {N_CLIPS} clips en {OUTPUT_DIR}")
print("Ahora subí esa carpeta a Colab.")
