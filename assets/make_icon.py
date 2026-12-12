"""Generate assets/icon.ico (shield + lens) with Pillow. Run: python assets/make_icon.py"""
from pathlib import Path

from PIL import Image, ImageDraw


def build() -> Image.Image:
    s = 256
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    shield = [(128, 12), (232, 48), (232, 130), (128, 244), (24, 130), (24, 48)]
    d.polygon(shield, fill=(15, 27, 45, 255), outline=(47, 129, 247, 255))
    d.line(shield + [shield[0]], fill=(47, 129, 247, 255), width=10, joint="curve")
    d.ellipse((78, 78, 178, 178), fill=(47, 129, 247, 255))
    d.ellipse((102, 102, 154, 154), fill=(15, 27, 45, 255))
    d.ellipse((116, 108, 130, 122), fill=(230, 237, 243, 255))
    return img


if __name__ == "__main__":
    out = Path(__file__).with_name("icon.ico")
    build().save(out, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("wrote", out)
