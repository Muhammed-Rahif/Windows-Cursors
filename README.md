# Windows Aero cursors for Linux

The real Windows 10/11 cursors on Linux (GNOME, Ubuntu), plus the ones Windows never had:
grab, grabbing, zoom in/out, copy, alias and context menu, drawn in the same white-with-black-outline style.

![preview](docs/preview.png)

## How it works

This repository ships **no Microsoft files**. `build.py` reads the cursors from **your own Windows copy**,
converts them to Linux cursors, adds the missing ones and installs the theme.

| Cursor | Comes from |
| --- | --- |
| arrow, link, text, busy, working, help, unavailable, crosshair, move, resize, up, pen | Your Windows (`C:\Windows\Cursors`) |
| grab, grabbing, zoom-in, zoom-out, copy, alias, context-menu | Your system's Adwaita theme, colours flipped, outline thinned and resized to match |
| vertical-text | The Windows text cursor, turned sideways |

Every cursor comes in sizes from 32 to 128 px, so it stays sharp at any cursor size.

## Install

You need the Windows cursor folder. Either:

- **Dual boot:** mount the Windows drive (open it in Files), then use
  `/media/$USER/<drive>/Windows/Cursors` or `/run/media/$USER/<drive>/Windows/Cursors`.
- **Another Windows PC:** copy `C:\Windows\Cursors` to a USB stick.

Then:

```bash
git clone https://github.com/Muhammed-Rahif/Windows-Cursors.git
cd Windows-Cursors
python3 -m venv .venv
.venv/bin/pip install win2xcur
.venv/bin/python build.py --from "/path/to/Windows/Cursors"
```

It installs to `~/.local/share/icons/Windows-Aero` and turns the theme on. Log out and back in if an app
still shows the old cursor.

Requirements: Python 3, ImageMagick (`sudo apt install libmagickwand-dev` if `pip install` complains), and the
Adwaita cursor theme (installed by default on Ubuntu and GNOME).

### Change the size

```bash
gsettings set org.gnome.desktop.interface cursor-size 36
```

### Uninstall

```bash
gsettings reset org.gnome.desktop.interface cursor-theme
rm -rf ~/.local/share/icons/Windows-Aero
```

## Credits and licence

- Code: [MIT](LICENSE).
- Windows cursors: © Microsoft. Not included here; you build from your own licensed copy.
- Extra cursors: from the [Adwaita](https://gitlab.gnome.org/GNOME/adwaita-icon-theme) theme by the GNOME
  Project (CC BY-SA 3.0), recoloured. Read from your system, not shipped here.
- Conversion: [win2xcur](https://github.com/quantum5/win2xcur).
