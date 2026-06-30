#!/usr/bin/env bash
# decir-kokoro.sh — Sintetiza texto en español con Kokoro TTS (ONNX) y lo reproduce
# Uso:
#   ./decir-kokoro.sh "texto"                → habla con voz ef_dora (español femenina)
#   ./decir-kokoro.sh --voz em_alex "texto"  → habla con esa voz puntual
# Voces español disponibles: ef_dora (F), em_alex (M), em_santa (M)
# Depende: kokoro-onnx (en venv-kokoro), espeak-ng, pw-play (PipeWire)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$SCRIPT_DIR/venv-kokoro"
SYNTH_SCRIPT="$SCRIPT_DIR/kokoro_synth.py"

# ---- Parseo de argumentos ----
VOZ="em_alex"   # voz por defecto elegida por Ariel (masculina); alternativas: ef_dora (F), em_santa (M)

case "${1:-}" in
    --voz)
        VOZ="${2:-}"
        TEXTO="${3:-}"
        ;;
    *)
        TEXTO="${1:-}"
        ;;
esac

if [[ -z "${TEXTO:-}" ]]; then
    echo "Uso: $0 [--voz nombre] 'texto a decir'" >&2
    echo "Voces español: ef_dora (F), em_alex (M), em_santa (M)" >&2
    exit 1
fi

TMP_WAV=$(mktemp /tmp/kokoro_XXXXXX.wav)
trap "rm -f '$TMP_WAV'" EXIT

# Sintetizar
"$VENV/bin/python3" "$SYNTH_SCRIPT" --voz "$VOZ" --output "$TMP_WAV" "$TEXTO"

# Reproducir
pw-play --volume=1.0 "$TMP_WAV"
