import threading
import time

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk

from view4.i18n import t


NOTICE = ""


def notice(text):
    global NOTICE
    NOTICE = text


def label(text, bold=False, dim=False):
    widget = Gtk.Label(label=text)
    widget.set_xalign(0)
    widget.set_wrap(True)
    if bold:
        widget.set_markup(f"<b>{text}</b>")
    if dim:
        widget.add_css_class("dim-label")
    return widget


def run_async(work, done):
    def job():
        try:
            result = work()
        except Exception as error:
            result = ("__error__", str(error))
        GLib.idle_add(done, result)

    threading.Thread(target=job, daemon=True).start()


def show_error(parent, title, detail):
    dialog = Adw.AlertDialog.new(title, str(detail))
    dialog.add_response("ok", t("Aceptar"))
    dialog.set_default_response("ok")
    dialog.present(parent)


def show_info(parent, title, detail):
    dialog = Adw.AlertDialog.new(title, str(detail))
    dialog.add_response("ok", t("Aceptar"))
    dialog.set_default_response("ok")
    dialog.present(parent)


def confirm(parent, title, detail, ok_text="Aceptar"):
    dialog = Adw.AlertDialog.new(title, str(detail))
    dialog.add_response("cancel", t("Cancelar"))
    dialog.add_response("ok", ok_text)
    dialog.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)
    dialog.set_default_response("cancel")
    dialog.set_close_response("cancel")
    return dialog


def show_progress(parent, title):
    dialog = Adw.AlertDialog.new(title, "")
    bar = Gtk.ProgressBar()
    bar.set_show_text(True)
    bar.set_text(t("Trabajando…"))
    text = Gtk.Label(label=t("Preparando…"))
    text.set_xalign(0)
    text.set_wrap(True)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    box.set_size_request(320, -1)
    box.append(text)
    box.append(bar)
    dialog.set_extra_child(box)
    dialog.bar = bar
    dialog.text = text
    dialog.last = time.monotonic()

    def tick():
        if time.monotonic() - dialog.last > 1.0:
            dialog.bar.pulse()
            dialog.bar.set_text(t("Trabajando…"))
        return True

    dialog.timer = GLib.timeout_add(120, tick)
    return dialog


def progress_update(dialog, fraction, text):
    def apply():
        dialog.last = time.monotonic()
        dialog.bar.set_fraction(max(0.0, min(1.0, fraction)))
        dialog.bar.set_text(t("{p} %").format(p=int(fraction * 100)))
        dialog.text.set_text(text)
        return False

    GLib.idle_add(apply)


def progress_close(dialog):
    def apply():
        GLib.source_remove(dialog.timer)
        dialog.close()
        return False

    GLib.idle_add(apply)


def toast(parent_overlay, message):
    notice(message)
