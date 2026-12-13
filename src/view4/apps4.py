import subprocess

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk

from model import apps as apps_module
from view4.common4 import label, progress_close, progress_update, run_async, show_error, show_info, show_progress
from view4.i18n import t


class Apps4(Gtk.Box):
    def __init__(self, parent, overlay):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.parent = parent
        self.overlay = overlay
        self.set_margin_top(14)
        self.set_margin_bottom(14)
        self.set_margin_start(14)
        self.set_margin_end(14)

        head = Gtk.Box(spacing=8)
        title = Gtk.Label()
        title.set_markup(t("<b>Desinstalar aplicaciones</b>"))
        title.set_xalign(0)
        head.append(title)
        self.count = label("", dim=True)
        head.append(self.count)
        self.rescan = Gtk.Button.new_with_label(t("Actualizar"))
        self.rescan.set_margin_start(12)
        self.rescan.connect("clicked", self.on_rescan)
        head.append(self.rescan)
        self.append(head)

        self.search = Gtk.SearchEntry()
        self.search.set_placeholder_text(t("Buscar aplicación…"))
        self.search.connect("search-changed", self.on_search)
        self.append(self.search)
        self.append(label(t("Ordenado por riesgo: Seguro, Bajo, Medio, Crítico. Los críticos no se pueden borrar desde aquí."), dim=True))

        self.store = Gtk.StringList()
        self.selection = Gtk.NoSelection.new(self.store)
        self.listview = Gtk.ListView.new(self.selection, None)
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self.on_setup)
        factory.connect("bind", self.on_bind)
        self.listview.set_factory(factory)
        self.listview.set_model(self.selection)
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_child(self.listview)
        scrolled.set_vexpand(True)
        self.append(scrolled)

        foot = Gtk.Box(spacing=8)
        foot.set_halign(Gtk.Align.END)
        self.all_btn = Gtk.Button.new_with_label(t("Marcar todos"))
        self.all_btn.connect("clicked", self.on_mark_all)
        foot.append(self.all_btn)
        self.remove_btn = Gtk.Button.new_with_label(t("Desinstalar seleccionadas"))
        self.remove_btn.add_css_class("destructive-action")
        self.remove_btn.set_sensitive(False)
        self.remove_btn.connect("clicked", self.on_remove)
        foot.append(self.remove_btn)
        self.append(foot)
        self.data = []
        self.checked = set()
        self.by_id = {}
        self.load()

    def load(self):
        self.count.set_text(t("Cargando…"))

        def done(result):
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, t("No se pudo leer"), result[1])
                self.count.set_text("")
                return
            self.data = result
            self.checked = set()
            self.by_id = {app["id"]: app for app in self.data}
            self.refresh()
            self.refresh_btn()
            self.count.set_text(t("{n} aplicaciones").format(n=len(self.data)))

        run_async(apps_module.list_apps, done)

    def refresh(self):
        query = (self.search.get_text() or "").lower()
        self.store.splice(0, self.store.get_n_items(), [])
        texts = []
        for app in self.data:
            if query and query not in app["name"].lower() and query not in app["id"].lower():
                continue
            risk = app.get("risk", {}).get("label", "Medio")
            texts.append(f"{risk}  ·  {app['name']}  [{app.get('source', '')}]")
        self.store.splice(0, 0, texts)

    def on_search(self, _entry):
        self.refresh()
        self.refresh_btn()

    def on_mark_all(self, _button):
        usable = [a["id"] for a in self.visible_apps() if a.get("risk", {}).get("label") != "Crítico"]
        if usable and all(aid in self.checked for aid in usable):
            for aid in usable:
                self.checked.discard(aid)
        else:
            self.checked.update(usable)
        self.refresh()

    def visible_apps(self):
        query = (self.search.get_text() or "").lower()
        out = []
        for app in self.data:
            if query and query not in app["name"].lower() and query not in app["id"].lower():
                continue
            out.append(app)
        return out

    def on_rescan(self, _button):
        self.load()

    def on_setup(self, _factory, item):
        box = Gtk.Box(spacing=10)
        box.set_margin_top(6)
        box.set_margin_bottom(6)
        box.set_margin_start(10)
        box.set_margin_end(10)
        icon = Gtk.Image.new_from_icon_name("application-x-executable")
        icon.set_pixel_size(32)
        check = Gtk.CheckButton()
        check.set_valign(Gtk.Align.CENTER)
        check.connect("toggled", self.on_check, item)
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        main = Gtk.Label()
        main.set_xalign(0)
        sub = Gtk.Label()
        sub.set_xalign(0)
        sub.add_css_class("dim-label")
        texts.append(main)
        texts.append(sub)
        box.append(check)
        box.append(icon)
        box.append(texts)
        item.set_child(box)
        item.box = box
        item.check = check
        item.main = main
        item.sub = sub
        item.icon = icon

    def on_bind(self, _factory, item):
        obj = item.get_item()
        text = obj.get_string() if obj else ""
        parts = text.split("·", 1)
        risk = parts[0].strip() if parts else ""
        rest = parts[1].strip() if len(parts) > 1 else text
        item.main.set_text(rest)
        item.sub.set_text(t(risk))
        app = self.find_by_text(text)
        icon_name = (app or {}).get("icon") or "application-x-executable"
        if "/" in icon_name:
            item.icon.set_from_file(icon_name)
        else:
            item.icon.set_from_icon_name(icon_name)
        item.icon.set_pixel_size(32)
        if risk == "Crítico":
            item.sub.add_css_class("error")
            item.check.set_sensitive(False)
            item.check.set_active(False)
        else:
            item.sub.remove_css_class("error")
            item.check.set_sensitive(True)
            item.check.set_active(app is not None and app["id"] in self.checked)
        item.check._app_id = app["id"] if app else ""

    def find_by_text(self, text):
        for app in self.data:
            risk = app.get("risk", {}).get("label", "Medio")
            expected = f"{risk}  ·  {app['name']}  [{app.get('source', '')}]"
            if text == expected:
                return app
        return None

    def on_check(self, check, _item):
        aid = getattr(check, "_app_id", "")
        if not aid:
            return
        if check.get_active():
            self.checked.add(aid)
        else:
            self.checked.discard(aid)
        self.refresh_btn()

    def refresh_btn(self):
        apps = self.selected_apps()
        count = len(apps)
        visible = self.visible_apps()
        usable = [a for a in visible if a.get("risk", {}).get("label") != "Crítico"]
        if count:
            self.remove_btn.set_label(t("Desinstalar seleccionadas ({n})").format(n=count))
        else:
            self.remove_btn.set_label(t("Desinstalar seleccionadas"))
        self.remove_btn.set_sensitive(count > 0)
        if usable and all(a["id"] in self.checked for a in usable):
            self.all_btn.set_label(t("Desmarcar todos"))
        else:
            self.all_btn.set_label(t("Marcar todos"))

    def selected_apps(self):
        return [a for a in self.data if a["id"] in self.checked and a.get("risk", {}).get("label") != "Crítico"]

    def on_remove(self, _button):
        apps = [a for a in self.selected_apps() if a.get("risk", {}).get("label") != "Crítico"]
        if not apps:
            return
        lines = []
        bad = 0
        for app in apps:
            risk = app.get("risk", {})
            cmd = apps_module.uninstall_cmd(app)
            if cmd is None:
                bad += 1
                lines.append(f"{app['name']} — {t('sin método seguro (se omite)')}")
            else:
                lines.append(f"{app['name']} [{t(risk.get('label', ''))} · {app.get('source', '')}]")
        usable = len(apps) - bad
        if not usable:
            show_error(self.parent, t("No se puede desinstalar"), t("Las seleccionadas no tienen un método seguro de desinstalación."))
            return
        body = "\n".join(lines[:12])
        if len(lines) > 12:
            body += "\n" + t("… y {n} más").format(n=len(lines) - 12)
        dialog = Adw.AlertDialog.new(t("Desinstalar {n} aplicaciones").format(n=usable), body + "\n\n" + t("Esto puede pedir tu contraseña. ¿Continuar?"))
        dialog.add_response("cancel", t("Cancelar"))
        dialog.add_response("ok", t("Desinstalar"))
        dialog.set_response_appearance("ok", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.connect("response", self.on_confirm, apps)
        dialog.present(self.parent)

    def on_confirm(self, _dialog, response, apps_list):
        if response != "ok":
            return
        self.remove_btn.set_sensitive(False)
        jobs = []
        for app in apps_list:
            cmd = apps_module.uninstall_cmd(app)
            if cmd:
                jobs.append((app, cmd))
        total = len(jobs)
        progress = show_progress(self.parent, t("Desinstalando…"))
        progress.present(self.parent)
        done_count = [0]
        names = [app["name"] for app, _cmd in jobs]
        deferred = [] if total else []

        def work():
            out = []
            for index, (app, cmd) in enumerate(jobs):
                GLib.idle_add(progress_update, progress, done_count[0] / max(1, total), t("Desinstalando {name} ({i} de {n})…").format(name=app["name"], i=index + 1, n=total))
                result = subprocess.run(cmd, capture_output=True, text=True)
                out.append((app["name"], result.returncode, (result.stderr or result.stdout or "").strip()))
                done_count[0] += 1
                GLib.idle_add(progress_update, progress, done_count[0] / max(1, total), t("Listo: {name} ({i} de {n})").format(name=app["name"], i=done_count[0], n=total))
            return out

        def done(result):
            progress_close(progress)
            if isinstance(result, tuple) and result and result[0] == "__error__":
                show_error(self.parent, t("Error al desinstalar"), result[1])
            else:
                ok = [name for name, code, _msg in result if code == 0]
                bad = [(name, msg) for name, code, msg in result if code != 0]
                lines = []
                if ok:
                    lines.append(t("Desinstaladas: {n}").format(n=len(ok)))
                if bad:
                    lines.append(t("Sin desinstalar: {n}").format(n=len(bad)))
                    lines.append("")
                    lines.append("\n".join(f"{name}: {msg[:200]}" for name, msg in bad[:5]))
                if ok and not bad:
                    show_info(self.parent, t("Listo"), "\n".join(lines) or t("Listo"))
                else:
                    show_error(self.parent, t("Resultado parcial"), "\n".join(lines))
            self.load()

        run_async(work, done)