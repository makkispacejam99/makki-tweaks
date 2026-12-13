#!/bin/bash
set -e
DEST="$HOME/.local/share/makki-tweaks"
APP="$HOME/.local/share/applications"
BIN="$HOME/.local/bin"
mkdir -p "$DEST" "$APP" "$BIN"
cp -a src "$DEST/"
cp makki-tweaks.py "$DEST/"
chmod +x "$DEST/makki-tweaks.py"
rm -f "$BIN/makki-tweaks"
cp "$DEST/makki-tweaks.py" "$BIN/makki-tweaks"
chmod +x "$BIN/makki-tweaks"
sed "s|Exec=.*|Exec=$BIN/makki-tweaks|" makki-tweaks.desktop > "$APP/dev.makki.tweaks.desktop"
update-desktop-database "$APP" 2>/dev/null || true
ICON_SRC="$PWD/assets/icons/hicolor"
ICON_DEST="$HOME/.local/share/icons/hicolor"
mkdir -p "$ICON_DEST/256x256/apps" "$ICON_DEST/48x48/apps"
cp "$ICON_SRC/256x256/apps/makki-tweaks.png" "$ICON_DEST/256x256/apps/"
cp "$ICON_SRC/48x48/apps/makki-tweaks.png" "$ICON_DEST/48x48/apps/"
gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
echo "Instalado en $DEST"
echo "Icono en el menu: Makki Tweaks"
echo "Comando: makki-tweaks"
