#!/usr/bin/env python3
"""Sintetiza texto en español con Kokoro TTS (ONNX) y guarda un WAV."""
import os
import sys
import argparse
import onnxruntime as rt

# --- Límite de hilos de onnxruntime (2026-06-23) ---
# kokoro_onnx crea la InferenceSession sin opciones → usa TODOS los núcleos
# (pico ~1615% CPU). Interceptamos el constructor para fijar los hilos:
# 8 hilos (elegido por Ariel) => ~580% CPU y baja latencia. Ajustable con KOKORO_THREADS.
_THREADS = int(os.getenv("KOKORO_THREADS", "8"))
_orig_session = rt.InferenceSession
def _session_con_hilos(path, *args, **kwargs):
    so = rt.SessionOptions()
    so.intra_op_num_threads = _THREADS
    so.inter_op_num_threads = 1
    kwargs.pop("sess_options", None)
    kwargs.setdefault("providers", ["CPUExecutionProvider"])
    return _orig_session(path, sess_options=so, **kwargs)
rt.InferenceSession = _session_con_hilos

from kokoro_onnx import Kokoro
import soundfile as sf

MODEL_DIR = "/home/ariel/voz-local/voces/kokoro"
MODEL_PATH = f"{MODEL_DIR}/kokoro-v1.0.onnx"
VOICES_PATH = f"{MODEL_DIR}/voices-v1.0.bin"

def main():
    parser = argparse.ArgumentParser(description="Kokoro TTS synthesis")
    parser.add_argument("texto", help="Texto a sintetizar")
    parser.add_argument("--voz", default="ef_dora", help="Nombre de voz (ef_dora, em_alex, em_santa)")
    parser.add_argument("--output", required=True, help="Ruta del archivo WAV de salida")
    args = parser.parse_args()

    kokoro = Kokoro(MODEL_PATH, VOICES_PATH)
    samples, sample_rate = kokoro.create(args.texto, voice=args.voz, lang="es")
    sf.write(args.output, samples, sample_rate)

if __name__ == "__main__":
    main()
