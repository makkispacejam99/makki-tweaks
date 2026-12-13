import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Gtk

from model import sweeper
from view.common import label, run_async, show_error


class SweeperView(Gtk.Box):
    def __init__(self, parent):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.parent = parent
        self.set_border_width(14)
        self.items = []
        self.index = 0
        self.trashed = 0
        self.kept = 0

        head = Gtk.Box(spacing=8)
        head.pack_start(label("Revisar fotos y videos", bold=True), False, False, 0)
        self.counter = label("", small=True)
        head.pack_start(self.counter, False, False, 0)
        self.reload_btn = Gtk.Button.new_with_label("Actualizar lista")
        self.reload_btn.connect("clicked", self.on_reload)
        head.pack_end(self.reload_btn, False, False, 0)
        self.pack_start(head, False, False, 0)

        self.hint = label("Desliza a la izquierda para enviar a la papelera. A la derecha para quedarte con el archivo.", small=True)
        self.pack_start(self.hint, False, False, 0)

        self.card = Gtk.EventBox()
        self.card.set_size_request(-1, 360)
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        inner.set_border_width(12)
        self.image = Gtk.Image()
        self.image.set_pixel_size(340)
        inner.pack_start(self.image, True, True, 0)
        self.name_label = label("", bold=True)
        self.name_label.set_halign(Gtk.Align.CENTER)
        inner.pack_start(self.name_label, False, False, 0)
        self.meta_label = label("", small=True)
        self.meta_label.set_halign(Gtk.Align.CENTER)
        inner.pack_start(self.meta_label, False, False, 0)
        self.path_label = label("", small=True)
        self.path_label.set_halign(Gtk.Align.CENTER)
        inner.pack_start(self.path_label, False, False, 0)
        self.card.add(inner)
        self.pack_start(self.card, True, True, 0)

        actions = Gtk.Box(spacing=10)
        actions.set_halign(Gtk.Align.CENTER)
        self.trash_btn = Gtk.Button.new_with_label("← Papelera")
        self.trash_btn.connect("clicked", self.on_trash)
        self.keep_btn = Gtk.Button.new_with_label("Quedarme →")
        self.keep_btn.get_style_context().add_class("suggested-action")
        self.keep_btn.connect("clicked", self.on_keep)
        actions.pack_start(self.trash_btn, False, False, 0)
        actions.pack_start(self.keep_btn, False, False, 0)
        self.pack_start(actions, False, False, 0)

        self.start_x = None
        self.card.connect("button-press-event", self.on_press)
        self.card.connect("button-release-event", self.on_release)
        self.load()

    def load(self):
        self.counter.set_text("Buscando archivos…")
        self.trash_btn.set_sensitive(False)
        self.keep_btn.set_sensitive(False)

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, "No se pudo buscar", result[1])
                self.counter.set_text("")
                return
            self.items = result
            self.index = 0
            self.show_current()

        run_async(sweeper.scan, done)

    def on_reload(self, _button):
        self.trashed = 0
        self.kept = 0
        self.load()

    def current(self):
        if 0 <= self.index < len(self.items):
            return self.items[self.index]
        return None

    def show_current(self):
        item = self.current()
        if item is None:
            if self.items:
                self.counter.set_text(f"Listo. Enviados a la papelera: {self.trashed}. Conservados: {self.kept}.")
                self.name_label.set_text("Terminaste la lista")
                self.meta_label.set_text("Pulsa Actualizar lista para volver a escanear.")
                self.path_label.set_text("")
            else:
                self.counter.set_text("Sin archivos")
                self.name_label.set_text("No hay fotos ni videos")
                self.meta_label.set_text("En Imágenes, Videos, Descargas y Documentos.")
                self.path_label.set_text("")
            self.image.clear()
            self.trash_btn.set_sensitive(False)
            self.keep_btn.set_sensitive(False)
            return
        self.counter.set_text(f"{self.index + 1} de {len(self.items)}  ·  Papelera: {self.trashed}  ·  Conservados: {self.kept}")
        self.trash_btn.set_sensitive(True)
        self.keep_btn.set_sensitive(True)
        self.name_label.set_text(item["name"])
        kind_text = "Imagen" if item["kind"] == "image" else "Video"
        self.meta_label.set_text(f"{kind_text}  ·  {item['size_text']}")
        self.path_label.set_text(item["path"])
        pixbuf = None
        if item["kind"] == "image":
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_size(item["path"], 640, 340)
            except Exception:
                pixbuf = None
        if pixbuf is not None:
            self.image.set_from_pixbuf(pixbuf)
        else:
            icon_name = "image-x-generic" if item["kind"] == "image" else "video-x-generic"
            self.image.set_from_icon_name(icon_name, Gtk.IconSize.DIALOG)
            if item["kind"] == "video":
                try:
                    import subprocess

                    thumb = "/tmp/makki-thumb.jpg"
                    result = subprocess.run(["ffmpegthumbnailer", "-i", item["path"], "-o", thumb], capture_output=True, timeout=8)
                    if result.returncode == 0:
                        self.image.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_size(thumb, 640, 340))
                except Exception:
                    pass

    def advance(self, trashed):
        item = self.current()
        if item is None:
            return
        if trashed:
            sweeper.trash(item["path"])
            self.trashed += 1
        else:
            self.kept += 1
        self.index += 1
        self.show_current()

    def on_trash(self, _button):
        self.advance(True)

    def on_keep(self, _button):
        self.advance(False)

    def on_press(self, _widget, event):
        self.start_x = event.x
        return False

    def on_release(self, _widget, event):
        if self.start_x is None:
            return False
        delta = event.x - self.start_x
        self.start_x = None
        if delta < -60:
            self.advance(True)
        elif delta > 60:
            self.advance(False)
        return False
