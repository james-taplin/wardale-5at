"""Compose labelled comparisons from real, matched Unity renders.

This tool never creates stand-in renders, alters source images, retouches colour,
or changes the project. It requires every expected render before writing sheets.
Run using the project's Python environment after the Unity captures are ready.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[1]
TITLE = "5AT 0.9.8 — visual proposal"
SUBTITLE = (
    "Matched Unity studio renders • existing UV layout retained • not yet installed"
)
SHEETS = (
    (
        "review_01_form.png",
        (("stack", "Stack-to-smokebox transition"), ("dome", "Dome-to-boiler transition")),
        "Geometry: junction form and silhouette • Materials: native Standard response",
    ),
    (
        "review_02_finish.png",
        (("heater", "Heater and service-detail finish"), ("paint_macro", "Paint and metal close-up")),
        "Finish: fine paint grain and sparse service fixings • Existing paint UV layout retained",
    ),
    (
        "review_03_overview.png",
        (("overview", "Overall silhouette and finish"),),
        "Geometry: refined stack and dome junctions • Materials: native Standard detailing",
    ),
    (
        "review_04_clay.png",
        (("clay", "Plain clay — geometry comparison"),),
        "Geometry: matched plain-clay views • Materials: neutral native Standard",
    ),
    (
        "review_05_machinery.png",
        (("machinery", "Small machinery — dedicated materials, no atlas"),),
        "Geometry: existing machinery retained; no new mechanisms • Materials: dedicated finishes, no atlas",
    ),
    (
        "review_06_dome_clay.png",
        (("dome_clay", "Dome fillet — plain clay"),),
        "Form and normals only • Paint and normal maps removed in both columns",
    ),
)

BACKGROUND = (20, 25, 33)
PANEL = (29, 35, 44)
TEXT = (235, 239, 244)
MUTED = (170, 182, 197)
BEFORE = (183, 194, 209)
PROPOSED = (157, 211, 207)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        Path("C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    )
    for path in candidates:
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    raise RuntimeError("A Unicode TrueType font is required for readable review labels.")


def fitted_font(text: str, size: int, width: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    while size >= 14:
        candidate = font(size, bold)
        if draw.textbbox((0, 0), text, font=candidate)[2] <= width:
            return candidate
        size -= 1
    raise ValueError(f"Label cannot fit the requested sheet width: {text}")


def load_sources(source_dir: Path) -> dict[tuple[str, str], Image.Image]:
    keys = [key for _, rows, _ in SHEETS for key, _ in rows]
    expected = [(phase, key, source_dir / f"{phase}_{key}.png")
                for key in keys for phase in ("before", "after")]
    missing = [str(path) for _, _, path in expected if not path.is_file()]
    if missing:
        raise FileNotFoundError(
            "Unity review captures are not ready; no sheets were written. Missing:\n"
            + "\n".join(missing)
        )

    sources = {}
    for phase, key, path in expected:
        with Image.open(path) as source:
            if source.format != "PNG":
                raise ValueError(f"Expected an actual PNG render: {path}")
            if source.width <= 0 or source.height <= 0:
                raise ValueError(f"Render has invalid dimensions: {path}")
            # Normalise the contact-sheet storage mode only; apply no colour or
            # exposure correction, cropping, sharpening, or paint-over.
            sources[(phase, key)] = source.convert("RGBA")
    for key in keys:
        before = sources[("before", key)]
        after = sources[("after", key)]
        if before.size != after.size:
            raise ValueError(f"Matched renders must have identical dimensions for {key}: "
                             f"before={before.size}, after={after.size}")
    return sources


def compose_sheet(
    rows: tuple[tuple[str, str], ...],
    footer: str,
    sources: dict[tuple[str, str], Image.Image],
    width: int,
) -> Image.Image:
    scale = width / 2200
    margin = round(34 * scale)
    gap = round(20 * scale)
    inner = width - margin * 2
    column_width = (inner - gap) // 2
    header_height = round(144 * scale)
    row_label_height = round(46 * scale)
    column_label_height = round(50 * scale)
    row_gap = round(25 * scale)
    footer_height = round(74 * scale)
    max_picture_height = round((730 if len(rows) > 1 else 1000) * scale)

    picture_heights = []
    for key, _ in rows:
        source = sources[("before", key)]
        picture_heights.append(min(max_picture_height,
                                   round(column_width * source.height / source.width)))
    row_heights = [row_label_height + column_label_height + picture_height
                   for picture_height in picture_heights]
    height = header_height + sum(row_heights) + row_gap * (len(rows) - 1) + footer_height
    canvas = Image.new("RGB", (width, height), BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    draw.text((margin, round(21 * scale)), TITLE,
              font=font(round(43 * scale), True), fill=TEXT)
    draw.text((margin, round(79 * scale)), SUBTITLE,
              font=fitted_font(SUBTITLE, round(27 * scale), inner), fill=MUTED)

    y = header_height
    for (key, label), picture_height, row_height in zip(rows, picture_heights, row_heights):
        draw.text((margin, y + round(3 * scale)), label,
                  font=font(round(29 * scale), True), fill=TEXT)
        panel_y = y + row_label_height
        for column, phase, heading, colour in (
            (0, "before", "BEFORE", BEFORE),
            (1, "after", "PROPOSED", PROPOSED),
        ):
            x = margin + column * (column_width + gap)
            draw.rectangle((x, panel_y, x + column_width - 1,
                            panel_y + column_label_height + picture_height - 1), fill=PANEL)
            draw.text((x + round(17 * scale), panel_y + round(9 * scale)), heading,
                      font=font(round(25 * scale), True), fill=colour)
            source = sources[(phase, key)]
            picture = ImageOps.contain(source, (column_width, picture_height),
                                       method=Image.Resampling.LANCZOS)
            image_x = x + (column_width - picture.width) // 2
            image_y = panel_y + column_label_height + (picture_height - picture.height) // 2
            canvas.paste(picture, (image_x, image_y), picture)
        y += row_height + row_gap

    footer_y = height - footer_height + round(21 * scale)
    draw.line((margin, footer_y - round(13 * scale), width - margin,
               footer_y - round(13 * scale)), fill=(58, 70, 84), width=1)
    draw.text((margin, footer_y), footer,
              font=fitted_font(footer, round(24 * scale), inner), fill=MUTED)
    return canvas


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=ROOT / "renders/detail098/review_v3")
    parser.add_argument("--output-dir", type=Path, help="Defaults to the input render directory.")
    parser.add_argument("--width", type=int, choices=range(1800, 2401), metavar="1800..2400", default=2200)
    args = parser.parse_args()
    source_dir = args.input_dir.resolve()
    output_dir = (args.output_dir or source_dir).resolve()

    try:
        sources = load_sources(source_dir)
        # Compose all sheets first, so absent or invalid source renders cannot
        # produce a misleading partial set of review sheets.
        completed = [(name, compose_sheet(rows, footer, sources, args.width))
                     for name, rows, footer in SHEETS]
        output_dir.mkdir(parents=True, exist_ok=True)
        for name, sheet in completed:
            destination = output_dir / name
            sheet.save(destination, format="PNG", optimize=True)
            print(f"{destination} ({sheet.width} × {sheet.height})")
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(2, f"Review composition stopped: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
