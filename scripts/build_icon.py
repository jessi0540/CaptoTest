"""Genera el icono de aplicación a partir de formas vectoriales simples."""
from pathlib import Path

from PIL import Image, ImageDraw


size = 1024
image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)
draw.rounded_rectangle((24, 24, 1000, 1000), radius=220, fill="#102642")
draw.rounded_rectangle((150, 265, 874, 760), radius=100, fill="#235bb8")
draw.rounded_rectangle((202, 317, 822, 708), radius=65, fill="#f2f5fa")
draw.ellipse((356, 355, 668, 667), fill="#102642")
draw.ellipse((416, 415, 608, 607), fill="#6ba6ff")
draw.rounded_rectangle((292, 201, 485, 304), radius=32, fill="#235bb8")
draw.line((650, 735, 704, 789, 837, 650), fill="#67e4b0", width=42, joint="curve")
target = Path(__file__).resolve().parent.parent / "assets" / "captotest.ico"
target.parent.mkdir(parents=True, exist_ok=True)
image.save(target, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                                        (128, 128), (256, 256)])
