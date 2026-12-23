"""Arrange actual Unity captures; no retouching or generated imagery."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1] / "renders" / "buffers098"
canvas = Image.new("RGB", (1600, 1200), "#242b33")
draw = ImageDraw.Draw(canvas)
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 28)
small = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 23)
draw.text((24, 12), "5AT 0.9.8 | CCL template buffers", font=font, fill="white")
draw.text((24, 52), "Extended", font=small, fill="#d4dee8")
draw.text((824, 52), "Compressed 20 cm", font=small, fill="#d4dee8")
for row, car in enumerate(("loco", "tender")):
    y = 88 + row * 540
    for col, pose in enumerate(("extended", "compressed")):
        image = Image.open(root / f"after_{car}_{pose}.png").convert("RGB")
        image = image.resize((800, 500), Image.Resampling.LANCZOS)
        canvas.paste(image, (col * 800, y))
    draw.text((24, y + 501), "Locomotive front" if car == "loco" else "Tender rear", font=small, fill="white")
draw.text((24, 1170), "Unity authoring poses. Native motion tested separately; in-game shunting remains to test.", font=small, fill="#d4dee8")
canvas.save(root / "buffer_review.png")
print(root / "buffer_review.png")
