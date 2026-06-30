#!/usr/bin/env bash
# decir.sh — Sintetiza texto en español y lo reproduce por la salida de audio por defecto
# Uso:
#   ./decir.sh "texto"                  → habla con la voz predeterminada
#   ./decir.sh --voz claude "texto"     → habla con esa voz solo esta vez (davefx|claude|daniela)
#   ./decir.sh --predeterminada daniela → cambia la voz por defecto (queda guardada)
#   ./decir.sh --listar                 → muestra las voces instaladas
# Depende: piper-tts (en el venv), pw-play (PipeWire)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$SCRIPT_DIR/venv"
VOCES_DIR="$SCRIPT_DIR/voces"
CONF="$SCRIPT_DIR/voz-predeterminada"

# Nombre corto → archivo de modelo
resolver_voz() {
    case "$1" in
        davefx)  echo "$VOCES_DIR/es_ES-davefx-medium.onnx" ;;
        claude)  echo "$VOCES_DIR/es_MX-claude-high.onnx" ;;
        daniela) echo "$VOCES_DIR/es_AR-daniela-high.onnx" ;;
        *)       return 1 ;;
    esac
}

listar_voces() {
    local pred
    pred=$(cat "$CONF" 2>/dev/null || echo davefx)
    echo "Voces instaladas:"
    for v in davefx claude daniela; do
        local f; f=$(resolver_voz "$v")
        if [[ -f "$f" ]]; then
            [[ "$v" == "$pred" ]] && echo "  * $v (predeterminada)" || echo "    $v"
        fi
    done
}

# ---- Parseo de argumentos ----
VOZ_NOMBRE=$(cat "$CONF" 2>/dev/null || echo davefx)

case "${1:-}" in
    --listar)
        listar_voces; exit 0 ;;
    --predeterminada)
        NUEVA="${2:-}"
        if ! resolver_voz "$NUEVA" >/dev/null 2>&1 || [[ ! -f "$(resolver_voz "$NUEVA")" ]]; then
            echo "Voz desconocida o no instalada: '$NUEVA'" >&2; listar_voces >&2; exit 1
        fi
        echo "$NUEVA" > "$CONF"
        VOZ_NOMBRE="$NUEVA"
        TEXTO="hola, soy $NUEVA, y ahora soy tu voz predeterminada" ;;
    --voz)
        VOZ_NOMBRE="${2:-}"
        TEXTO="${3:-}" ;;
    *)
        TEXTO="${1:-}" ;;
esac

if [[ -z "${TEXTO:-}" ]]; then
    echo "Uso: $0 [--voz nombre] 'texto a decir' | --predeterminada nombre | --listar" >&2
    exit 1
fi

VOZ=$(resolver_voz "$VOZ_NOMBRE") || { echo "Voz desconocida: '$VOZ_NOMBRE'" >&2; listar_voces >&2; exit 1; }
if [[ ! -f "$VOZ" ]]; then
    echo "ERROR: No se encuentra la voz en $VOZ" >&2; listar_voces >&2; exit 1
fi

TMP_WAV=$(mktemp /tmp/piper_XXXXXX.wav)
trap "rm -f '$TMP_WAV'" EXIT

# Sintetizar
echo "$TEXTO" | "$VENV/bin/python3" -m piper \
    --model "$VOZ" \
    --output_file "$TMP_WAV" 2>/dev/null

# Reproducir
pw-play --volume=1.0 "$TMP_WAV"
