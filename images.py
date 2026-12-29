"""Draw the placeholder artwork as small PNGs, using only zlib and struct."""
import struct
import zlib
from pathlib import Path


def rect(x0, y0, x1, y1, colour):
    return lambda x, y: colour if x0 <= x < x1 and y0 <= y < y1 else None


def oval(cx, cy, rx, ry, colour):
    return lambda x, y: colour if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1 else None


def ring(cx, cy, outer, inner, colour):
    return lambda x, y: colour if inner ** 2 <= (x - cx) ** 2 + (y - cy) ** 2 <= outer ** 2 else None


def vase(cx, base, s, colour=(63, 94, 110)):
    return [oval(cx, base - 30 * s, 26 * s, 30 * s, colour),
            rect(cx - 9 * s, base - 82 * s, cx + 9 * s, base - 50 * s, colour),
            rect(cx - 13 * s, base - 86 * s, cx + 13 * s, base - 80 * s, colour)]


def mug(cx, base, s, colour=(47, 74, 60)):
    return [ring(cx + 22 * s, base - 24 * s, 15 * s, 8 * s, colour),
            rect(cx - 24 * s, base - 46 * s, cx + 22 * s, base, colour)]


def candle(cx, base, s, colour=(174, 108, 80)):
    return [rect(cx - 20 * s, base - 46 * s, cx + 20 * s, base, colour),
            rect(cx - 1.5 * s, base - 56 * s, cx + 1.5 * s, base - 46 * s, (60, 50, 40)),
            oval(cx, base - 66 * s, 6 * s, 11 * s, (226, 160, 62))]


def png(path, width, height, background, shapes):
    """Render shapes in order (later ones on top) at 2x for sharp screens."""
    rows = bytearray()
    for y in range(height):
        row = [background] * width
        for shape in shapes:
            for x in range(width):
                colour = shape(x, y)
                if colour:
                    row[x] = colour
        rows.append(0)
        for pixel in row:
            rows.extend(pixel)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b""))


def write_images(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, draw in (("vase", vase), ("mug", mug), ("candle", candle)):
        png(folder / f"{name}.png", 312, 312, (232, 226, 215),
            [oval(156, 252, 100, 12, (214, 206, 192)), *draw(156, 250, 2.2)])
    for name, background, shelf in (("hero-news", (222, 214, 199), (176, 152, 122)),
                                    ("hero-welcome", (190, 204, 190), (139, 112, 86))):
        png(folder / f"{name}.png", 1200, 520, background,
            [oval(930, 150, 90, 90, (240, 232, 214)), rect(0, 420, 1200, 448, shelf),
             *vase(350, 420, 3.6), *mug(610, 420, 3.4), *candle(840, 420, 3.4)])
