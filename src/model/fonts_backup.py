import os
import zipfile

EXTS = {".ttf", ".otf", ".ttc", ".woff", ".woff2", ".pfb", ".afm"}


def font_dirs():
    home = os.path.expanduser("~")
    dirs = []
    for path in (os.path.join(home, ".local", "share", "fonts"), os.path.join(home, ".fonts")):
        if os.path.isdir(path) and path not in dirs:
            dirs.append(path)
    return dirs


def list_fonts():
    found = []
    for base in font_dirs():
        for dirpath, dirs, files in os.walk(base):
            for name in files:
                if os.path.splitext(name)[1].lower() in EXTS:
                    found.append(os.path.join(dirpath, name))
    found.sort()
    return found


def backup(out_path, progress=None):
    fonts = list_fonts()
    bases = font_dirs()
    written = 0
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_STORED) as archive:
        for path in fonts:
            for base in bases:
                if path.startswith(base):
                    arcname = os.path.relpath(path, base)
                    break
            else:
                arcname = os.path.basename(path)
            archive.write(path, arcname)
            written += 1
            if progress is not None:
                progress(written, len(fonts), arcname)
    return written, os.path.getsize(out_path)
