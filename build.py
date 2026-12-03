"""Build the Windows-Aero Linux cursor theme and install it.

Run: .venv/bin/python build.py --from "/path/to/Windows/Cursors"
Real Windows cursors are read from your own Windows copy (C:\\Windows\\Cursors); none are shipped here.
Cursors Windows has no file for (grab, zoom, copy, ...) are taken from Ubuntu's Adwaita theme with
their colours flipped, so they are white with a black outline like Aero.
"""
import argparse
import glob
import os
import shutil
import subprocess

from win2xcur.cursor import CursorFrame, CursorImage
from win2xcur.parser import open_blob
from win2xcur.writer import to_x11

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "build", "Windows-Aero")
INSTALL = os.path.expanduser("~/.local/share/icons/Windows-Aero")
ADWAITA = "/usr/share/icons/Adwaita/cursors"

# Linux cursor names for each real Windows file.
NAMES = {
    "aero_arrow": "default left_ptr arrow top_left_arrow",
    "aero_link": "pointer hand hand1 hand2 pointing_hand",
    "beam_r": "text xterm ibeam",
    "aero_busy": "wait watch",
    "aero_working": "progress left_ptr_watch half-busy",
    "aero_unavail": "not-allowed no-drop crossed_circle forbidden dnd-no-drop circle",
    "cross_r": "crosshair cross tcross cell plus",
    "aero_move": "move fleur all-scroll size_all dnd-move",
    "aero_ew": "ew-resize col-resize e-resize w-resize size_hor h_double_arrow sb_h_double_arrow left_side right_side",
    "aero_ns": "ns-resize row-resize n-resize s-resize size_ver v_double_arrow sb_v_double_arrow top_side bottom_side",
    "aero_nwse": "nwse-resize nw-resize se-resize size_fdiag top_left_corner bottom_right_corner",
    "aero_nesw": "nesw-resize ne-resize sw-resize size_bdiag top_right_corner bottom_left_corner",
    "aero_helpsel": "help question_arrow whats_this left_ptr_help",
    "aero_up": "up-arrow center_ptr",
    "aero_pen": "pencil",
}

# Adwaita cursors Windows lacks, and the names each one covers.
FLIPPED = {
    "grab": "grab openhand dnd-none",
    "grabbing": "grabbing closedhand",
    "zoom-in": "zoom-in",
    "zoom-out": "zoom-out",
    "copy": "copy dnd-copy",
    "alias": "alias dnd-link link",
    "context-menu": "context-menu",
}


def load(path):
    with open(path, "rb") as f:
        return open_blob(f.read()).frames


def flip(image):
    """Black-on-white becomes white-on-black. The drop shadow (dark, see-through) is removed, not flipped to a glow."""
    px = bytearray(image.export_pixels(channel_map="RGBA"))
    for i in range(0, len(px), 4):
        r, g, b, a = px[i:i + 4]
        if a < 250 and r + g + b < 3 * 80:
            px[i + 3] = 0
        else:
            px[i], px[i + 1], px[i + 2] = 255 - r, 255 - g, 255 - b
    image.import_pixels(channel_map="RGBA", data=px)
    # Adwaita's outline is twice Aero's (2px vs 1px at 48). Shaving a full half looked too thin,
    # so the outer half is kept at half strength: in between, and smooth.
    k = round(image.width / 48)
    if k:
        thin = image.clone()
        thin.morphology(method="erode", kernel=f"disk:{k}", channel="alpha")
        tpx = thin.export_pixels(channel_map="RGBA")
        for i in range(3, len(px), 4):
            px[i] = (px[i] + tpx[i]) // 2
        image.import_pixels(channel_map="RGBA", data=px)
    return image


# Adwaita shapes are ~75 of 96px tall, Aero's arrow 56: shrink them to sit beside it.
SHRINK = 0.8


def shrink(cursor, factor):
    """Scale the drawing down inside the same canvas, around the hotspot, so clicks land on the same spot."""
    img = cursor.image
    small = img.clone()
    small.resize(round(img.width * factor), round(img.height * factor))
    hx, hy = cursor.hotspot
    img.alpha_channel = "transparent"
    img.composite(small, round(hx - hx * factor), round(hy - hy * factor))


def narrow_serifs(frames):
    """Pull the I-beam's top and bottom bars in by 1px per 32px each side; the stem stays."""
    for frame in frames:
        for c in frame:
            img, k = c.image, max(1, c.nominal // 32)
            w, h = img.width, img.height
            px = bytearray(img.export_pixels(channel_map="RGBA"))
            mid = [x for x in range(w) if px[((c.hotspot[1]) * w + x) * 4 + 3]]
            left, right = min(mid), max(mid)  # stem edges, read at the hotspot row
            for y in range(h):
                row = px[y * w * 4:(y + 1) * w * 4]
                new = bytearray(row)
                for x in range(left):
                    new[x * 4:x * 4 + 4] = row[(x - k) * 4:(x - k) * 4 + 4] if x >= k else bytes(4)
                for x in range(right + 1, w):
                    new[x * 4:x * 4 + 4] = row[(x + k) * 4:(x + k) * 4 + 4] if x + k < w else bytes(4)
                px[y * w * 4:(y + 1) * w * 4] = new
            img.import_pixels(channel_map="RGBA", data=px)
    return frames


def write(name, frames):
    with open(os.path.join(OUT, "cursors", name), "wb") as f:
        f.write(to_x11(frames))


def link(target, names):
    for n in names.split():
        if n != target:
            os.symlink(target, os.path.join(OUT, "cursors", n))


def main():
    parser = argparse.ArgumentParser(description="Build and install the Windows-Aero cursor theme.")
    parser.add_argument("--from", dest="src", default=os.path.join(HERE, "src"),
                        help="folder with Windows' cursor files (C:\\Windows\\Cursors); default: ./src")
    src_dir = parser.parse_args().src
    missing = [n for n in NAMES if not glob.glob(os.path.join(src_dir, n + ".*"))]
    if missing:
        parser.error(f"{src_dir} is missing: {', '.join(missing)}. Point --from at C:\\Windows\\Cursors.")

    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(os.path.join(OUT, "cursors"))

    for src, names in NAMES.items():
        frames = load(glob.glob(os.path.join(src_dir, src + ".*"))[0])
        write(src, narrow_serifs(frames) if src == "beam_r" else frames)
        link(src, names)

    for name, names in FLIPPED.items():
        frames = load(os.path.join(ADWAITA, name))
        for frame in frames:
            for c in frame:
                shrink(c, SHRINK)
                flip(c.image)
        write(name, frames)
        link(name, names)

    # Windows' text cursor turned sideways.
    images = []
    for b in narrow_serifs(load(os.path.join(src_dir, "beam_r.cur")))[0]:
        img = b.image.clone()
        img.rotate(90)
        x, y = b.hotspot
        images.append(CursorImage(img, (b.image.height - 1 - y, x), b.nominal))
    write("vertical-text", [CursorFrame(images)])

    with open(os.path.join(OUT, "index.theme"), "w") as f:
        f.write("[Icon Theme]\nName=Windows Aero\nInherits=Adwaita\n")

    shutil.rmtree(INSTALL, ignore_errors=True)
    shutil.copytree(OUT, INSTALL, symlinks=True)
    gs = ["gsettings", "set", "org.gnome.desktop.interface", "cursor-theme"]
    subprocess.run(gs + ["Adwaita"], check=True)  # switch away and back so apps reload it
    subprocess.run(gs + ["Windows-Aero"], check=True)
    print("Installed", INSTALL)


if __name__ == "__main__":
    main()
