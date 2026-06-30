#!/usr/bin/env python3
"""
transcribir.py — Transcribe un archivo WAV usando faster-whisper (modelo medium, español, CPU int8)
Uso: python3 transcribir.py <archivo.wav>
Imprime el texto transcrito a stdout.
"""
import sys
import time
from faster_whisper import WhisperModel

def transcribir(audio_path: str) -> str:
    model = WhisperModel(
        "medium",
        device="cpu",
        compute_type="int8",
    )
    t0 = time.time()
    segments, info = model.transcribe(
        audio_path,
        language="es",
        beam_size=5,
        vad_filter=True,
    )
    texto = " ".join(seg.text.strip() for seg in segments).strip()
    t1 = time.time()
    print(texto, flush=True)
    print(f"[tiempo: {t1-t0:.1f}s]", file=sys.stderr, flush=True)
    return texto

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python3 transcribir.py <archivo.wav>", file=sys.stderr)
        sys.exit(1)
    transcribir(sys.argv[1])
