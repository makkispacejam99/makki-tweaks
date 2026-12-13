import os
import shutil
import time

from model.util import human_size

TEMP_DIR = "/tmp"
TEMP_DAYS = 7
FORBIDDEN = (
    "affinity",
    "wineprefix",
    "drive_c",
    "/.wine",
    "program files",
    "programdata",
    "winetricks",
    "/.config/",
    "widgets-desktop",
    "affinity-pinch",
)


def allowed_paths():
    return {os.path.realpath(path) for _label, path in targets()}


def is_safe(path):
    real = os.path.realpath(path)
    home = os.path.expanduser("~")
    if real != TEMP_DIR and not real.startswith(home + os.sep):
        return False
    low = real.lower()
    if any(word in low for word in FORBIDDEN):
        return False
    return real in allowed_paths() or any(real.startswith(base + os.sep) for base in allowed_paths())


def targets():
    home = os.path.expanduser("~")
    cache = os.path.join(home, ".cache")
    return [
        ("Miniaturas", os.path.join(cache, "thumbnails")),
        ("Caché de fuentes", os.path.join(cache, "fontconfig")),
        ("Caché de gráficos", os.path.join(cache, "mesa_shader_cache")),
        ("Caché de gráficos (BD)", os.path.join(cache, "mesa_shader_cache_db")),
        ("Papelera", os.path.join(home, ".local", "share", "Trash")),
        ("Temporales viejos (7+ días)", TEMP_DIR),
    ]


def scan_one(path):
    total = 0
    count = 0
    stack = [path]
    while stack:
        try:
            entries = list(os.scandir(stack.pop()))
        except OSError:
            continue
        for entry in entries:
            try:
                if entry.is_dir(follow_symlinks=False):
                    stack.append(entry.path)
                else:
                    total += entry.stat(follow_symlinks=False).st_size
                    count += 1
            except OSError:
                continue
    return total, count


def old_temp_entries():
    now = time.time()
    entries = []
    try:
        names = os.listdir(TEMP_DIR)
    except OSError:
        return entries
    limit = TEMP_DAYS * 86400
    for name in names:
        path = os.path.join(TEMP_DIR, name)
        try:
            info = os.lstat(path)
        except OSError:
            continue
        if now - info.st_mtime < limit:
            continue
        if os.path.islink(path) or os.path.isfile(path) or os.path.isdir(path):
            entries.append(path)
    return entries


def scan_temp():
    total = 0
    count = 0
    for path in old_temp_entries():
        if os.path.isdir(path) and not os.path.islink(path):
            size, found = scan_one(path)
        else:
            try:
                size = os.path.getsize(path)
                found = 1
            except OSError:
                size = 0
                found = 0
        total += size
        count += found
    return total, count


def scan():
    rows = []
    for label, path in targets():
        if path == TEMP_DIR:
            size, count = scan_temp()
        elif os.path.isdir(path):
            size, count = scan_one(path)
        else:
            continue
        rows.append(
            {
                "label": label,
                "path": path,
                "size": size,
                "size_text": human_size(size),
                "count": count,
            }
        )
    return rows


def _remove(path, progress=None):
    freed = 0
    if os.path.isdir(path) and not os.path.islink(path):
        try:
            names = os.listdir(path)
        except OSError:
            names = []
        for name in names:
            freed += _remove(os.path.join(path, name), progress)
        try:
            os.rmdir(path)
        except OSError:
            shutil.rmtree(path, ignore_errors=True)
        return freed
    try:
        size = os.path.getsize(path)
        os.unlink(path)
    except OSError:
        return 0
    if progress is not None:
        progress(size)
    return size


def clear_one(path, progress=None):
    freed = 0
    if not is_safe(path) or not os.path.isdir(path):
        return 0
    for name in os.listdir(path):
        target = os.path.join(path, name)
        if not is_safe(target):
            continue
        freed += _remove(target, progress)
    return freed


def clear_temp(progress=None):
    freed = 0
    for path in old_temp_entries():
        freed += _remove(path, progress)
    return freed


def clear(paths, progress=None):
    freed = 0
    for path in paths:
        if path == TEMP_DIR:
            freed += clear_temp(progress)
        else:
            freed += clear_one(path, progress)
    return freed
