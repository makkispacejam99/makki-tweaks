import os
import shutil
import subprocess
import tempfile
import threading
import time

from model.util import human_size

IMAGES = {".jpg", ".jpeg", ".png", ".webp"}
VIDEOS = {".mp4", ".mkv", ".mov", ".avi", ".webm"}
PDFS = {".pdf"}
AUDIOS = {".mp3", ".wav", ".flac", ".m4a", ".ogg"}

GROUPS = [
    ("Imágenes", IMAGES),
    ("Videos", VIDEOS),
    ("PDF", PDFS),
    ("Audio", AUDIOS),
]


def group_of(path):
    ext = os.path.splitext(path)[1].lower()
    for name, exts in GROUPS:
        if ext in exts:
            return name
    return ""


def info(path):
    try:
        size = os.path.getsize(path)
    except OSError:
        size = 0
    return {"path": path, "name": os.path.basename(path), "ext": os.path.splitext(path)[1].lower(), "group": group_of(path), "size": size, "size_text": human_size(size)}


def roots():
    home = os.path.expanduser("~")
    try:
        from gi.repository import GLib

        pics = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES)
        vids = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_VIDEOS)
        downs = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
        mus = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_MUSIC)
        docs = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS)
    except Exception:
        pics = vids = downs = mus = docs = ""
    out = []
    for path in (pics, vids, downs, mus, docs, os.path.join(home, "Pictures"), os.path.join(home, "Videos"), os.path.join(home, "Descargas"), os.path.join(home, "Downloads"), os.path.join(home, "Music"), os.path.join(home, "Documents")):
        if path and os.path.isdir(path) and path not in out:
            out.append(path)
    return out


SKIP_DIRS = {"assets", "themes", "icons", "cursors", "cinnamon", "gtk-3.0", "gtk-4.0", "metacity-1", "gnome-shell", "node_modules", ".git", "affinity", "wine", "drive_c", "winetricks", ".config", "widgets-desktop", "fluent"}
SKIP_WORDS = ("affinity", "wine", "drive_c", ".config", "widgets-desktop", "fluent", "assets", "themes", "icons", "cinnamon", "gtk-")


def scan_group(name):
    wanted = dict(GROUPS).get(name, set())
    found = []
    home = os.path.expanduser("~")
    for root in roots():
        for dirpath, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d.lower() not in SKIP_DIRS]
            low = dirpath.lower()
            if any(word in low for word in SKIP_WORDS):
                dirs[:] = []
                continue
            for filename in files:
                if filename.startswith("."):
                    continue
                if os.path.splitext(filename)[1].lower() not in wanted:
                    continue
                path = os.path.join(dirpath, filename)
                rel = os.path.relpath(path, home)
                parts = rel.split("/")[:-1]
                if any(p.lower() in SKIP_DIRS for p in parts):
                    continue
                found.append(info(path))
    found.sort(key=lambda item: item["size"], reverse=True)
    return found


def supported(path):
    return bool(group_of(path))


def estimate_saved(path, size):
    if size <= 0:
        return 0
    ext = os.path.splitext(path)[1].lower()
    group = group_of(path)
    if group == "Imágenes":
        ratio = 0.45 if ext == ".png" else 0.80
    elif group == "Videos":
        ratio = 0.60
    elif group == "PDF":
        ratio = 0.70
    elif group == "Audio":
        ratio = 0.75 if ext in (".wav", ".flac") else 0.85
    else:
        ratio = 1.0
    return max(0, int(size * (1.0 - ratio)))


def compress_image(src, dst, progress=None):
    if src.lower().endswith(".png") and not _has_alpha(src):
        return _run_progress(["magick", src, "-strip", "-interlace", "Plane", "-quality", "82", dst], src, dst, progress)
    return _run_progress(["magick", src, "-strip", "-quality", "82", dst], src, dst, progress)


def _has_alpha(path):
    try:
        result = subprocess.run(["magick", "identify", "-format", "%m %[alpha]", path], capture_output=True, text=True, timeout=20)
        return "alpha" in result.stdout.lower() and "undefined" not in result.stdout.lower()
    except Exception:
        return True


def compress_video(src, dst, progress=None):
    ext = os.path.splitext(dst)[1].lower()
    if ext == ".mkv":
        return _run_progress(["ffmpeg", "-y", "-v", "error", "-i", src, "-c:v", "libx265", "-crf", "28", "-preset", "medium", "-c:a", "copy", dst], src, dst, progress)
    return _run_progress(["ffmpeg", "-y", "-v", "error", "-i", src, "-c:v", "libx264", "-crf", "26", "-preset", "medium", "-c:a", "aac", "-b:a", "128k", dst], src, dst, progress)


