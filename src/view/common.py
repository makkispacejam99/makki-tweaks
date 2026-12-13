import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk


def label(text, bold=False, small=False):
    widget = Gtk.Label(label=text)
    widget.set_xalign(0)
    if bold:
        widget.set_markup(f"<b>{text}</b>")
    if small:
        widget.get_style_context().add_class("dim-label")
    return widget


def run_async(work, done):
    import threading

    def job():
        try:
            result = work()
        except Exception as error:
            result = ("__error__", str(error))
        GLib.idle_add(done, result)

    threading.Thread(target=job, daemon=True).start()


def show_error(parent, title, detail):
    dialog = Gtk.MessageDialog(
        transient_for=parent,
        flags=0,
        message_type=Gtk.MessageType.ERROR,
        buttons=Gtk.ButtonsType.OK,
        text=title,
    )
    dialog.format_secondary_text(str(detail))
    dialog.run()
    dialog.destroy()


def show_info(parent, title, detail):
    dialog = Gtk.MessageDialog(
        transient_for=parent,
        flags=0,
        message_type=Gtk.MessageType.INFO,
        buttons=Gtk.ButtonsType.OK,
        text=title,
    )
    dialog.format_secondary_text(str(detail))
    dialog.run()
    dialog.destroy()


def confirm(parent, title, detail):
    dialog = Gtk.MessageDialog(
        transient_for=parent,
        flags=0,
        message_type=Gtk.MessageType.WARNING,
        buttons=Gtk.ButtonsType.CANCEL,
        text=title,
    )
    dialog.add_button("Aceptar", Gtk.ResponseType.ACCEPT)
    dialog.format_secondary_text(str(detail))
    response = dialog.run()
    dialog.destroy()
    return response == Gtk.ResponseType.ACCEPT
