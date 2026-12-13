import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk

from model import cleaner
from model.util import human_size
from view4.common4 import label, progress_close, progress_update, run_async, show_error, show_info, show_progress
from view4.i18n import t


class Cleaner4(Gtk.Box):
    def __init__(self, parent, overlay):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.parent = parent
        self.overlay = overlay
        self._total = 0
        self._done_bytes = 0
        self._progress_dialog = None
        self.set_margin_top(14)
        self.set_margin_bottom(14)
        self.set_margin_start(14)
        self.set_margin_end(14)

        head = Gtk.Box(spacing=8)
        title = Gtk.Label()
        title.set_markup(t("<b>Limpieza rápida</b>"))
        title.set_xalign(0)
        head.append(title)
        self.summary = label("", dim=True)
        head.append(self.summary)
        self.rescan = Gtk.Button.new_with_label(t("Actualizar"))
        self.rescan.set_margin_start(12)
        self.rescan.connect("clicked", self.on_rescan)
        head.append(self.rescan)
        self.append(head)
        self.append(label(t("Solo se borra el contenido de carpetas que se regeneran solas. Nunca se toca Affinity, Wine ni tus documentos."), dim=True))

        page = Adw.PreferencesPage()
        group = Adw.PreferencesGroup()
        page.add(group)
        self.group = group
        self.checks = {}
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_child(page)
        scrolled.set_vexpand(True)
        self.append(scrolled)

        foot = Gtk.Box(spacing=8)
        foot.set_halign(Gtk.Align.END)
        self.clean = Gtk.Button.new_with_label(t("Limpiar seleccionados"))
        self.clean.add_css_class("suggested-action")
        self.clean.set_sensitive(False)
        self.clean.connect("clicked", self.on_clean)
        foot.append(self.clean)
        self.append(foot)
        self.rows = []
        self.group_rows = []
        self.load()

    def load(self):
        self.clean.set_sensitive(False)
        self.summary.set_text(t("Escaneando…"))

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, t("No se pudo escanear"), result[1])
                self.summary.set_text("")
                return
            self.rows = result
            self.checks = {}
            for old in list(self.group_rows):
                self.group.remove(old)
            self.group_rows = []
            total = 0
            for row in self.rows:
                total += row["size"]
                action = Adw.ActionRow.new()
                action.set_title(row["label"])
                action.set_subtitle(t("{path} · {count} archivos").format(path=row["path"], count=row["count"]))
                right = Gtk.Label(label=row["size_text"])
                right.set_valign(Gtk.Align.CENTER)
                action.add_suffix(right)
                check = Gtk.CheckButton()
                check.set_valign(Gtk.Align.CENTER)
                check.path = row["path"]
                check.connect("toggled", self.on_toggle)
                action.add_suffix(check)
                self.checks[row["path"]] = check
                self.group.add(action)
                self.group_rows.append(action)
            self.summary.set_text(t("Total: {size} en {n} ubicaciones").format(size=human_size(total), n=len(self.rows)))
            self._total = total

        run_async(cleaner.scan, done)

    def on_rescan(self, _button):
        self.load()

    def on_toggle(self, _check):
        self.clean.set_sensitive(bool(self.selected_paths()))

    def selected_paths(self):
        return [path for path, check in self.checks.items() if check.get_active()]

    def on_clean(self, _button):
        paths = self.selected_paths()
        if not paths:
            return
        dialog = Adw.AlertDialog.new(t("Limpiar seleccionados"), t("Se borrará el contenido de {n} ubicaciones. ¿Continuar?").format(n=len(paths)))
        dialog.add_response("cancel", t("Cancelar"))
        dialog.add_response("ok", t("Limpiar"))
        dialog.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("cancel")
        dialog.connect("response", self.on_confirm, paths)
        dialog.present(self.parent)

    def on_confirm(self, dialog, response, paths):
        if response != "ok":
            return
        self.clean.set_sensitive(False)
        by_path = {row["path"]: row["size"] for row in self.rows}
        total = sum(by_path.get(path, 0) for path in paths)
        self._total = total or 1
        self._done_bytes = 0
        progress = show_progress(self.parent, t("Limpiando…"))
        self._progress_dialog = progress
        progress.present(self.parent)

        def step(amount):
            self._done_bytes += amount
            frac = self._done_bytes / self._total
            progress_update(progress, frac, t("Borrando… {done} de {total}").format(done=human_size(self._done_bytes), total=human_size(total)))

        def done(result):
            progress_close(progress)
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, t("Error al limpiar"), result[1])
            else:
                show_info(self.parent, t("Limpieza lista"), t("Espacio liberado: {size}").format(size=human_size(result)))
            self.load()

        run_async(lambda: cleaner.clear(paths, step), done)
