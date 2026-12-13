import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from model import cleaner
from model.util import human_size
from view.common import label, run_async, show_error, show_info, confirm


class CleanerView(Gtk.Box):
    def __init__(self, parent):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.parent = parent
        self.set_border_width(14)

        head = Gtk.Box(spacing=8)
        head.pack_start(label("Limpieza rápida", bold=True), False, False, 0)
        self.summary = label("", small=True)
        head.pack_start(self.summary, False, False, 0)
        self.rescan = Gtk.Button.new_with_label("Actualizar")
        self.rescan.connect("clicked", self.on_rescan)
        head.pack_end(self.rescan, False, False, 0)
        self.pack_start(head, False, False, 0)

        self.note = label("Solo se borra el contenido. Las carpetas quedan vacías.", small=True)
        self.pack_start(self.note, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        self.list = Gtk.ListBox()
        self.list.set_selection_mode(Gtk.SelectionMode.NONE)
        scroll.add(self.list)
        self.pack_start(scroll, True, True, 0)

        foot = Gtk.Box(spacing=8)
        self.clean = Gtk.Button.new_with_label("Limpiar seleccionados")
        self.clean.get_style_context().add_class("suggested-action")
        self.clean.connect("clicked", self.on_clean)
        foot.pack_end(self.clean, False, False, 0)
        self.pack_start(foot, False, False, 0)
        self.rows = []
        self.load()

    def load(self):
        self.clean.set_sensitive(False)
        self.summary.set_text("Escaneando…")

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, "No se pudo escanear", result[1])
                self.summary.set_text("")
                return
            self.rows = result
            for child in list(self.list.get_children()):
                self.list.remove(child)
            total = 0
            for row in self.rows:
                total += row["size"]
                box = Gtk.Box(spacing=10)
                box.set_border_width(8)
                check = Gtk.CheckButton()
                check.path = row["path"]
                check.connect("toggled", self.on_toggle)
                box.pack_start(check, False, False, 0)
                text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
                text.pack_start(label(row["label"], bold=True), False, False, 0)
                text.pack_start(label(row["path"], small=True), False, False, 0)
                box.pack_start(text, True, True, 0)
                box.pack_start(label(row["size_text"]), False, False, 0)
                box.pack_start(label(f"{row['count']} archivos", small=True), False, False, 0)
                item = Gtk.ListBoxRow()
                item.add(box)
                item.path = row["path"]
                self.list.add(item)
            self.list.show_all()
            self.summary.set_text(f"Total: {human_size(total)} en {len(self.rows)} ubicaciones")

        run_async(cleaner.scan, done)

    def on_rescan(self, _button):
        self.load()

    def on_toggle(self, _check):
        selected = self.selected_paths()
        self.clean.set_sensitive(bool(selected))

    def selected_paths(self):
        paths = []
        for child in self.list.get_children():
            box = child.get_child()
            for inner in box.get_children():
                if isinstance(inner, Gtk.CheckButton) and inner.get_active():
                    paths.append(inner.path)
                    break
        return paths

    def on_clean(self, _button):
        paths = self.selected_paths()
        if not paths:
            return
        if not confirm(self.parent, "Limpiar seleccionados", f"Se borrará el contenido de {len(paths)} ubicaciones. ¿Continuar?"):
            return
        self.clean.set_sensitive(False)

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, "Error al limpiar", result[1])
            else:
                show_info(self.parent, "Limpieza lista", f"Espacio liberado: {human_size(result)}")
            self.load()

        run_async(lambda: cleaner.clear(paths), done)
