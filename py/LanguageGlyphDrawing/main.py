"""Basic smoke test: generate example SVGs and an HTML preview."""

from html import escape
from pathlib import Path

from drawer import save_glyph
from glyph import Element, Glyph, GlyphVariant


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"


def main() -> None:
    examples = [
        Glyph(Element.FIRE),
        Glyph(Element.ICE),
        Glyph(Element.LIGHT),
        Glyph(Element.PLANT),
        Glyph(Element.NULL),
        Glyph(Element.FIRE, variant=GlyphVariant.MODIFIED),
        Glyph(Element.ICE, variant=GlyphVariant.MODIFIED),
        Glyph(Element.LIGHT, variant=GlyphVariant.MODIFIED),
        Glyph(Element.PLANT, variant=GlyphVariant.MODIFIED),
        Glyph(Element.PLANT, double_border=True),
    ]

    preview_cards = []
    for index, glyph in enumerate(examples, start=1):
        suffix = "double" if glyph.double_border else glyph.variant.value
        filename = f"{index:02d}_{glyph.element.value}_{suffix}.svg"
        saved_path = save_glyph(glyph, OUTPUT_DIR / filename)
        print(f"Created: {saved_path.relative_to(BASE_DIR)}")

        label = f"{glyph.element.value.title()} — {suffix}"
        preview_cards.append(
            "<figure>"
            f'<img src="{escape(filename)}" alt="{escape(label)}">'
            f"<figcaption>{escape(label)}</figcaption>"
            "</figure>"
        )

    html = f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Glyph drawing test</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #222; }}
    main {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 1rem; }}
    figure {{ margin: 0; padding: 1rem; border: 1px solid #ddd; border-radius: 12px; text-align: center; }}
    img {{ width: 100%; max-width: 220px; height: auto; }}
    figcaption {{ margin-top: .5rem; }}
    p {{ color: #555; max-width: 70ch; }}
  </style>
</head>
<body>
  <h1>Glyph drawing test</h1>
  <p>These are provisional geometric starter designs, not verified canonical
  Owl House glyph artwork. Edit the drawing functions in drawer.py to refine them.</p>
  <main>{''.join(preview_cards)}</main>
</body>
</html>
'''
    preview_path = OUTPUT_DIR / "index.html"
    preview_path.write_text(html, encoding="utf-8")

    print(f"\nDone. Open this file in your browser:\n{preview_path}")


if __name__ == "__main__":
    main()