def compress_pdf(src, dst, progress=None):
    if shutil.which("gs"):
        return _run_progress(["gs", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.5", "-dPDFSETTINGS=/ebook", "-dNOPAUSE", "-dQUIET", "-dBATCH", "-sOutputFile=" + dst, src], src, dst, progress)
    return False


def compress_audio(src, dst, progress=None):
    ext = os.path.splitext(dst)[1].lower()
    if ext == ".mp3":
        return _run_progress(["ffmpeg", "-y", "-v", "error", "-i", src, "-c:a", "libmp3lame", "-b:a", "192k", dst], src, dst, progress)
    if ext == ".ogg":
        return _run_progress(["ffmpeg", "-y", "-v", "error", "-i", src, "-c:a", "libvorbis", "-b:a", "192k", dst], src, dst, progress)
    if ext in (".wav", ".flac", ".m4a") and src.lower().endswith(ext):
        return _run_progress(["ffmpeg", "-y", "-v", "error", "-i", src, "-c:a", "copy", dst], src, dst, progress) if ext == ".flac" else False
    return _run_progress(["ffmpeg", "-y", "-v", "error", "-i", src, "-c:a", "aac", "-b:a", "160k", dst], src, dst, progress)


def _run_progress(cmd, src, dst, progress=None):
    target = max(1, _size(src))
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        return False
    stop = threading.Event()

    def watch():
        while not stop.is_set():
            if progress is not None and dst and os.path.isfile(dst):
                progress(path=src, done=_size(dst), total=target)
            stop.wait(0.4)

    thread = threading.Thread(target=watch, daemon=True)
    thread.start()
    try:
        code = proc.wait(timeout=900)
    except subprocess.TimeoutExpired:
        proc.kill()
        code = proc.wait()
        stop.set()
        thread.join(timeout=1)
        return False
    stop.set()
    thread.join(timeout=1)
    return code == 0


def _run(cmd, cwd=None):
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=900, cwd=cwd)
        return result.returncode == 0
    except Exception:
        return False


def compress_one(path, progress=None, keep_original=False):
    group = group_of(path)
    if not group:
        return {"path": path, "ok": False, "before": _size(path), "after": _size(path), "error": "Tipo no soportado"}
    folder = os.path.dirname(path) or "."
    tmp = tempfile.mkdtemp(prefix=".makki-comp-", dir=folder)
    try:
        ext = os.path.splitext(path)[1].lower()
        out_ext = ext
        if group == "Imágenes" and ext == ".png":
            out_name = os.path.splitext(os.path.basename(path))[0] + ".png"
        elif group == "Videos" and ext in (".mov", ".avi", ".webm"):
            out_name = os.path.splitext(os.path.basename(path))[0] + ".mp4"
            out_ext = ".mp4"
        elif group == "Audio" and ext == ".wav":
            out_name = os.path.splitext(os.path.basename(path))[0] + ".mp3"
            out_ext = ".mp3"
        else:
            out_name = os.path.basename(path)
        dst = os.path.join(tmp, out_name)
        if group == "Imágenes":
            ok = compress_image(path, dst, progress)
        elif group == "Videos":
            ok = compress_video(path, dst, progress)
        elif group == "PDF":
            ok = compress_pdf(path, dst, progress)
        elif group == "Audio":
            ok = compress_audio(path, dst, progress)
        else:
            ok = False
        if not ok or not os.path.isfile(dst) or os.path.getsize(dst) == 0:
            return {"path": path, "ok": False, "before": _size(path), "after": _size(path), "error": "No se pudo comprimir"}
        before = _size(path)
        after = os.path.getsize(dst)
        final = os.path.join(folder, os.path.basename(dst))
        if keep_original and final == path:
            final = free_name(final)
        if final != path and os.path.exists(final):
            shutil.rmtree(tmp, ignore_errors=True)
            return {"path": path, "ok": False, "before": before, "after": before, "error": "Ya existe " + os.path.basename(final)}
        if after >= before and final == path:
            shutil.rmtree(tmp, ignore_errors=True)
            return {"path": path, "ok": False, "before": before, "after": after, "error": "No gana espacio"}
        shutil.copy2(dst, final)
        if final != path and not keep_original:
            os.unlink(path)
        if progress is not None:
            progress(path=path, done=before, total=before)
        return {"path": path, "ok": True, "before": before, "after": after, "final": final}
    except Exception as error:
        return {"path": path, "ok": False, "before": _size(path), "after": _size(path), "error": str(error)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _size(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def free_name(path):
    name, ext = os.path.splitext(path)
    candidate = name + "-makki" + ext
    n = 2
    while os.path.exists(candidate):
        candidate = f"{name}-makki-{n}{ext}"
        n += 1
    return candidate


def compress_many(paths, progress=None, keep_original=False):
    results = []
    for path in paths:
        results.append(compress_one(path, progress, keep_original))
    return results
