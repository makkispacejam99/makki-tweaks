import os

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

from model import organizer
from view.common import label, run_async, show_error, show_info, confirm


class OrganizerView(Gtk.Box):
    def __init__(self, parent):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.parent = parent
        self.set_border_width(14)
        try:
            self.folder = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~/Descargas")
        except Exception:
            self.folder = os.path.expanduser("~/Descargas")

        head = Gtk.Box(spacing=8)
        head.pack_start(label("Organizar Descargas", bold=True), False, False, 0)
        self.pick = Gtk.Button.new_with_label("Cambiar carpeta")
        self.pick.connect("clicked", self.on_pick)
        head.pack_end(self.pick, False, False, 0)
        self.pack_start(head, False, False, 0)

        self.folder_label = label(self.folder, small=True)
        self.pack_start(self.folder_label, False, False, 0)
        self.note = label("Crea carpetas Imágenes, Videos, Audio, Instaladores, Comprimidos, Documentos, Código y Otros.", small=True)
        self.pack_start(self.note, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        self.list = Gtk.ListBox()
        scroll.add(self.list)
        self.pack_start(scroll, True, True, 0)

        foot = Gtk.Box(spacing=8)
        self.apply_btn = Gtk.Button.new_with_label("Organizar ahora")
        self.apply_btn.get_style_context().add_class("suggested-action")
        self.apply_btn.connect("clicked", self.on_apply)
        foot.pack_end(self.apply_btn, False, False, 0)
        self.pack_start(foot, False, False, 0)
        self.moves = []
        self.load()

    def load(self):
        self.apply_btn.set_sensitive(False)

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, "No se pudo leer la carpeta", result[1])
                return
            self.moves = result
            for child in list(self.list.get_children()):
                self.list.remove(child)
            if not self.moves:
                self.list.add(self._row("La carpeta está vacía o ya está ordenada.", ""))
            for move in self.moves:
                self.list.add(self._row(move["name"], f"→ {move['cat']}/"))
            self.list.show_all()
            self.apply_btn.set_sensitive(bool(self.moves))

        run_async(lambda: organizer.plan(self.folder), done)

    def _row(self, left, right):
        row = Gtk.ListBoxRow()
        box = Gtk.Box(spacing=8)
        box.set_border_width(6)
        box.pack_start(label(left), True, True, 0)
        if right:
            box.pack_start(label(right, small=True), False, False, 0)
        row.add(box)
        return row

    def on_pick(self, _button):
        dialog = Gtk.FileChooserDialog(
            title="Elegir carpeta",
            parent=self.parent,
            action=Gtk.FileChooserAction.SELECT_FOLDER,
        )
        dialog.add_button("Cancelar", Gtk.ResponseType.CANCEL)
        dialog.add_button("Elegir", Gtk.ResponseType.ACCEPT)
        response = dialog.run()
        path = dialog.get_filename() if response == Gtk.ResponseType.ACCEPT else ""
        dialog.destroy()
        if path:
            self.folder = path
            self.folder_label.set_text(path)
            self.load()

    def on_apply(self, _button):
        if not self.moves:
            return
        if not confirm(self.parent, "Organizar Descargas", f"Se moverán {len(self.moves)} archivos a sus carpetas. ¿Continuar?"):
            return
        self.apply_btn.set_sensitive(False)
        moves = list(self.moves)

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, "Error al organizar", result[1])
            else:
                show_info(self.parent, "Carpeta ordenada", f"Se movieron {result} archivos.")
            self.load()

        run_async(lambda: organizer.apply(moves), done)
