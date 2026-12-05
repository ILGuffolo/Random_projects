"""Data model for an individual glyph.

The symbol artwork in drawer.py is deliberately a set of editable starter
shapes. It is not claimed to be an exact reproduction of the show designs.
"""

from dataclasses import dataclass
from enum import Enum
import re


class Element(str, Enum):
    FIRE = "fire"
    ICE = "ice"
    LIGHT = "light"
    PLANT = "plant"
    NULL = "null"


class GlyphVariant(str, Enum):
    STANDARD = "standard"
    MODIFIED = "modified"


_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


@dataclass(frozen=True)
class Glyph:
    """One drawable glyph symbol.

    Args:
        element: One of fire, ice, light, plant, or null.
        variant: Standard or modified symbol form.
        double_border: Draw a second circular border around the glyph.
        size: Width and height of the generated SVG, in pixels.
        stroke: Six-digit hex color used for the outlines.
        stroke_width: Width of the SVG lines, in pixels.

    A Glyph intentionally does not store its circuit position or secondary
    meaning. Those belong to a future GlyphPlacement/Circuit model.
    """

    element: Element | str
    variant: GlyphVariant | str = GlyphVariant.STANDARD
    double_border: bool = False
    size: int = 240
    stroke: str = "#E9E9E9"
    stroke_width: float = 5.0

    def __post_init__(self) -> None:
        # Accept either enum values or convenient strings such as "fire".
        try:
            normalized_element = (
                self.element
                if isinstance(self.element, Element)
                else Element(str(self.element).lower())
            )
        except ValueError as exc:
            valid = ", ".join(item.value for item in Element)
            raise ValueError(f"Unknown element {self.element!r}. Choose: {valid}.") from exc

        try:
            normalized_variant = (
                self.variant
                if isinstance(self.variant, GlyphVariant)
                else GlyphVariant(str(self.variant).lower())
            )
        except ValueError as exc:
            valid = ", ".join(item.value for item in GlyphVariant)
            raise ValueError(
                f"Unknown glyph variant {self.variant!r}. Choose: {valid}."
            ) from exc

        if not isinstance(self.size, int) or self.size < 100:
            raise ValueError("size must be an integer of at least 100 pixels.")
        if not isinstance(self.double_border, bool):
            raise TypeError("double_border must be True or False.")
        if not _HEX_COLOR_RE.fullmatch(self.stroke):
            raise ValueError("stroke must be a six-digit hex color, e.g. '#171717'.")
        if self.stroke_width <= 0:
            raise ValueError("stroke_width must be greater than zero.")

        object.__setattr__(self, "element", normalized_element)
        object.__setattr__(self, "variant", normalized_variant)

    @property
    def is_null(self) -> bool:
        """True when this is the empty/Null glyph."""
        return self.element is Element.NULL
