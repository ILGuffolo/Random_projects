
import pygame


# --------------------------------------------------
# THEME
# --------------------------------------------------

COLORS = {
    "background": (12, 16, 25),
    "panel": (22, 29, 43),
    "panel_light": (31, 42, 59),
    "border": (52, 70, 91),
    "accent": (65, 190, 220),
    "accent_dark": (30, 105, 135),
    "text": (220, 230, 240),
    "muted": (125, 145, 165),
    "green": (90, 205, 140),
    "red": (220, 90, 90),
    "yellow": (225, 190, 90),
}


# --------------------------------------------------
# TEXT
# --------------------------------------------------

_fonts = {}


def get_font(size=20, bold=False):
    key = (size, bold)

    if key not in _fonts:
        _fonts[key] = pygame.font.SysFont(
            "consolas", size, bold=bold
        )

    return _fonts[key]


def draw_text(surface, text, x, y, size=20,
              color=None, bold=False):

    color = color or COLORS["text"]

    image = get_font(size, bold).render(
        str(text), True, color
    )

    surface.blit(image, (x, y))
    return image.get_rect(topleft=(x, y))


# --------------------------------------------------
# PANEL
# --------------------------------------------------

class Panel:

    def __init__(self, rect, title=None):
        self.rect = pygame.Rect(rect)
        self.title = title

    def draw(self, surface):

        pygame.draw.rect(
            surface, COLORS["panel"], self.rect,
            border_radius=8
        )

        pygame.draw.rect(
            surface, COLORS["border"], self.rect,
            width=1, border_radius=8
        )

        if self.title:
            draw_text(
                surface, self.title,
                self.rect.x + 15,
                self.rect.y + 12,
                18, COLORS["accent"], True
            )


# --------------------------------------------------
# BUTTON
# --------------------------------------------------

class Button:

    def __init__(self, text, callback=None,
                 width=160, height=42):

        self.text = text
        self.callback = callback

        self.width = width
        self.height = height

        self.rect = pygame.Rect(
            0, 0, width, height
        )

        self.enabled = True
        self.hovered = False

    def set_position(self, x, y):
        self.rect.topleft = (x, y)

    def handle_event(self, event):

        if not self.enabled:
            return

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.rect.collidepoint(event.pos):
                if self.callback:
                    self.callback()

    def draw(self, surface):

        self.hovered = self.rect.collidepoint(
            pygame.mouse.get_pos()
        )

        if not self.enabled:
            color = COLORS["panel_light"]
        elif self.hovered:
            color = COLORS["accent_dark"]
        else:
            color = COLORS["panel_light"]

        pygame.draw.rect(
            surface, color, self.rect,
            border_radius=6
        )

        pygame.draw.rect(
            surface, COLORS["border"], self.rect,
            width=1, border_radius=6
        )

        text_color = (
            COLORS["muted"] if not self.enabled
            else COLORS["text"]
        )

        image = get_font(16).render(
            self.text, True, text_color
        )

        text_rect = image.get_rect(
            center=self.rect.center
        )

        surface.blit(image, text_rect)


# --------------------------------------------------
# SCROLLABLE AREA
# --------------------------------------------------

class ScrollArea:

    def __init__(self, rect, content_height):
        self.rect = pygame.Rect(rect)
        self.content_height = content_height
        self.scroll = 0
        self.max_scroll = max(
            0, content_height - self.rect.height
        )

    def handle_event(self, event):

        if event.type == pygame.MOUSEWHEEL:
            if self.rect.collidepoint(
                pygame.mouse.get_pos()
            ):
                self.scroll -= event.y * 35
                self.scroll = max(
                    0,
                    min(self.scroll, self.max_scroll)
                )

    def begin(self, surface):
        surface.set_clip(self.rect)

    def end(self, surface):
        surface.set_clip(None)

    def content_y(self, y):
        return self.rect.y + y - self.scroll

    def update_height(self, height):
        self.content_height = height
        self.max_scroll = max(
            0, height - self.rect.height
        )
        self.scroll = min(
            self.scroll, self.max_scroll
        )


# --------------------------------------------------
# SCREEN MANAGER
# --------------------------------------------------

class ScreenManager:

    def __init__(self):
        self.screens = {}
        self.current = None

    def register(self, name, draw_function,
                 event_function=None):

        self.screens[name] = {
            "draw": draw_function,
            "event": event_function
        }

        if self.current is None:
            self.current = name

    def switch(self, name):

        if name in self.screens:
            self.current = name

    def draw(self, surface):
        if self.current:
            self.screens[self.current]["draw"](surface)

    def handle_event(self, event):
        if not self.current:
            return

        handler = self.screens[self.current]["event"]

        if handler:
            handler(event)
