"""Comparación visual no destructiva de capturas."""
from pathlib import Path

from PIL import Image, ImageChops


def compare_images(first: Path, second: Path) -> tuple[Image.Image, int, int]:
    with Image.open(first) as source:
        before = source.convert("RGBA")
    with Image.open(second) as source:
        after = source.convert("RGBA")
    if before.size != after.size:
        raise ValueError("Las imágenes deben tener las mismas dimensiones para compararlas.")

    channels = ImageChops.difference(before, after).split()
    difference = channels[0]
    for channel in channels[1:]:
        difference = ImageChops.lighter(difference, channel)
    mask = difference.point(lambda value: 255 if value else 0)
    changed = mask.histogram()[255]
    overlay = Image.new("RGBA", after.size, (255, 0, 0, 0))
    overlay.putalpha(mask.point(lambda value: 140 if value else 0))
    return Image.alpha_composite(after, overlay), changed, after.width * after.height
