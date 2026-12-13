import os
import subprocess

from model.util import human_size

IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".avif"}
VIDEOS = {".mp4", ".mkv"}
SKIP_NAMES = {"assets", "themes", "icons", "cursors", "node_modules", ".git", "__pycache__", "screenshots", "cinnamon", "gtk-3.0", "gtk-4.0", "metacity-1", "gnome-shell"}
SKIP_EXT_PARTS = (".min.",)
SKIP_SUFFIXES = ("screenshot", "captura", "preview", "thumb", "-wallpaper", "fondo")


def media_roots():
    home = os.path.expanduser("~")
    try:
        from gi.repository import GLib

        pics = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES)
        vids = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_VIDEOS)
        docs = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS)
        downs = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
    except Exception:
        pics, vids, docs, downs = "", "", "", ""
    roots = []
    for path in (pics, vids, downs, docs, os.path.join(home, "Pictures"), os.path.join(home, "Videos"), os.path.join(home, "Descargas"), os.path.join(home, "Downloads")):
        if path and os.path.isdir(path) and path not in roots:
            roots.append(path)
    return roots


def kind_of(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGES:
        return "image"
    if ext in VIDEOS:
        return "video"
    return ""


def safe_name(name):
    low = name.lower()
    if low.startswith(("screenshot", "captura", "screen-shot", "img_", "pic_", "photo_", "copia", "copy")):
        return True
    return any(part in low for part in SKIP_SUFFIXES)


def skip_path(dirpath):
    parts = dirpath.lower().split(os.sep)
    return any(part in SKIP_NAMES for part in parts)


def scan():
    items = []
    for root in media_roots():
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d.lower() not in SKIP_NAMES]
            if skip_path(dirpath):
                continue
            for name in files:
                if name.startswith("."):
                    continue
                if any(part in name.lower() for part in SKIP_EXT_PARTS):
                    continue
                path = os.path.join(dirpath, name)
                kind = kind_of(path)
                if not kind:
                    continue
                if kind == "image" and not safe_name(name):
                    continue
                try:
                    size = os.path.getsize(path)
                except OSError:
                    continue
                items.append(
                    {
                        "path": path,
                        "name": name,
                        "kind": kind,
                        "size": size,
                        "size_text": human_size(size),
                    }
                )
    items.sort(key=lambda item: item["path"])
    return items


def trash(path):
    result = subprocess.run(["gio", "trash", path], capture_output=True, text=True)
    return result.returncode == 0
