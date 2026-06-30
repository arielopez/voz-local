#!/usr/bin/env bash
# dictado.sh — Toggle de dictado por voz: primera llamada graba, segunda transcribe y escribe
# Atajo global: Super+Alt+D
#
# Mecanismo de escritura (por orden de prioridad):
#  1. ydotool    — requiere grupo 'input' + relogin + daemon activo (mejor opción en GNOME Wayland)
#  2. wtype      — requiere compositor con zwp_virtual_keyboard (no soportado en GNOME stock)
#  3. xdotool    — sólo en X11
#  4. wl-copy    — portapapeles Wayland; notifica al usuario que pegue con Ctrl+V
#  5. xclip      — portapapeles X11

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$SCRIPT_DIR/venv"
PIDFILE="/tmp/dictado_grabacion.pid"
WAVFILE="/tmp/dictado_audio.wav"
YDOTOOL_SOCKET="/run/user/$(id -u)/.ydotool_socket"

# ---- Detectar entorno de escritura ----
detectar_escritura() {
    # ydotool: mejor opción en GNOME Wayland si el daemon está corriendo
    if command -v ydotool &>/dev/null && [[ -S "$YDOTOOL_SOCKET" ]]; then
        echo "ydotool"
        return
    fi
    if [[ "${WAYLAND_DISPLAY:-}" != "" ]] || [[ "${XDG_SESSION_TYPE:-}" == "wayland" ]]; then
        # wtype: funciona en KDE/Sway/wlroots pero NO en GNOME Wayland stock
        if command -v wtype &>/dev/null; then
            # Verificar si el compositor lo soporta
            if echo "" | WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-0}" wtype "" 2>/dev/null; then
                echo "wtype"
                return
            fi
        fi
        # Fallback: portapapeles Wayland
        if command -v wl-copy &>/dev/null; then
            echo "clipboard_wayland"
            return
        fi
    fi
    if [[ "${DISPLAY:-}" != "" ]] && command -v xdotool &>/dev/null; then
        echo "xdotool"
        return
    fi
    command -v xclip &>/dev/null && echo "clipboard_x11" || echo "no_method"
}

escribir_texto() {
    local texto="$1"
    local metodo
    metodo=$(detectar_escritura)

    case "$metodo" in
        ydotool)
            YDOTOOL_SOCKET="$YDOTOOL_SOCKET" ydotool type --key-delay 12 -- "$texto"
            notify-send -t 5000 "Dictado" "✅ Texto escrito"
            ;;
        wtype)
            WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-0}" wtype -- "$texto"
            notify-send -t 5000 "Dictado" "✅ Texto escrito"
            ;;
        xdotool)
            xdotool type --clearmodifiers -- "$texto"
            notify-send -t 5000 "Dictado" "✅ Texto escrito"
            ;;
        clipboard_wayland)
            printf '%s' "$texto" | wl-copy
            notify-send -t 6000 "Dictado" "📋 Texto copiado — pega con Ctrl+V"$'\n'"«$texto»"
            ;;
        clipboard_x11)
            printf '%s' "$texto" | xclip -selection clipboard
            notify-send -t 6000 "Dictado" "📋 Texto copiado — pega con Ctrl+V"$'\n'"«$texto»"
            ;;
        *)
            notify-send -t 6000 "Dictado" "⚠️ No se encontró método de escritura"$'\n'"Texto: $texto"
            ;;
    esac
}

# ---- Lógica toggle ----
if [[ -f "$PIDFILE" ]]; then
    # Segunda llamada: detener grabación y transcribir
    PID=$(cat "$PIDFILE")
    rm -f "$PIDFILE"
    if kill -0 "$PID" 2>/dev/null; then
        kill "$PID"
        sleep 0.3  # dar tiempo a que pw-record cierre el archivo
    fi

    notify-send -t 3000 "Dictado" "⏳ Transcribiendo..."

    if [[ ! -f "$WAVFILE" ]] || [[ ! -s "$WAVFILE" ]]; then
        notify-send -t 4000 "Dictado" "❌ No se capturó audio (¿micrófono conectado?)"
        exit 1
    fi

    TEXTO=$("$VENV/bin/python3" "$SCRIPT_DIR/transcribir.py" "$WAVFILE" 2>/tmp/dictado_transcripcion.log)
    rm -f "$WAVFILE"

    if [[ -z "$TEXTO" ]]; then
        notify-send -t 4000 "Dictado" "❌ No se entendió el audio"
        exit 1
    fi

    escribir_texto "$TEXTO"

else
    # Primera llamada: iniciar grabación
    notify-send -t 3000 "Dictado" "🎙 Grabando... (pulsa Super+Alt+D de nuevo para parar)"

    rm -f "$WAVFILE"
    pw-record --rate=16000 --channels=1 "$WAVFILE" &
    RECPID=$!
    echo "$RECPID" > "$PIDFILE"
fi
