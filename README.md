# Makki Tweaks

<p align="center">
  <img src="assets/icons/hicolor/256x256/apps/makki-tweaks.png" alt="Makki Tweaks" width="128" />
</p>

<p align="center">
  Utilidades de limpieza y orden para Linux, con tema nativo de GNOME.
</p>

<p align="center">
  <a href="https://github.com/makkispacejam99/makki-tweaks">Repositorio</a> ·
  <a href="https://ko-fi.com/makkispacejam">Apoyar en Ko-fi</a>
</p>

## Qué hace

Makki Tweaks ordena tu sistema sin tocar lo delicado. Todo trabajo pesado
corre en segundo plano. La app muestra el progreso en pantalla.

- **Limpieza segura:** lista cerrada de carpetas regenerables. Nunca borra
  documentos sensibles del sistema.
- **Barrido:** capturas de pantalla, videos e imágenes a la papelera. Nunca borra sin
  que tú elijas.
- **Aplicaciones:** lista con nivel de riesgo. Seguro, Bajo, Medio o Crítico.
  Los críticos salen bloqueados para cuidar tu tranquilidad.
- **Comprimir:** baja el peso de imágenes, videos, PDF y audio sin perder calidad. Elige reemplazar o conservar ambos. Solo reemplaza si el nuevo
  archivo pesa menos.
- **Tipografías:** guarda un respaldo `.zip` de tus fuentes. Tu eliges la ruta.
- **Fotos y videos:** vista previa rápida. El video se reproduce dentro de la app.
- **Organizar:** renombra y ordena archivos por tipo.

## Capturas

<p align="center">
<img src="screenshots/1.png" alt="Makki Tweaks captura 1" width="32%" />
<img src="screenshots/2.png" alt="Makki Tweaks captura 2" width="32%" />
<img src="screenshots/3.png" alt="Makki Tweaks captura 3" width="32%" />
<img src="screenshots/4.png" alt="Makki Tweaks captura 4" width="32%" />
<img src="screenshots/5.png" alt="Makki Tweaks captura 5" width="32%" />
<img src="screenshots/6.png" alt="Makki Tweaks captura 6" width="32%" />
<img src="screenshots/7.png" alt="Makki Tweaks captura 7" width="32%" />
<img src="screenshots/8.png" alt="Makki Tweaks captura 8" width="32%" />
</p>

## Instalación

### Flatpak (un solo archivo, sin Flathub)

Descarga `makki-tweaks.flatpak` desde las releases de este repo y instala:

```bash
flatpak install --user -y ./makki-tweaks.flatpak
```

Crea el icono en el menú. Para desinstalar:

```bash
flatpak uninstall --user dev.makki.tweaks
```

Para crear ese archivo desde el código fuente:

```bash
flatpak-builder --user --install --force-clean build-dir dev.makki.tweaks.yml
flatpak-builder --repo=repo build-dir dev.makki.tweaks.yml
flatpak build-bundle repo makki-tweaks.flatpak dev.makki.tweaks
```

### Script (zip, sin Flatpak)

```bash

git clone https://github.com/makkispacejam99/makki-tweaks.git
cd makki-tweaks
./install.sh
```

No pide contraseña. Instala solo para tu usuario en
`~/.local/share/makki-tweaks`. Crea el icono en el menú y el comando
`makki-tweaks`.

## Requisitos

- Python 3
- GTK 4 y libadwaita si están (interfaz nueva). Si no, GTK 3 (interfaz clásica).
- `gio` para mandar cosas a la papelera (viene en GNOME).
- Opcionales para comprimir: `ffmpeg`, ImageMagick (`magick`) y Ghostscript (`gs`).
- La desinstalación de paquetes del sistema usa `apt` en Debian/Ubuntu.
  En otras distros, Flatpak y Snap sí funcionan si están instalados.

## Uso

1. Abre **Makki Tweaks** desde el menú de aplicaciones.
2. Elige una sección en el menú lateral.
3. Marca lo que quieres hacer con las casillas.
4. Confirma. La app muestra el progreso en un modal.

## Desarrollo

Abre la carpeta del proyecto en VSCodium.

```
makki-tweaks/
├── makki-tweaks.py          # punto de entrada
├── install.sh               # instalador simple
├── dev.makki.tweaks.yml     # manifiesto Flatpak
├── dev.makki.tweaks.desktop
├── assets/icons/            # icono de la app
└── src/
    ├── controller/          # elige GTK4 o GTK3
    ├── view4/               # interfaz GTK4/Adwaita + i18n
    ├── view/                # interfaz GTK3 clásica
    └── model/               # lógica: limpieza, barrido, apps, compresor
```

Arquitectura MVC estricta. Sin comentarios en el código. Sin datos de prueba
en producción.

## Apoyo

Hecho con ❤️ por MakkiDEV

- GitHub: https://github.com/makkispacejam99/makki-tweaks
- Ko-fi: https://ko-fi.com/makkispacejam

## Licencia

GPL-3.0-or-later. Ver el archivo `LICENSE` en este repositorio.
