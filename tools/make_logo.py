"""Draw the neutral placeholder logo used by the reports (fictional brand)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TEAL = (51, 113, 128, 255)


def font(size):
    for name in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc",
                 "C:/Windows/Fonts/arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def main():
    img = Image.new("RGBA", (2400, 1199), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((170, 330, 710, 870), radius=120, fill=TEAL)          # badge
    d.rounded_rectangle((395, 430, 485, 770), radius=30, fill="white")         # cross
    d.rounded_rectangle((270, 555, 610, 645), radius=30, fill="white")
    d.text((800, 600), "medora", font=font(400), fill=TEAL, anchor="lm")
    for target in ROOT.rglob("medora_logo*.png"):
        img.save(target)
        print("written", target.relative_to(ROOT))


if __name__ == "__main__":
    main()
