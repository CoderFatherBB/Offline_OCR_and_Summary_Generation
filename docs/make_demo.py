"""Create a synthetic PNG for the OCR walkthrough; no real data or images."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    image = Image.new("RGB", (1180, 640), "#ffffff")
    draw = ImageDraw.Draw(image)
    title = ImageFont.load_default(size=44)
    body = ImageFont.load_default(size=28)
    draw.text((80, 65), "Library Reading Room", fill="#182338", font=title)
    draw.line((80, 135, 1100, 135), fill="#9aabd0", width=3)
    lines = [
        "Synthetic demo notice",
        "",
        "The library will open a quiet reading room on Monday.",
        "It will be open from 9 a.m. to 5 p.m. on weekdays.",
        "Visitors can reserve a desk at the front counter.",
        "",
        "The room will close on Friday afternoon for maintenance.",
    ]
    for index, line in enumerate(lines):
        draw.text((80, 175 + index * 51), line, fill="#182338", font=body)
    image.save(Path(__file__).with_name("demo-notice.png"), optimize=True)


if __name__ == "__main__":
    main()
