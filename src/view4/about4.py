import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk

from view4.i18n import t

TEXT = (
    "Hola, soy MakkiDev. Pasarse a Linux siendo principiante no tiene por qué ser difícil: "
    "he creado esta app para facilitar tu adaptación al entorno de Linux.\n\n"
    "En Makki Tweaks podrás encontrar herramientas para limpiar de manera segura los archivos basura del sistema, "
    "enviar a la papelera las fotos o videos que ya no necesitas, hacer respaldos de tus tipografías, "
    "organizar tu carpeta de descargas automáticamente, desinstalar aplicaciones (tal como lo harías en tu móvil) "
    "e incluso comprimir tus archivos.\n\n"
    "Makki significa rollo, y esta app enrolla el desorden poco a poco, sin romper nada de tu sistema.\n\n"
    "Puedes guardar, apoyar el proyecto, compartirlo o crear tu propia versión con el código: toda ayuda es bienvenida. "
    "Hagamos crecer juntos a Linux.\n\n"
    "Hecho con ❤️ por MakkiDev"
)

GITHUB = "https://github.com/makkispacejam99/makki-tweaks"
KOFI = "https://ko-fi.com/makkispacejam"


class About4(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.set_margin_top(20)
        self.set_margin_bottom(20)
        self.set_margin_start(20)
        self.set_margin_end(20)
        al = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        al.set_valign(Gtk.Align.START)
        al.set_hexpand(True)
        al.set_vexpand(True)
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        inner.set_size_request(520, -1)
        inner.set_halign(Gtk.Align.CENTER)
        inner.set_vexpand(False)
        al.append(inner)
        self.append(al)
        pix = Gtk.Image.new_from_icon_name("makki-tweaks")
        pix.set_pixel_size(140)
        pix.set_halign(Gtk.Align.CENTER)
        inner.append(pix)
        title = Gtk.Label()
        title.set_markup("<b><big>Makki Tweaks</big></b>")
        title.set_halign(Gtk.Align.CENTER)
        inner.append(title)
        sub = Gtk.Label(label=t("Limpia y ordena tu Linux sin miedo"))
        sub.add_css_class("dim-label")
        sub.set_halign(Gtk.Align.CENTER)
        inner.append(sub)
        text = Gtk.Label(wrap=True)
        text.set_markup(t(TEXT))
        text.set_xalign(0)
        inner.append(text)
        row = Gtk.Box(spacing=8)
        row.set_halign(Gtk.Align.CENTER)
        web = Gtk.LinkButton.new_with_label("GitHub")
        web.set_uri(GITHUB)
        row.append(web)
        kofi = Gtk.LinkButton.new_with_label("Ko-fi")
        kofi.set_uri(KOFI)
        row.append(kofi)
        inner.append(row)
        ver = Gtk.Label(label=t("Versión 1.0"))
        ver.add_css_class("dim-label")
        ver.set_halign(Gtk.Align.CENTER)
        inner.append(ver)
