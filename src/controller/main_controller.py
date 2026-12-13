from view.apps_view import AppsView
from view.cleaner_view import CleanerView
from view.fonts_view import FontsView
from view.organizer_view import OrganizerView
from view.sweeper_view import SweeperView


def build_notebook(parent):
    import gi

    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk

    notebook = Gtk.Notebook()
    pages = [
        ("Limpieza", CleanerView(parent)),
        ("Fotos y videos", SweeperView(parent)),
        ("Tipografías", FontsView(parent)),
        ("Descargas", OrganizerView(parent)),
        ("Aplicaciones", AppsView(parent)),
    ]
    for title, page in pages:
        notebook.append_page(page, Gtk.Label(label=title))
    return notebook
