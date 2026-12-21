"""Draws the made-up SAMPLE letters in samples/ (for testing only).

Run:  python make_samples.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from letterlens.sample_letters import SAMPLES

OUT = Path(__file__).parent / "samples"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SIZES = {"h1": 40, "h2": 26, "": 24}


def draw(lines) -> Image.Image:
    img = Image.new("RGB", (1240, 1754), "white")
    d = ImageDraw.Draw(img)
    y = 90
    for text, style in lines:
        size = SIZES[style]
        d.text((100, y), text, fill="black", font=ImageFont.truetype(BOLD if style else FONT, size))
        y += int(size * 1.6) if text else 22
    d.text((100, 1680), "SAMPLE LETTER FOR TESTING ONLY - NOT A REAL NOTICE", fill="#c00",
           font=ImageFont.truetype(BOLD, 24))
    return img


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, s in SAMPLES.items():
        img = draw(s["lines"])
        if s["file"].endswith(".pdf"):
            img.save(OUT / s["file"], "PDF", resolution=150)
        else:
            img.save(OUT / s["file"])
        print("wrote", s["file"])
