import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk

from view4.about4 import About4
from view4.apps4 import Apps4
from view4.cleaner4 import Cleaner4
from view4.compress4 import Compress4
from view4.fonts4 import Fonts4
from view4.i18n import t
from view4.organizer4 import Organizer4
from view4.sweeper4 import Sweeper4


class Main4(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Makki Tweaks")
        self.set_default_size(860, 600)
        self.set_size_request(720, 480)
        overlay = Adw.ToastOverlay()
        self._overlay = overlay
        stack = Adw.ViewStack()
        stack.set_vexpand(True)
        self.stack = stack
        pages = [
            ("limpieza", t("Limpieza"), "user-trash-symbolic"),
            ("fotos", t("Fotos y videos"), "image-missing-symbolic"),
            ("fuentes", t("Tipografías"), "font-x-generic-symbolic"),
            ("descargas", t("Descargas"), "folder-download-symbolic"),
            ("apps", t("Aplicaciones"), "application-x-executable-symbolic"),
            ("compress", t("Comprimir"), "package-x-generic-symbolic"),
            ("about", t("Sobre nosotros"), "dialog-information-symbolic"),
        ]
        self._entries = pages
        self._made = {}
        self._slots = {}
        for name, title, icon in pages:
            slot = Gtk.Box()
            self._slots[name] = slot
            stack.add_titled_with_icon(slot, name, title, icon)

        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        sidebar.set_margin_top(14)
        sidebar.set_margin_bottom(14)
        sidebar.set_margin_start(12)
        sidebar.set_margin_end(12)
        sidebar.set_size_request(190, -1)
        heading = Gtk.Label()
        heading.set_markup("<b>Makki Tweaks</b>")
        heading.set_xalign(0)
        sidebar.append(heading)
        sidebar.append(Gtk.Separator())

        menu = Gtk.ListBox()
        menu.set_selection_mode(Gtk.SelectionMode.SINGLE)
        menu.add_css_class("boxed-list")
        for name, title, icon in pages:
            row = Gtk.ListBoxRow()
            row.page_name = name
            inner = Gtk.Box(spacing=10)
            inner.set_margin_top(8)
            inner.set_margin_bottom(8)
            inner.set_margin_start(10)
            inner.set_margin_end(10)
            inner.append(Gtk.Image.new_from_icon_name(icon))
            text = Gtk.Label(label=title)
            text.set_xalign(0)
            inner.append(text)
            row.set_child(inner)
            menu.append(row)
        menu.connect("row-selected", self.on_menu)
        menu.select_row(menu.get_row_at_index(0))
        sidebar.append(menu)

        header = Adw.HeaderBar()
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content.append(header)
        content.append(stack)

        body = Gtk.Box(spacing=0)
        body.append(sidebar)
        body.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        body.append(content)
        content.set_hexpand(True)

        overlay.set_child(body)
        self.set_content(overlay)
        self.load_page("limpieza")

    def load_page(self, name):
        if name in self._made:
            return self._made[name]
        builders = {
            "limpieza": lambda: Cleaner4(self, self._overlay),
            "fotos": lambda: Sweeper4(self, self._overlay),
            "fuentes": lambda: Fonts4(self, self._overlay),
            "descargas": lambda: Organizer4(self, self._overlay),
            "apps": lambda: Apps4(self, self._overlay),
            "compress": lambda: Compress4(self, self._overlay),
            "about": lambda: About4(),
        }
        page = builders[name]()
        page.set_hexpand(True)
        slot = self._slots[name]
        slot.append(page)
        self._made[name] = page
        return page

    def on_menu(self, _menu, row):
        if row is not None:
            name = row.page_name
            self.load_page(name)
            self.stack.set_visible_child_name(name)
