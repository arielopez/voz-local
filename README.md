# voz-local — Pipeline de voz 100% local

Pipeline de dictado y síntesis de voz para español, sin APIs externas.

## Qué hay

| Componente | Descripción |
|---|---|
| `dictado.sh` | Toggle de grabación+transcripción (atajo: Super+Alt+D) |
| `transcribir.py` | Whisper small en CPU (int8), idioma ES |
| `decir.sh` | Síntesis de voz (Piper TTS, voz davefx-medium) |
| `voces/` | Modelos Piper (.onnx + .json) |
| `venv/` | Entorno Python con faster-whisper y piper-tts |

## Cómo usar el dictado (atajo de teclado)

**Atajo: `Super + Alt + D`** (registrado en GNOME Settings → Teclado → Atajos personalizados)

1. Coloca el cursor en la ventana donde quieres escribir (editor de texto, navegador, etc.)
2. Pulsa `Super+Alt+D` — verás la notificación "🎙 Grabando..."
3. Habla lo que quieras dictar
4. Pulsa `Super+Alt+D` de nuevo — Whisper transcribirá tu voz

**Comportamiento de escritura según configuración:**
- **Después del primer relogin** (ya añadido al grupo `input`): ydotool escribirá directamente en la ventana activa.
- **Antes del relogin** (estado actual): el texto se copia al portapapeles y aparece una notificación. Pega con `Ctrl+V`.

### Cómo ejecutar sin atajo
```bash
# Primera pulsación: empieza a grabar
~/voz-local/dictado.sh

# Segunda pulsación: para y transcribe
~/voz-local/dictado.sh
```

## Cómo usar decir.sh (texto a voz)

```bash
~/voz-local/decir.sh "Hola, ¿cómo estás?"
```

Reproduce el audio por la salida por defecto (monitor HDMI o JBL cuando conectados).

## Cómo cambiar de modelo Whisper

En `transcribir.py`, cambia `"small"` por `"medium"` (más preciso, ~1.5GB, más lento):

```python
model = WhisperModel(
    "medium",   # opciones: tiny, base, small, medium, large-v3
    ...
)
```

El modelo se descarga automáticamente a `~/.cache/huggingface/` en la primera ejecución.

## Activar escritura directa (ydotool) — requiere relogin

El usuario fue añadido al grupo `input` durante la instalación. Para activar ydotool:

```bash
# Cerrar sesión y volver a entrar, luego verificar:
groups  # debe incluir 'input'

# Iniciar el daemon ydotool (ya configurado como servicio de usuario):
systemctl --user start ydotool.service
systemctl --user status ydotool.service
```

Después del relogin, `dictado.sh` detectará automáticamente ydotool y escribirá directamente.

## Cómo desinstalar todo

```bash
# 1. Eliminar el atajo GNOME
gsettings set org.gnome.settings-daemon.plugins.media-keys custom-keybindings "[]"

# 2. Eliminar el directorio
rm -rf ~/voz-local/

# 3. Limpiar caché de modelos Whisper (opcional, ~500MB)
rm -rf ~/.cache/huggingface/hub/models--Systran--faster-whisper-small/

# 4. Desinstalar paquetes apt (opcional)
sudo apt-get remove wtype ydotool wl-clipboard xdotool python3.14-venv
```

## Solución de problemas

| Problema | Causa | Solución |
|---|---|---|
| No se oye nada con decir.sh | Salida de audio incorrecta | `wpctl set-default <id sink HDMI>` |
| Texto va al portapapeles en lugar de escribirse | Relogin pendiente | Cerrar sesión y volver; ydotool se activará |
| Transcripción muy lenta (>10s) | Primera ejecución o carga del modelo | Normal en la primera vez; luego ~1-2s |
| Error "no se capturó audio" | Micrófono no conectado | Conectar JBL Vibe Buds (o cualquier mic) |

## Voces (actualizado 2026-06-12)
Instaladas: davefx (es_ES, masc., predeterminada) · claude (es_MX, fem., la de mayor calidad) · daniela (es_AR, fem., argentina)
- `./decir.sh "texto"` — voz predeterminada
- `./decir.sh --voz daniela "texto"` — usar otra voz puntualmente
- `./decir.sh --predeterminada claude` — cambiar la predeterminada (queda guardada)
- `./decir.sh --listar` — ver voces y cuál es la predeterminada
