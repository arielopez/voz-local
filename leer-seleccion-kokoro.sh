#!/usr/bin/env bash
# leer-seleccion-kokoro.sh — Lee en voz alta el TEXTO SELECCIONADO (o copiado) con KOKORO TTS.
# Gemelo de leer-seleccion.sh pero usando decir-kokoro.sh (voz ef_dora por defecto).
# Atajo de teclado: una pulsacion lee; si ya esta leyendo, la siguiente lo corta (toggle).
# Depende: wl-clipboard (wl-paste), decir-kokoro.sh (Kokoro TTS).
set -uo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# --- Toggle: si hay una lectura Kokoro en curso, cortarla y salir ---
if pgrep -f "kokoro_synth.py" >/dev/null 2>&1 || pgrep -x pw-play >/dev/null 2>&1; then
    pkill -f "kokoro_synth.py" 2>/dev/null
    pkill -x pw-play 2>/dev/null
    exit 0
fi

# --- Tomar texto: primero la seleccion primaria; si esta vacia, el portapapeles ---
TEXTO="$(wl-paste -p -n 2>/dev/null || true)"
[ -z "${TEXTO//[$' \t\n']/}" ] && TEXTO="$(wl-paste -n 2>/dev/null || true)"

if [ -z "${TEXTO//[$' \t\n']/}" ]; then
    notify-send "Leer (Kokoro)" "No hay texto seleccionado ni copiado." 2>/dev/null
    exit 0
fi

exec "$DIR/decir-kokoro.sh" "$TEXTO"
