import gi


def has_adw():
    try:
        gi.require_version("Gtk", "4.0")
        gi.require_version("Adw", "1")
        return True
    except Exception:
        return False


def run():
    if has_adw():
        gi.require_version("Gtk", "4.0")
        gi.require_version("Adw", "1")
        from gi.repository import Adw

        from view4.main4 import Main4

        app = Adw.Application(application_id="dev.makki.tweaks")
        try:
            gi.require_version("Gtk", "4.0")
            from gi.repository import Gtk

            Gtk.Window.set_default_icon_name("makki-tweaks")
        except Exception:
            pass
        app.connect("activate", lambda a: Main4(a).present())
        return app.run([])
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk

    from view.main_window import MainWindow

    window = MainWindow()
    window.show_all()
    Gtk.main()
    return 0
