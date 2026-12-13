import os
import shutil

RULES = [
    ("Imágenes", {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".avif", ".svg", ".raw"}),
    ("Videos", {".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv", ".flv", ".m4v"}),
    ("Audio", {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac"}),
    ("Instaladores", {".deb", ".rpm", ".appimage", ".dmg", ".msi", ".exe", ".pkg"}),
    ("Comprimidos", {".zip", ".tar", ".gz", ".xz", ".bz2", ".7z", ".rar", ".zst"}),
    ("Documentos", {".pdf", ".doc", ".docx", ".txt", ".odt", ".ods", ".odp", ".xls", ".xlsx", ".ppt", ".pptx", ".md", ".rtf"}),
    ("Código", {".py", ".js", ".ts", ".html", ".css", ".json", ".xml", ".sh", ".c", ".cpp", ".java", ".zip"}),
]


def category_of(name):
    ext = os.path.splitext(name)[1].lower()
    if ext == ".tar.gz":
        return "Comprimidos"
    if os.path.splitext(name)[1] and name.lower().endswith(".tar.gz"):
        return "Comprimidos"
    for label, exts in RULES:
        if ext in exts:
            return label
    if ext == ".gz":
        return "Comprimidos"
    return "Otros"


def plan(folder):
    moves = []
    if not os.path.isdir(folder):
        return moves
    for name in sorted(os.listdir(folder)):
        src = os.path.join(folder, name)
        if not os.path.isfile(src) or name.startswith("."):
            continue
        cat = category_of(name)
        dst_dir = os.path.join(folder, cat)
        moves.append({"src": src, "dst": os.path.join(dst_dir, name), "cat": cat, "name": name})
    return moves


def apply(moves):
    done = 0
    for move in moves:
        src = move["src"]
        dst = move["dst"]
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        target = dst
        counter = 1
        while os.path.exists(target):
            base, ext = os.path.splitext(dst)
            target = f"{base}_{counter}{ext}"
            counter += 1
        try:
            shutil.move(src, target)
            move["dst"] = target
            done += 1
        except OSError:
            continue
    return done
