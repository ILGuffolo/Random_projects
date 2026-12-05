"""SVG renderer for individual glyphs.

Usage:
    svg_text = draw_glyph(Glyph("fire"))

The initial symbol paths are clean, editable placeholders. Replace the path
commands in _draw_fire/_draw_ice/_draw_light/_draw_plant as you refine the
actual glyph artwork. The layout and SVG-writing code can remain unchanged.
"""

from pathlib import Path

from glyph import Element, Glyph, GlyphVariant


VIEWBOX_SIZE = 240
CENTER = VIEWBOX_SIZE / 2
OUTER_RADIUS = 94
INNER_BORDER_RADIUS = 82
SYMBOL_RADIUS = 66


def _line_style(glyph: Glyph) -> str:
    return (
        f'fill="none" stroke="{glyph.stroke}" '
        f'stroke-width="{glyph.stroke_width}" '
        'stroke-linecap="round" stroke-linejoin="round"'
    )


def _draw_fire(glyph: Glyph) -> str:
    """Starter flame symbol; modified form changes the centre dot to a ring."""
    style = _line_style(glyph)
    center_mark = (
        f'<circle cx="120" cy="145" r="8" {style}/>'
        if glyph.variant is GlyphVariant.MODIFIED
        else f'<circle cx="120" cy="145" r="5" fill="{glyph.stroke}"/>'
    )
    return f'''
    <g {style}>
      <path d="M120 48 C111 72 83 91 83 121 C83 151 100 174 120 181
               C145 173 160 151 157 125 C154 103 138 88 136 67
               C128 80 125 91 126 103 C111 93 111 72 120 48 Z"/>
      <path d="M120 112 C106 128 105 145 120 158 C135 145 134 128 120 112 Z"/>
    </g>
    {center_mark}
    '''


def _draw_ice(glyph: Glyph) -> str:
    """Starter ice symbol; modified form changes a kite into a triangle."""
    style = _line_style(glyph)
    if glyph.variant is GlyphVariant.MODIFIED:
        outline = '<path d="M120 53 L174 166 L66 166 Z"/>'
        inner = '<path d="M120 88 L120 166 M91 105 L149 105"/>'
    else:
        outline = '<path d="M120 48 L169 111 L120 181 L71 111 Z"/>'
        inner = (
            '<path d="M120 48 L120 181 M71 111 L169 111 '
            'M91 85 L149 137 M149 85 L91 137"/>'
        )
    return f'<g {_line_style(glyph)}>{outline}{inner}</g>'


def _draw_light(glyph: Glyph) -> str:
    """Starter light symbol; modified form reverses the diagonal stripe angle."""
    style = _line_style(glyph)
    if glyph.variant is GlyphVariant.MODIFIED:
        stripes = (
            '<path d="M76 83 L157 164 M101 65 L175 139 '
            'M65 109 L139 183"/>'
        )
    else:
        stripes = (
            '<path d="M83 164 L164 83 M65 139 L139 65 '
            'M101 183 L183 101"/>'
        )
    return f'''
    <g {style}>
      <circle cx="120" cy="120" r="25"/>
      {stripes}
    </g>
    '''


def _draw_plant(glyph: Glyph) -> str:
    """Starter sprout symbol; modified form changes the seed dot into a ring."""
    style = _line_style(glyph)

    seed = (
        f'<circle cx="120" cy="177" r="8" {style}/>'
        if glyph.variant is GlyphVariant.MODIFIED
        else f'<circle cx="120" cy="177" r="5" fill="{glyph.stroke}"/>'
    )

    return f'''
    <g {style}>
      <path d="M120 174 C117 145 120 119 120 91"/>
      <path d="M120 130 C91 130 75 110 78 87 C101 86 119 101 120 130 Z"/>
      <path d="M120 111 C121 84 140 66 164 68 C166 93 148 111 120 111 Z"/>
    </g>
    {seed}
    '''
    

def draw_glyph(glyph: Glyph) -> str:
    """Render a complete glyph as an SVG string."""

    if not isinstance(glyph, Glyph):
        raise TypeError("glyph must be a Glyph instance")

    style = _line_style(glyph)

    # Draw the outer border.
    border = (
        f'<circle cx="{CENTER}" cy="{CENTER}" '
        f'r="{OUTER_RADIUS}" {style}/>'
    )

    # Add a second border for double-border glyphs.
    if glyph.double_border:
        border += (
            f'<circle cx="{CENTER}" cy="{CENTER}" '
            f'r="{INNER_BORDER_RADIUS}" {style}/>'
        )

    # Select the appropriate symbol.
    symbol_drawers = {
        Element.FIRE: _draw_fire,
        Element.ICE: _draw_ice,
        Element.LIGHT: _draw_light,
        Element.PLANT: _draw_plant,
    }

    if glyph.element in (None, Element.NULL):
        symbol = ""  # Null glyph: empty border.
    else:
        symbol = symbol_drawers[glyph.element](glyph)

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     width="{VIEWBOX_SIZE}"
     height="{VIEWBOX_SIZE}"
     viewBox="0 0 {VIEWBOX_SIZE} {VIEWBOX_SIZE}">
    {border}
    {symbol}
</svg>
'''

    
def save_glyph(glyph: Glyph, filename: str | Path) -> Path:
    """Draw a glyph and save it as an SVG file."""

    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)

    svg = draw_glyph(glyph)
    path.write_text(svg, encoding="utf-8")

    return path
    