import os
from datetime import datetime

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from model import fonts_backup
from view.common import label, run_async, show_error, show_info


class FontsView(Gtk.Box):
    def __init__(self, parent):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.parent = parent
        self.set_border_width(14)

        head = Gtk.Box(spacing=8)
        head.pack_start(label("Respaldo de tipografías", bold=True), False, False, 0)
        self.count = label("", small=True)
        head.pack_start(self.count, False, False, 0)
        self.rescan = Gtk.Button.new_with_label("Actualizar")
        self.rescan.connect("clicked", self.on_rescan)
        head.pack_end(self.rescan, False, False, 0)
        self.pack_start(head, False, False, 0)

        self.note = label("Solo archivos de ~/.local/share/fonts y ~/.fonts. Las del sistema no se incluyen.", small=True)
        self.pack_start(self.note, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        self.list = Gtk.ListBox()
        scroll.add(self.list)
        self.pack_start(scroll, True, True, 0)

        foot = Gtk.Box(spacing=8)
        self.backup_btn = Gtk.Button.new_with_label("Crear respaldo .zip")
        self.backup_btn.get_style_context().add_class("suggested-action")
        self.backup_btn.connect("clicked", self.on_backup)
        foot.pack_end(self.backup_btn, False, False, 0)
        self.pack_start(foot, False, False, 0)
        self.files = []
        self.load()

    def load(self):
        self.backup_btn.set_sensitive(False)
        self.count.set_text("Contando…")

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, "No se pudo leer", result[1])
                self.count.set_text("")
                return
            self.files = result
            for child in list(self.list.get_children()):
                self.list.remove(child)
            for path in self.files[:300]:
                row = Gtk.ListBoxRow()
                box = Gtk.Box(spacing=8)
                box.set_border_width(6)
                box.pack_start(Gtk.Image.new_from_icon_name("font-x-generic", Gtk.IconSize.BUTTON), False, False, 0)
                box.pack_start(label(os.path.basename(path)), True, True, 0)
                row.add(box)
                self.list.add(row)
            if len(self.files) > 300:
                row = Gtk.ListBoxRow()
                row.add(label(f"… y {len(self.files) - 300} más", small=True))
                self.list.add(row)
            self.list.show_all()
            self.count.set_text(f"{len(self.files)} fuentes de usuario")
            self.backup_btn.set_sensitive(bool(self.files))

        run_async(fonts_backup.list_fonts, done)

    def on_rescan(self, _button):
        self.load()

    def on_backup(self, _button):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        default = os.path.expanduser(f"~/Descargas/mis-tipografias-{stamp}.zip")
        dialog = Gtk.FileChooserDialog(
            title="Guardar respaldo",
            parent=self.parent,
            action=Gtk.FileChooserAction.SAVE,
        )
        dialog.set_do_overwrite_confirmation(True)
        dialog.set_current_name(os.path.basename(default))
        dialog.set_current_folder(os.path.dirname(default))
        dialog.add_button("Cancelar", Gtk.ResponseType.CANCEL)
        dialog.add_button("Guardar", Gtk.ResponseType.ACCEPT)
        response = dialog.run()
        path = dialog.get_filename() if response == Gtk.ResponseType.ACCEPT else ""
        dialog.destroy()
        if not path:
            return
        self.backup_btn.set_sensitive(False)

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, "No se pudo guardar", result[1])
            else:
                from model.util import human_size

                count, size = result
                show_info(self.parent, "Respaldo listo", f"{count} fuentes guardadas en {human_size(size)}.\n{path}")
            self.load()

        run_async(lambda: fonts_backup.backup(path), done)
