import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from controller.main_controller import build_notebook


class MainWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Makki Tweaks")
        self.set_default_size(760, 560)
        self.set_border_width(0)
        notebook = build_notebook(self)
        self.add(notebook)
        self.connect("destroy", Gtk.main_quit)
