#!/usr/bin/env bash
exec env LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libgtk4-layer-shell.so \
    python3 "$(dirname "$0")/indicador.py" "$@"
