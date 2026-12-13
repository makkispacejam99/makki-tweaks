import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GdkPixbuf, Gtk

from model import sweeper
from view4.common4 import label, notice, run_async, show_error
from view4.i18n import t


class Sweeper4(Gtk.Box):
    def __init__(self, parent, overlay):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.parent = parent
        self.overlay = overlay
        self.set_margin_top(14)
        self.set_margin_bottom(14)
        self.set_margin_start(14)
        self.set_margin_end(14)
        self.items = []
        self.index = 0
        self.trashed = 0
        self.kept = 0

        head = Gtk.Box(spacing=8)
        title = Gtk.Label()
        title.set_markup(t("<b>Fotos y videos seguros</b>"))
        title.set_xalign(0)
        head.append(title)
        self.counter = label("", dim=True)
        head.append(self.counter)
        self.reload_btn = Gtk.Button.new_with_label(t("Actualizar lista"))
        self.reload_btn.set_margin_start(12)
        self.reload_btn.connect("clicked", self.on_reload)
        head.append(self.reload_btn)
        self.append(head)
        self.append(label(t("Solo capturas y archivos sueltos. Las carpetas de temas, proyectos e iconos están fuera. Todo va a la papelera."), dim=True))

        self.card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.card.add_css_class("card")
        self.card.set_margin_top(6)
        self.card.set_margin_bottom(6)
        self.image = Gtk.Picture()
        self.image.set_can_shrink(True)
        self.image.set_content_fit(Gtk.ContentFit.CONTAIN)
        self.image.set_size_request(-1, 300)
        self.video = Gtk.Video()
        self.video.set_size_request(-1, 300)
        self.video.set_visible(False)
        self.card.append(self.video)
        self.card.append(self.image)
        self.last_label = label("", dim=True)
        self.last_label.set_halign(Gtk.Align.CENTER)
        status_row = Gtk.Box(spacing=6)
        status_row.set_halign(Gtk.Align.CENTER)
        status_row.append(self.last_label)
        self.append(status_row)
        self.name_label = Gtk.Label()
        self.name_label.set_halign(Gtk.Align.CENTER)
        self.card.append(self.name_label)
        self.meta_label = label("", dim=True)
        self.meta_label.set_halign(Gtk.Align.CENTER)
        self.card.append(self.meta_label)
        self.path_label = label("", dim=True)
        self.path_label.set_halign(Gtk.Align.CENTER)
        self.card.append(self.path_label)
        self.append(self.card)

        actions = Gtk.Box(spacing=10)
        actions.set_halign(Gtk.Align.CENTER)
        self.trash_btn = Gtk.Button.new_with_label(t("← Papelera"))
        self.trash_btn.add_css_class("destructive-action")
        self.trash_btn.connect("clicked", self.on_trash)
        self.keep_btn = Gtk.Button.new_with_label(t("Quedarme →"))
        self.keep_btn.add_css_class("suggested-action")
        self.keep_btn.connect("clicked", self.on_keep)
        actions.append(self.trash_btn)
        actions.append(self.keep_btn)
        self.append(actions)

        drag = Gtk.GestureDrag.new()
        drag.connect("drag-begin", self.on_drag_begin)
        drag.connect("drag-end", self.on_drag_end)
        self.card.add_controller(drag)
        self.start_x = 0.0
        self.load()

    def load(self):
        self.counter.set_text(t("Buscando archivos seguros…"))
        self.trash_btn.set_sensitive(False)
        self.keep_btn.set_sensitive(False)

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, t("No se pudo buscar"), result[1])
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
                self.counter.set_text(t("Listo. Papelera: {t}. Conservados: {k}.").format(t=self.trashed, k=self.kept))
                self.name_label.set_markup(t("<b>Terminaste la lista</b>"))
                self.meta_label.set_text(t("Pulsa Actualizar lista para volver a escanear."))
                self.path_label.set_text("")
            else:
                self.counter.set_text(t("Sin archivos seguros"))
                self.name_label.set_markup(t("<b>No hay capturas sueltas</b>"))
                self.meta_label.set_text(t("Revisa Descargas, Imágenes y Videos a mano."))
                self.path_label.set_text("")
            self.image.set_paintable(None)
            self.video.set_visible(False)
            if self.video.get_media_stream() is not None:
                self.video.set_filename(None)
            self.trash_btn.set_sensitive(False)
            self.keep_btn.set_sensitive(False)
            return
        self.counter.set_text(t("{i} de {n}  ·  Papelera: {t}  ·  Conservados: {k}").format(i=self.index + 1, n=len(self.items), t=self.trashed, k=self.kept))
        self.trash_btn.set_sensitive(True)
        self.keep_btn.set_sensitive(True)
        self.name_label.set_markup(f"<b>{item['name']}</b>")
        kind_text = t("Imagen") if item["kind"] == "image" else t("Video")
        self.meta_label.set_text(f"{kind_text}  ·  {item['size_text']}")
        self.path_label.set_text(item["path"])
        pixbuf = None
        if item["kind"] == "image":
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_size(item["path"], 720, 380)
            except Exception:
                pixbuf = None
        if item["kind"] == "video":
            self.image.set_paintable(None)
            self.image.set_visible(False)
            self.video.set_visible(True)
            self.video.set_filename(item["path"])
            self.video.get_media_stream().seek(0) if self.video.get_media_stream() else None
        elif pixbuf is not None:
            self.video.set_visible(False)
            if self.video.get_media_stream() is not None:
                self.video.set_filename(None)
            self.image.set_visible(True)
            texture = Gdk.Texture.new_for_pixbuf(pixbuf)
            self.image.set_paintable(texture)
        else:
            self.video.set_visible(False)
            if self.video.get_media_stream() is not None:
                self.video.set_filename(None)
            self.image.set_visible(True)
            self.image.set_paintable(None)
            icon = Gtk.Image.new_from_icon_name("image-x-generic" if item["kind"] == "image" else "video-x-generic")
            icon.set_pixel_size(96)
            self.image.set_child(icon)

    def advance(self, trashed):
        item = self.current()
        if item is None:
            return
        if trashed:
            sweeper.trash(item["path"])
            self.trashed += 1
            self.last_label.set_text(t("A la papelera: {name}").format(name=item["name"]))
            notice(t("A la papelera: {name}").format(name=item["name"]))
        else:
            self.kept += 1
            self.last_label.set_text(t("Conservado: {name}").format(name=item["name"]))
        self.index += 1
        self.show_current()

    def on_trash(self, _button):
        self.advance(True)

    def on_keep(self, _button):
        self.advance(False)

    def on_drag_begin(self, _gesture, start_x, _start_y):
        self.start_x = start_x

    def on_drag_end(self, _gesture, offset_x, _offset_y):
        if offset_x < -70:
            self.advance(True)
        elif offset_x > 70:
            self.advance(False)
