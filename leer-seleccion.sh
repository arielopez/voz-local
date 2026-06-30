#!/usr/bin/env bash
# leer-seleccion.sh — Lee en voz alta el TEXTO SELECCIONADO (o, si no hay, el copiado).
# Pensado para un atajo de teclado: seleccionas texto y pulsas la tecla.
# Es TOGGLE: si ya está leyendo, una nueva pulsación corta la lectura.
# Depende: wl-clipboard (wl-paste), decir.sh (Piper TTS).
set -uo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# --- Toggle: si hay una lectura en curso, cortarla y salir ---
if pgrep -f "python3 -m piper" >/dev/null 2>&1 || pgrep -x pw-play >/dev/null 2>&1; then
    pkill -f "python3 -m piper" 2>/dev/null
    pkill -x pw-play 2>/dev/null
    exit 0
fi

# --- Tomar texto: primero la selección primaria; si está vacía, el portapapeles ---
TEXTO="$(wl-paste -p -n 2>/dev/null || true)"
[ -z "${TEXTO//[$' \t\n']/}" ] && TEXTO="$(wl-paste -n 2>/dev/null || true)"

if [ -z "${TEXTO//[$' \t\n']/}" ]; then
    notify-send "Leer selección" "No hay texto seleccionado ni copiado." 2>/dev/null
    exit 0
fi

exec "$DIR/decir.sh" "$TEXTO"
