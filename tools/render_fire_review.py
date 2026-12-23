"""Assemble actual Unity captures into a labelled animation; no synthetic model imagery."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageStat

root = Path(__file__).resolve().parents[1]
folder = root / "renders/cp20_fire_window"
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 20)
frames = []
levels = {"weak": [], "hot": []}
for frame in range(16):
    canvas = Image.new("RGB", (840, 472), (23, 26, 31))
    draw = ImageDraw.Draw(canvas)
    for col, state in enumerate(("weak", "hot")):
        source = Image.open(folder / f"{state}_frame_{frame:02d}.png").convert("RGB")
        levels[state].append(ImageStat.Stat(source.crop((740, 440, 860, 560)).convert("L")).mean[0])
        tile = source.crop((380, 80, 1220, 920)).resize((420, 420), Image.Resampling.LANCZOS)
        canvas.paste(tile, (col * 420, 44))
        draw.text((col * 420 + 22, 10), "Low fuel / air" if state == "weak" else "Hot combustion", font=font, fill="white")
    frames.append(canvas)
frames[0].save(folder / "fire_window_comparison.gif", save_all=True, append_images=frames[1:], duration=80, loop=0, optimize=False)
frames[0].save(folder / "fire_window_comparison.png")
for state, values in levels.items():
    print(f"{state}: captured luminance {min(values):.2f}..{max(values):.2f}; fractional variation {(max(values)-min(values))/(sum(values)/len(values)):.3f}")
