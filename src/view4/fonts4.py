import os
from datetime import datetime

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, Gtk

from model import fonts_backup
from model.util import human_size
from view4.common4 import label, progress_close, progress_update, run_async, show_error, show_info, show_progress
from view4.i18n import t


class Fonts4(Gtk.Box):
    def __init__(self, parent, overlay):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.parent = parent
        self.overlay = overlay
        self.set_margin_top(14)
        self.set_margin_bottom(14)
        self.set_margin_start(14)
        self.set_margin_end(14)

        head = Gtk.Box(spacing=8)
        title = Gtk.Label()
        title.set_markup(t("<b>Respaldo de tipografías</b>"))
        title.set_xalign(0)
        head.append(title)
        self.count = label("", dim=True)
        head.append(self.count)
        self.rescan = Gtk.Button.new_with_label(t("Actualizar"))
        self.rescan.set_margin_start(12)
        self.rescan.connect("clicked", self.on_rescan)
        head.append(self.rescan)
        self.append(head)
        self.append(label(t("Solo archivos de ~/.local/share/fonts y ~/.fonts. Las del sistema no se incluyen."), dim=True))

        dest_row = Gtk.Box(spacing=8)
        dest_row.append(label(t("Guardar en:"), dim=True))
        self.dest_path = os.path.join(os.path.expanduser("~/Descargas"), "mis-tipografias.zip")
        self.dest_label = label(self.dest_path, dim=True)
        self.dest_label.set_hexpand(True)
        dest_row.append(self.dest_label)
        self.dest_btn = Gtk.Button.new_with_label(t("Elegir ruta…"))
        self.dest_btn.connect("clicked", self.on_pick_dest)
        dest_row.append(self.dest_btn)
        self.append(dest_row)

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
        self.backup_btn = Gtk.Button.new_with_label(t("Crear respaldo .zip"))
        self.backup_btn.add_css_class("suggested-action")
        self.backup_btn.connect("clicked", self.on_backup)
        foot.append(self.backup_btn)
        self.append(foot)
        self.files = []
        self.group_rows = []
        self.load()

    def load(self):
        self.backup_btn.set_sensitive(False)
        self.count.set_text(t("Contando…"))

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, t("No se pudo leer"), result[1])
                self.count.set_text("")
                return
            self.files = result
            for old in list(self.group_rows):
                self.group.remove(old)
            self.group_rows = []
            for path in self.files[:200]:
                row = Adw.ActionRow.new()
                row.set_title(os.path.basename(path))
                row.set_subtitle(path)
                row.add_suffix(Gtk.Image.new_from_icon_name("font-x-generic"))
                self.group.add(row)
                self.group_rows.append(row)
            if len(self.files) > 200:
                row = Adw.ActionRow.new()
                row.set_title(t("… y {n} más").format(n=len(self.files) - 200))
                self.group.add(row)
                self.group_rows.append(row)
            self.count.set_text(t("{n} fuentes de usuario").format(n=len(self.files)))
            self.backup_btn.set_sensitive(bool(self.files))

        run_async(fonts_backup.list_fonts, done)

    def on_rescan(self, _button):
        self.load()

    def on_backup(self, _button):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        default_name = f"mis-tipografias-{stamp}.zip"
        dialog = Gtk.FileDialog.new()
        dialog.set_title(t("Guardar respaldo"))
        dialog.set_initial_name(default_name)
        try:
            folder = os.path.dirname(self.dest_path) or os.path.expanduser("~/Descargas")
            dialog.set_initial_folder(Gio.File.new_for_path(folder))
        except Exception:
            pass
        dialog.save(self.parent, None, self.on_saved)

    def on_pick_dest(self, _button):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        default_name = f"mis-tipografias-{stamp}.zip"
        dialog = Gtk.FileDialog.new()
        dialog.set_title(t("Elegir ruta del respaldo"))
        dialog.set_initial_name(default_name)
        try:
            folder = os.path.dirname(self.dest_path) or os.path.expanduser("~/Descargas")
            dialog.set_initial_folder(Gio.File.new_for_path(folder))
        except Exception:
            pass
        dialog.save(self.parent, None, self.on_dest_picked)

    def on_dest_picked(self, dialog, result):
        try:
            chosen = dialog.save_finish(result)
        except Exception:
            return
        path = chosen.get_path()
        if path:
            self.dest_path = path
            self.dest_label.set_text(path)

    def on_saved(self, dialog, result):
        try:
            chosen = dialog.save_finish(result)
        except Exception:
            return
        path = chosen.get_path()
        if not path:
            return
        self.dest_path = path
        self.dest_label.set_text(path)
        self.backup_btn.set_sensitive(False)
        progress = show_progress(self.parent, t("Guardando respaldo…"))
        progress.present(self.parent)

        def step(written, total, name):
            progress_update(progress, written / max(1, total), t("Guardando respaldo… {w} de {t}: {name}").format(w=written, t=total, name=name))

        def done(res):
            progress_close(progress)
            if isinstance(res, tuple) and res and res[0] == "__error__":
                show_error(self.parent, "No se pudo guardar", res[1])
            else:
                count, size = res
                show_info(self.parent, t("Respaldo listo"), t("{count} fuentes guardadas en {size}.").format(count=count, size=human_size(size)) + "\n" + path)
            self.load()

        run_async(lambda: fonts_backup.backup(path, step), done)
