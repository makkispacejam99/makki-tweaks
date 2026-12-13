import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk

from model import compressor
from model.util import human_size
from view4.common4 import label, progress_close, progress_update, run_async, show_error, show_info, show_progress
from view4.i18n import t


class Compress4(Gtk.Box):
    def __init__(self, parent, overlay):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.parent = parent
        self.overlay = overlay
        self.set_margin_top(14)
        self.set_margin_bottom(14)
        self.set_margin_start(14)
        self.set_margin_end(14)
        self.items = []
        self.checked = set()

        head = Gtk.Box(spacing=8)
        title = Gtk.Label()
        title.set_markup(t("<b>Comprimir archivos</b>"))
        title.set_xalign(0)
        head.append(title)
        self.count = label("", dim=True)
        head.append(self.count)
        self.append(head)
        self.append(label(t("Baja el peso sin meter en .zip. Arrastra o elige archivos, verás la lista y solo se reemplaza si el nuevo pesa menos."), dim=True))
        self.append(label(t("Al comprimir podrás elegir: reemplazar el original o conservar ambos (el nuevo se llama -makki)."), dim=True))

        self.drop_area = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.drop_area.add_css_class("card")
        self.drop_area.set_size_request(-1, 110)
        drop_title = Gtk.Label()
        drop_title.set_markup(t("<b>Suelta archivos aquí</b>"))
        drop_title.set_halign(Gtk.Align.CENTER)
        self.drop_area.append(drop_title)
        drop_hint = label(t("Imágenes, videos, PDF y audio"), dim=True)
        drop_hint.set_halign(Gtk.Align.CENTER)
        self.drop_area.append(drop_hint)
        self.add_btn = Gtk.Button.new_with_label(t("Elegir archivos…"))
        self.add_btn.set_halign(Gtk.Align.CENTER)
        self.add_btn.connect("clicked", self.on_add)
        self.drop_area.append(self.add_btn)
        drop = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        drop.connect("drop", self.on_drop)
        self.drop_area.add_controller(drop)
        self.append(self.drop_area)

        row = Gtk.Box(spacing=8)
        row.append(label(t("Buscar sueltos por tipo:"), dim=True))
        self.group_box = Gtk.ComboBoxText()
        for name, _exts in compressor.GROUPS:
            self.group_box.append_text(name)
        self.group_box.set_active(0)
        row.append(self.group_box)
        self.scan_btn = Gtk.Button.new_with_label(t("Buscar en mi PC"))
        self.scan_btn.connect("clicked", self.on_scan)
        row.append(self.scan_btn)
        self.append(row)

        self.list_box = Gtk.ListBox()
        self.list_box.set_selection_mode(Gtk.SelectionMode.NONE)
        self.list_box.add_css_class("boxed-list")
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_child(self.list_box)
        scrolled.set_vexpand(True)
        self.append(scrolled)

        foot = Gtk.Box(spacing=8)
        foot.set_halign(Gtk.Align.END)
        self.all_btn = Gtk.Button.new_with_label(t("Desmarcar todos"))
        self.all_btn.connect("clicked", self.on_mark_all)
        foot.append(self.all_btn)
        self.clear_btn = Gtk.Button.new_with_label(t("Vaciar lista"))
        self.clear_btn.connect("clicked", self.on_clear)
        foot.append(self.clear_btn)
        self.go_btn = Gtk.Button.new_with_label(t("Comprimir"))
        self.go_btn.add_css_class("suggested-action")
        self.go_btn.set_sensitive(False)
        self.go_btn.connect("clicked", self.on_go)
        foot.append(self.go_btn)
        self.append(foot)
        self.refresh()

    def marked(self):
        return [item for item in self.items if item["path"] in self.checked]

    def refresh_counts(self):
        sel = self.marked()
        total = sum(item["size"] for item in sel)
        self.count.set_text(t("{n} marcados · {size} de {total} en lista").format(n=len(sel), size=human_size(total), total=len(self.items)))
        self.go_btn.set_label(t("Comprimir ({n})").format(n=len(sel)) if sel else t("Comprimir"))
        self.go_btn.set_sensitive(bool(sel))
        self.all_btn.set_label(t("Desmarcar todos") if len(sel) == len(self.items) and self.items else t("Marcar todos"))

    def on_check(self, check, path):
        if check.get_active():
            self.checked.add(path)
        else:
            self.checked.discard(path)
        self.refresh_counts()

    def on_mark_all(self, _button):
        if self.items and len(self.marked()) == len(self.items):
            self.checked = set()
        else:
            self.checked = {item["path"] for item in self.items}
        self.refresh()

    def refresh(self):
        for child in list(self.list_box):
            self.list_box.remove(child)
        for item in self.items:
            row = Gtk.ListBoxRow()
            box = Gtk.Box(spacing=10)
            box.set_margin_top(6)
            box.set_margin_bottom(6)
            box.set_margin_start(10)
            box.set_margin_end(10)
            icon_name = "image-x-generic"
            if item["group"] == "Videos":
                icon_name = "video-x-generic"
            elif item["group"] == "PDF":
                icon_name = "application-pdf"
            elif item["group"] == "Audio":
                icon_name = "audio-x-generic"
            check = Gtk.CheckButton()
            check.set_active(item["path"] in self.checked)
            check.connect("toggled", self.on_check, item["path"])
            box.append(check)
            box.append(Gtk.Image.new_from_icon_name(icon_name))
            texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            main = Gtk.Label(label=item["name"])
            main.set_xalign(0)
            sub = label(item["path"] + "  ·  " + item["size_text"], dim=True)
            texts.append(main)
            texts.append(sub)
            box.append(texts)
            row.set_child(box)
            row.item_path = item["path"]
            self.list_box.append(row)
        self.refresh_counts()

    def add_paths(self, paths):
        seen = {item["path"] for item in self.items}
        for path in paths:
            if path in seen:
                continue
            if not compressor.supported(path):
                continue
            self.items.append(compressor.info(path))
            self.checked.add(path)
            seen.add(path)
        self.refresh()

    def on_add(self, _button):
        chooser = Gtk.FileChooserNative.new(t("Elegir archivos"), self.parent, Gtk.FileChooserAction.OPEN, t("Abrir"), t("Cancelar"))
        chooser.set_select_multiple(True)
        chooser.connect("response", self.on_add_done)
        chooser.show()

    def on_add_done(self, chooser, response):
        if response != Gtk.ResponseType.ACCEPT:
            return
        files = chooser.get_files()
        paths = []
        for i in range(files.get_n_items()):
            f = files.get_item(i)
            path = f.get_path()
            if path:
                paths.append(path)
        self.add_paths(paths)

    def on_drop(self, _target, files, _x, _y):
        paths = []
        for i in range(files.get_n_items()):
            f = files.get_item(i)
            path = f.get_path()
            if path:
                paths.append(path)
        before = len(self.items)
        self.add_paths(paths)
        return len(self.items) > before

    def on_scan(self, _button):
        name = self.group_box.get_active_text() or "Imágenes"
        self.count.set_text(t("Buscando…"))
        self.go_btn.set_sensitive(False)

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, t("No se pudo buscar"), result[1])
                self.refresh()
                return
            self.items = result
            self.checked = {item["path"] for item in result}
            self.refresh()

        run_async(lambda: compressor.scan_group(name), done)

    def on_clear(self, _button):
        self.items = []
        self.checked = set()
        self.refresh()

    def on_go(self, _button):
        sel = self.marked()
        if not sel:
            return
        total = sum(item["size"] for item in sel)
        est = sum(compressor.estimate_saved(item["path"], item["size"]) for item in sel)
        est_txt = human_size(est)
        lines = "\n".join(f"{item['name']} ({item['size_text']})" for item in sel[:12])
        if len(sel) > 12:
            lines += "\n" + t("… y {n} más").format(n=len(sel) - 12)
        body = lines + "\n\n" + t("Total hoy: {total}").format(total=human_size(total)) + "\n" + t("Ahorro estimado: {size} (el final puede variar; solo se reemplaza si el nuevo pesa menos).").format(size=est_txt) + "\n\n" + t("¿Qué hacemos con el original?") + "\n" + t("• Reemplazar: el nuevo ocupa su lugar. El viejo se va.") + "\n" + t("• Conservar ambos: el nuevo se guarda como -makki al lado del viejo.") + "\n\n" + t("¿Continuar?")
        dialog = Adw.AlertDialog.new(t("Vas a comprimir estos archivos"), body)
        dialog.add_response("cancel", t("Cancelar"))
        dialog.add_response("replace", t("Reemplazar"))
        dialog.add_response("keep", t("Conservar ambos"))
        dialog.set_response_appearance("replace", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_response_appearance("keep", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("replace")
        dialog.connect("response", self.on_confirm, sel)
        dialog.present(self.parent)

    def on_confirm(self, _dialog, response, sel):
        if response == "cancel":
            return
        keep_original = response == "keep"
        paths = [item["path"] for item in sel]
        total_before = sum(item["size"] for item in sel)
        done_count = [0]
        progress = show_progress(self.parent, t("Comprimiendo…"))
        progress.present(self.parent)
        self.go_btn.set_sensitive(False)

        def step(path=None, done=0, total=0):
            idx = paths.index(path) if path in paths else done_count[0]
            base = sum(item["size"] for item in sel[:idx])
            frac = (base + done) / max(1, total_before) if total > 0 else done_count[0] / max(1, len(paths))
            name = path.split("/")[-1] if path else ""
            progress_update(progress, frac, t("{done} de {total} · {name}").format(done=human_size(base + done), total=human_size(total_before), name=name))

        def done_file(path=None):
            done_count[0] += 1
            progress_update(progress, done_count[0] / max(1, len(paths)), t("{i} de {n} archivos").format(i=done_count[0], n=len(paths)))

        def done(result):
            progress_close(progress)
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, t("Error al comprimir"), result[1])
                self.go_btn.set_sensitive(True)
                return
            ok = [r for r in result if r.get("ok")]
            saved = sum(r["before"] - r["after"] for r in ok)
            mode_text = t("Conservados ambos (nuevos con -makki).") if keep_original else t("Reemplazados los originales.")
            detail = t("Comprimidos: {ok} de {n}").format(ok=len(ok), n=len(result)) + "\n" + t("Ahorro: {size}").format(size=human_size(saved)) + "\n" + mode_text
            fails = [r for r in result if not r.get("ok")]
            if fails:
                detail += "\n\n" + t("Sin cambio:") + "\n" + "\n".join(f"{r['path'].split('/')[-1]}: {r.get('error','')}" for r in fails[:8])
            show_info(self.parent, t("Compresión lista"), detail)
            if keep_original:
                existing = {item["path"] for item in self.items}
                for r in ok:
                    final = r.get("final")
                    if final and final not in existing:
                        self.items.append(compressor.info(final))
                        existing.add(final)
            done_ok = {r["path"] for r in ok} if not keep_original else set()
            self.items = [item for item in self.items if item["path"] not in done_ok]
            self.checked = {p for p in self.checked if p not in done_ok}
            self.checked.difference_update({r.get("final") for r in ok if r.get("final") != r["path"]})
            self.refresh()

        run_async(lambda: compressor.compress_many(paths, step, keep_original), done)
