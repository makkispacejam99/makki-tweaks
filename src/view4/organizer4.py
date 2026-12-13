import os

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk

from model import organizer
from view4.common4 import label, run_async, show_error, show_info
from view4.i18n import t


class Organizer4(Gtk.Box):
    def __init__(self, parent, overlay):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.parent = parent
        self.overlay = overlay
        self.set_margin_top(14)
        self.set_margin_bottom(14)
        self.set_margin_start(14)
        self.set_margin_end(14)
        try:
            self.folder = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~/Descargas")
        except Exception:
            self.folder = os.path.expanduser("~/Descargas")

        head = Gtk.Box(spacing=8)
        title = Gtk.Label()
        title.set_markup(t("<b>Organizar Descargas</b>"))
        title.set_xalign(0)
        head.append(title)
        self.pick = Gtk.Button.new_with_label(t("Cambiar carpeta"))
        self.pick.set_margin_start(12)
        self.pick.connect("clicked", self.on_pick)
        head.append(self.pick)
        self.append(head)
        self.folder_label = label(self.folder, dim=True)
        self.append(self.folder_label)
        self.append(label(t("Crea carpetas Imágenes, Videos, Audio, Instaladores, Comprimidos, Documentos, Código y Otros."), dim=True))

        page = Adw.PreferencesPage()
        group = Adw.PreferencesGroup()
        page.add(group)
        self.group = group
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_child(page)
        scrolled.set_vexpand(True)
        self.append(scrolled)

        foot = Gtk.Box(spacing=8)
        foot.set_halign(Gtk.Align.END)
        self.apply_btn = Gtk.Button.new_with_label(t("Organizar ahora"))
        self.apply_btn.add_css_class("suggested-action")
        self.apply_btn.connect("clicked", self.on_apply)
        foot.append(self.apply_btn)
        self.append(foot)
        self.moves = []
        self.group_rows = []
        self.load()

    def load(self):
        self.apply_btn.set_sensitive(False)

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, t("No se pudo leer la carpeta"), result[1])
                return
            self.moves = result
            for old in list(self.group_rows):
                self.group.remove(old)
            self.group_rows = []
            if not self.moves:
                row = Adw.ActionRow.new()
                row.set_title(t("La carpeta está vacía o ya está ordenada."))
                self.group.add(row)
                self.group_rows.append(row)
            for move in self.moves:
                row = Adw.ActionRow.new()
                row.set_title(move["name"])
                row.set_subtitle(f"→ {move['cat']}/")
                self.group.add(row)
                self.group_rows.append(row)
            self.apply_btn.set_sensitive(bool(self.moves))

        run_async(lambda: organizer.plan(self.folder), done)

    def on_pick(self, _button):
        dialog = Gtk.FileDialog.new()
        dialog.set_title(t("Elegir carpeta"))
        try:
            dialog.set_initial_folder(Gio.File.new_for_path(self.folder))
        except Exception:
            pass
        dialog.select_folder(self.parent, None, self.on_picked)

    def on_picked(self, dialog, result):
        try:
            chosen = dialog.select_folder_finish(result)
        except Exception:
            return
        path = chosen.get_path()
        if path:
            self.folder = path
            self.folder_label.set_text(path)
            self.load()

    def on_apply(self, _button):
        if not self.moves:
            return
        dialog = Adw.AlertDialog.new(t("Organizar Descargas"), t("Se moverán {n} archivos a sus carpetas. ¿Continuar?").format(n=len(self.moves)))
        dialog.add_response("cancel", t("Cancelar"))
        dialog.add_response("ok", t("Organizar"))
        dialog.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("cancel")
        dialog.connect("response", self.on_confirm)
        dialog.present(self.parent)

    def on_confirm(self, _dialog, response):
        if response != "ok":
            return
        self.apply_btn.set_sensitive(False)
        moves = list(self.moves)

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, t("Error al organizar"), result[1])
            else:
                show_info(self.parent, t("Carpeta ordenada"), t("Se movieron {n} archivos.").format(n=result))
            self.load()

        run_async(lambda: organizer.apply(moves), done)
