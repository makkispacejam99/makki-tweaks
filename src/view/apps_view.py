import subprocess

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from model import apps
from view.common import label, run_async, show_error, show_info, confirm


class AppsView(Gtk.Box):
    def __init__(self, parent):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.parent = parent
        self.set_border_width(14)

        head = Gtk.Box(spacing=8)
        head.pack_start(label("Desinstalar aplicaciones", bold=True), False, False, 0)
        self.count = label("", small=True)
        head.pack_start(self.count, False, False, 0)
        self.rescan = Gtk.Button.new_with_label("Actualizar")
        self.rescan.connect("clicked", self.on_rescan)
        head.pack_end(self.rescan, False, False, 0)
        self.pack_start(head, False, False, 0)

        search_box = Gtk.Box(spacing=8)
        self.search = Gtk.SearchEntry()
        self.search.set_placeholder_text("Buscar aplicación…")
        self.search.connect("search-changed", self.on_search)
        search_box.pack_start(self.search, True, True, 0)
        self.pack_start(search_box, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        self.store = Gtk.ListStore(str, str, str, object)
        self.tree = Gtk.TreeView(model=self.store)
        self.tree.set_enable_search(False)
        col_name = Gtk.TreeViewColumn("Aplicación", Gtk.CellRendererText(), text=0)
        col_name.set_expand(True)
        col_src = Gtk.TreeViewColumn("Origen", Gtk.CellRendererText(), text=1)
        col_pkg = Gtk.TreeViewColumn("Paquete", Gtk.CellRendererText(), text=2)
        self.tree.append_column(col_name)
        self.tree.append_column(col_src)
        self.tree.append_column(col_pkg)
        scroll.add(self.tree)
        self.pack_start(scroll, True, True, 0)

        foot = Gtk.Box(spacing=8)
        self.remove_btn = Gtk.Button.new_with_label("Desinstalar seleccionada")
        self.remove_btn.get_style_context().add_class("destructive-action")
        self.remove_btn.set_sensitive(False)
        self.remove_btn.connect("clicked", self.on_remove)
        foot.pack_end(self.remove_btn, False, False, 0)
        self.pack_start(foot, False, False, 0)
        self.tree.get_selection().connect("changed", self.on_select)
        self.data = []
        self.load()

    def load(self):
        self.count.set_text("Cargando…")

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, "No se pudo leer", result[1])
                self.count.set_text("")
                return
            self.data = result
            self.refresh(self.search.get_text())
            self.count.set_text(f"{len(self.data)} aplicaciones")

        run_async(apps.list_apps, done)

    def refresh(self, query):
        self.store.clear()
        needle = (query or "").lower()
        for app in self.data:
            if needle and needle not in app["name"].lower() and needle not in app["id"].lower():
                continue
            package = app.get("package") or app.get("id", "")
            self.store.append([app["name"], app.get("source", ""), package, app])

    def on_rescan(self, _button):
        self.load()

    def on_search(self, _entry):
        self.refresh(self.search.get_text())

    def selected(self):
        model, path = self.tree.get_selection().get_selected()
        if path is None:
            return None
        return model[path][3]

    def on_select(self, _selection):
        self.remove_btn.set_sensitive(self.selected() is not None)

    def on_remove(self, _button):
        app = self.selected()
        if app is None:
            return
        cmd = apps.uninstall_cmd(app)
        if cmd is None:
            show_error(self.parent, "No se puede desinstalar", f"{app['name']} no tiene un método seguro de desinstalación.")
            return
        detail = f"Origen: {app.get('source', '')}\nPaquete/id: {app.get('package') or app.get('id', '')}\n\nEsto puede pedir tu contraseña."
        if not confirm(self.parent, f"Desinstalar {app['name']}", detail):
            return
        self.remove_btn.set_sensitive(False)

        def work():
            result = subprocess.run(cmd, capture_output=True, text=True)
            return result.returncode, (result.stderr or result.stdout or "").strip()

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, "Error al desinstalar", result[1])
            elif result[0] == 0:
                show_info(self.parent, "Listo", f"{app['name']} se desinstaló.")
            else:
                show_error(self.parent, "No se pudo desinstalar", result[1][:800] or "Sin detalle.")
            self.load()

        run_async(work, done)
