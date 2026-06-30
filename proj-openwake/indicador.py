#!/usr/bin/env python3
"""
Burbuja flotante con onda de voz animada.
Recibe estado por socket Unix: grabando | transcribiendo | listo
"""

import sys
import os

# Forzar X11 para poder posicionar la ventana en GNOME Wayland
if os.environ.get("GDK_BACKEND") != "x11":
    os.environ["GDK_BACKEND"] = "x11"
    os.execv(sys.executable, [sys.executable] + sys.argv)

import socket
import threading
import math
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib

SOCKET_PATH = "/tmp/dictado_indicador.sock"

CSS = b"""
window {
    background-color: transparent;
}
.burbuja {
    background-color: rgba(6, 14, 40, 0.90);
    border-radius: 22px;
    border: 1px solid rgba(60, 140, 255, 0.40);
}
.texto {
    color: rgba(170, 210, 255, 0.95);
    font-size: 13px;
    font-weight: 600;
    font-family: "Inter", "Cantarell", sans-serif;
}
"""

NUM_BARS   = 6
BAR_W      = 5
BAR_GAP    = 5
WAVE_W     = NUM_BARS * BAR_W + (NUM_BARS - 1) * BAR_GAP
WAVE_H     = 30


class OndaVoz(Gtk.DrawingArea):
    def __init__(self):
        super().__init__()
        self._tick      = 0
        self._animating = False
        self._timer_id  = None
        self.set_size_request(WAVE_W, WAVE_H)
        self.connect("draw", self._draw)

    def animar(self, activo):
        self._animating = activo
        if activo and not self._timer_id:
            self._timer_id = GLib.timeout_add(35, self._step)
        if not activo:
            self._tick = 0
            self.queue_draw()

    def _step(self):
        if not self._animating:
            self._timer_id = None
            return False
        self._tick += 1
        self.queue_draw()
        return True

    def _draw(self, widget, cr):
        t = self._tick * 0.22
        for i in range(NUM_BARS):
            phase = i * 1.05
            if self._animating:
                frac = 0.18 + 0.82 * (0.5 + 0.5 * math.sin(t + phase))
            else:
                frac = 0.18

            h = max(3, WAVE_H * frac)
            x = i * (BAR_W + BAR_GAP)
            y = (WAVE_H - h) / 2

            # color: azul medio → cyan según altura
            blue_r = 0.15 + 0.10 * frac
            blue_g = 0.50 + 0.40 * frac
            blue_a = 0.70 + 0.30 * frac
            cr.set_source_rgba(blue_r, blue_g, 1.0, blue_a)

            # brillo suave detrás (glow)
            cr.set_source_rgba(blue_r, blue_g, 1.0, 0.15)
            r2 = BAR_W / 2 + 2
            cr.arc(x + BAR_W/2, y + h/2, max(h/2 + 2, r2), 0, 2 * math.pi)
            cr.fill()

            # barra con puntas redondeadas
            cr.set_source_rgba(blue_r, blue_g, 1.0, blue_a)
            r = BAR_W / 2
            if h < BAR_W:
                cr.arc(x + r, WAVE_H/2, r, 0, 2 * math.pi)
            else:
                cr.arc(x + r,       y + r,     r, math.pi,         3*math.pi/2)
                cr.arc(x + BAR_W-r, y + r,     r, 3*math.pi/2,     0          )
                cr.arc(x + BAR_W-r, y + h - r, r, 0,               math.pi/2  )
                cr.arc(x + r,       y + h - r, r, math.pi/2,       math.pi    )
            cr.close_path()
            cr.fill()


class Indicador(Gtk.Window):
    def __init__(self):
        super().__init__()
        self._onda  = None
        self._label = None
        self._build_ui()
        self._init_socket()
        self.connect("delete-event", Gtk.main_quit)

    def _build_ui(self):
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_type_hint(Gdk.WindowTypeHint.NOTIFICATION)
        self.set_app_paintable(True)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual:
            self.set_visual(visual)

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        caja = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        caja.set_margin_start(22)
        caja.set_margin_end(22)
        caja.set_margin_top(13)
        caja.set_margin_bottom(13)
        caja.set_halign(Gtk.Align.CENTER)
        caja.get_style_context().add_class("burbuja")

        self._onda = OndaVoz()
        self._onda.set_valign(Gtk.Align.CENTER)
        self._onda.set_margin_start(10)

        self._label = Gtk.Label(label="Grabando...")
        self._label.get_style_context().add_class("texto")
        self._label.set_ellipsize(0)
        self._label.set_xalign(0.0)
        self._label.set_margin_end(8)

        caja.pack_start(self._onda,  False, False, 0)
        caja.pack_start(self._label, False, False, 0)

        self.add(caja)

    def _posicionar(self):
        self.resize(1, 1)  # fuerza recálculo de tamaño
        self.show_all()
        monitor = Gdk.Display.get_default().get_primary_monitor()
        geo = monitor.get_geometry()
        ww, wh = self.get_size()
        self.move(geo.x + geo.width - ww - 40, geo.y + geo.height - wh - 60)

    def _set_estado(self, estado):
        textos = {
            "grabando":       "Grabando    ",
            "transcribiendo": "Transcribiendo    ",
            "listo":          "Listo  ",
        }
        self._label.set_label(textos.get(estado, estado))
        self._onda.animar(estado == "grabando")
        self._posicionar()
        if estado == "listo":
            GLib.timeout_add(1800, self._ocultar)
        return False

    def _ocultar(self):
        self.hide()
        return False

    def _init_socket(self):
        if os.path.exists(SOCKET_PATH):
            try:
                os.unlink(SOCKET_PATH)
            except PermissionError:
                print(f"Error: ejecutá  sudo rm {SOCKET_PATH}", file=sys.stderr)
                return
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(SOCKET_PATH)
        srv.listen(5)
        threading.Thread(target=self._escuchar, args=(srv,), daemon=True).start()

    def _escuchar(self, srv):
        while True:
            conn, _ = srv.accept()
            data = conn.recv(64).decode().strip()
            conn.close()
            GLib.idle_add(self._set_estado, data)


if __name__ == "__main__":
    Gtk.init(sys.argv)
    win = Indicador()
    # Arranca oculto; aparece solo cuando llega un estado
    Gtk.main()
