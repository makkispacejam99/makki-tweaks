import glob
import os
import shutil
import subprocess

DIRS = [
    "/usr/share/applications",
    "/usr/local/share/applications",
    os.path.expanduser("~/.local/share/applications"),
    "/var/lib/flatpak/exports/share/applications",
]
CORE_PACKAGES = {
    "systemd", "udev", "dbus", "glibc", "libc6", "bash", "coreutils",
    "linux-image", "linux-headers", "gnome-shell", "mutter", "gdm",
    "network-manager", "sudo", "apt", "dpkg", "python3", "mesa",
    "gnome-session", "gnome-settings-daemon",
}
CORE_PREFIXES = ("libglib", "gstreamer", "mesa-", "linux-image", "linux-headers")
RISK_ORDER = {"Seguro": 0, "Bajo": 1, "Medio": 2, "Crítico": 3}
RISK_META = {
    "Seguro": (0, "Solo tu lanzador va a la papelera."),
    "Bajo": (1, "Lo desinstala el sistema de paquetes, sin tocar el resto."),
    "Medio": (2, "Se desinstala con tu contraseña. Revisa el nombre del paquete."),
    "Crítico": (3, "Es del sistema. Borrarlo puede romper el escritorio."),
}


def read_desktop(path):
    data = {}
    try:
        with open(path, encoding="utf-8", errors="ignore") as handle:
            in_entry = False
            for raw in handle:
                line = raw.strip()
                if line.startswith("["):
                    in_entry = line == "[Desktop Entry]"
                    continue
                if in_entry and "=" in line:
                    key, value = line.split("=", 1)
                    data[key.strip()] = value.strip()
    except OSError:
        return data
    return data


def deb_package_for(path):
    try:
        result = subprocess.run(["dpkg", "-S", path], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    if result.returncode != 0:
        return ""
    first = result.stdout.splitlines()[0] if result.stdout.splitlines() else ""
    return first.split(":")[0].strip()


def deb_map(paths):
    mapping = {}
    if not paths:
        return mapping
    try:
        result = subprocess.run(["dpkg-query", "-S"] + paths, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return mapping
    for line in result.stdout.splitlines():
        if ": " not in line:
            continue
        package, path = line.split(": ", 1)
        mapping[os.path.basename(path.strip())] = package.strip()
    return mapping


def flatpak_ids():
    if not shutil.which("flatpak"):
        return set()
    try:
        result = subprocess.run(["flatpak", "list", "--app", "--columns=application"], capture_output=True, text=True, timeout=8)
    except (OSError, subprocess.TimeoutExpired):
        return set()
    if result.returncode != 0:
        return set()
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}


def snap_names():
    if not shutil.which("snap"):
        return set()
    try:
        result = subprocess.run(["snap", "list"], capture_output=True, text=True, timeout=8)
    except (OSError, subprocess.TimeoutExpired):
        return set()
    if result.returncode != 0:
        return set()
    names = set()
    for line in result.stdout.splitlines()[1:]:
        parts = line.split()
        if parts:
            names.add(parts[0])
    return names


def uninstall_cmd(app):
    source = app.get("source", "")
    app_id = app.get("id", "")
    if source == "Flatpak":
        return ["flatpak", "uninstall", "-y", app_id]
    if source == "Snap":
        return ["pkexec", "snap", "remove", app_id]
    if source == "Usuario":
        return ["gio", "trash", app.get("path", "")]
    package = app.get("package", "")
    if package:
        return ["pkexec", "apt-get", "remove", "-y", package]
    return None


def risk_of(app):
    source = app.get("source", "")
    package = (app.get("package") or "").lower()
    if source == "Usuario":
        label = "Seguro"
    elif source in ("Flatpak", "Snap"):
        label = "Bajo"
    elif package in CORE_PACKAGES or package.startswith(CORE_PREFIXES):
        label = "Crítico"
    elif package:
        label = "Medio"
    else:
        label = "Medio"
    level, hint = RISK_META[label]
    return {"level": level, "label": label, "hint": hint}


def list_apps():
    flats = flatpak_ids()
    snaps = snap_names()
    found = []
    seen = set()
    for folder in DIRS:
        for path in sorted(glob.glob(os.path.join(folder, "*.desktop"))):
            data = read_desktop(path)
            if data.get("Type") != "Application":
                continue
            if data.get("NoDisplay", "").lower() == "true":
                continue
            app_id = os.path.basename(path)[: -len(".desktop")]
            if app_id in seen:
                continue
            seen.add(app_id)
            found.append((path, data, app_id))
    system_paths = [path for path, _data, _app_id in found if not path.startswith(os.path.expanduser("~")) and "/flatpak/" not in path]
    packages = deb_map(system_paths)
    apps = []
    for path, data, app_id in found:
            name = data.get("Name", app_id)
            icon = data.get("Icon", "")
            if app_id in flats or "/flatpak/" in path:
                source = "Flatpak"
            elif app_id in snaps:
                source = "Snap"
            elif path.startswith(os.path.expanduser("~")):
                source = "Usuario"
            else:
                source = "Sistema"
            package = packages.get(app_id + ".desktop", "") if source == "Sistema" else ""
            app = {
                "id": app_id,
                "name": name,
                "icon": icon,
                "source": source,
                "path": path,
                "package": package,
                "exec": data.get("Exec", ""),
            }
            app["risk"] = risk_of(app)
            apps.append(app)
    rank = RISK_ORDER
    apps.sort(key=lambda app: (rank.get(app["risk"]["label"], 2), app["name"].lower()))
    return apps
