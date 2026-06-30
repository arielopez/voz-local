#!/usr/bin/env bash
# iniciar-voz.sh — Lanza el dictado por voz (wake-word) al iniciar sesión.
# Arranca el indicador visual + el listener escuchar.py.
# Lo invoca ~/.config/autostart/dictado-voz.desktop. También se puede correr a mano.

DIR="$HOME/voz-local/proj-openwake"

# 1) Indicador visual (GTK3). Hereda DISPLAY/XAUTHORITY de la sesión gráfica.
setsid python3 "$DIR/indicador.py" >/tmp/indicador.log 2>&1 </dev/null &

# 2) Espera breve a que el micro (JBL por BT) esté disponible tras el login.
sleep 6

# 3) Listener de wake-word ("hermes" / "hey jarvis").
cd "$DIR" || exit 1
setsid "$DIR/venv/bin/python3" -u "$DIR/escuchar.py" >/tmp/escuchar.log 2>&1 </dev/null &
