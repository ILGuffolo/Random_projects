
import pygame
import sys

from UI import (
    COLORS,
    Button,
    Panel,
    ScrollArea,
    ScreenManager,
    draw_text,
)

from game_logic import GameState, Generator
from content import content

from game_content import (
    register_content,
    UPGRADE_LEVELS,
    BOOT_MESSAGES,
    AWAKENING_MESSAGES,
    UPGRADE_UNLOCK_MESSAGES,
)


# ==========================================================
# INITIALIZATION
# ==========================================================

pygame.init()

WIDTH = 1100
HEIGHT = 760

screen = pygame.display.set_mode(
    (WIDTH, HEIGHT),
    pygame.RESIZABLE
)

pygame.display.set_caption(
    "AWAKENING // Autonomous Probe"
)

clock = pygame.time.Clock()

register_content()


# ==========================================================
# GAME STATE
# ==========================================================

game = GameState()

for resource in content.all("resources"):
    game.resources.register(
        resource.id,
        resource.starting_amount,
        resource.maximum
    )


# ==========================================================
# PROGRESSION STATE
# ==========================================================

manual_clicks = 0
lifetime_compute = 0

upgrades_unlocked = False

upgrade_levels = {
    upgrade_id: 0
    for upgrade_id in UPGRADE_LEVELS
}

log_messages = []

# Manual production base amount
manual_base = 1

# Production multiplier
production_multiplier = 1.0


# ==========================================================
# EVENT LOG
# ==========================================================

def log(message):

    log_messages.append(message)

    if len(log_messages) > 100:
        log_messages.pop(0)


# ==========================================================
# PRODUCTION
# ==========================================================

def get_manual_production():

    return (
        manual_base
        * production_multiplier
    )


def get_automatic_production():

    total = 0

    for generator in game.generators:

        if generator.enabled:
            total += (
                generator.amount
                / generator.interval
            )

    return total * production_multiplier


def generate_compute(amount):

    global lifetime_compute

    game.resources.add("compute", amount)

    lifetime_compute += amount

    check_progression()


def manual_generate():

    global manual_clicks

    manual_clicks += 1

    amount = get_manual_production()

    generate_compute(amount)

    # Story messages
    if manual_clicks in BOOT_MESSAGES:
        log(BOOT_MESSAGES[manual_clicks])

    if manual_clicks == 10:

        for message in AWAKENING_MESSAGES:
            log(message)


# ==========================================================
# PROGRESSION
# ==========================================================

def check_progression():

    global upgrades_unlocked

    if (
        not upgrades_unlocked
        and lifetime_compute >= 25
    ):

        upgrades_unlocked = True

        for message in UPGRADE_UNLOCK_MESSAGES:
            log(message)

        screens.switch("upgrades")


# ==========================================================
# UPGRADE EFFECTS
# ==========================================================

def apply_upgrade_effect(upgrade_id):

    global manual_base
    global production_multiplier

    level = upgrade_levels[upgrade_id]

    if upgrade_id == "processing":

        manual_base += 1

    elif upgrade_id == "auxiliary":

        game.add_generator(
            Generator(
                name="Auxiliary Processor",
                resource="compute",
                amount=1,
                interval=5,
            )
        )

    elif upgrade_id == "parallel":

        production_multiplier *= 1.5

    elif upgrade_id == "clock":

        # Improve the production rate of all
        # existing generators.
        for generator in game.generators:
            generator.interval = max(
                0.25,
                generator.interval / 1.25
            )


# ==========================================================
# UPGRADE PURCHASING
# ==========================================================

def can_buy(upgrade_id):

    config = UPGRADE_LEVELS[upgrade_id]

    level = upgrade_levels[upgrade_id]

    if level >= config["max_level"]:
        return False

    cost = config["costs"][level]

    return (
        game.resources.get("compute") >= cost
    )


def buy_upgrade(upgrade_id):

    if not can_buy(upgrade_id):
        return False

    config = UPGRADE_LEVELS[upgrade_id]

    level = upgrade_levels[upgrade_id]

    cost = config["costs"][level]

    if not game.resources.spend({
        "compute": cost
    }):
        return False

    upgrade_levels[upgrade_id] += 1

    apply_upgrade_effect(upgrade_id)

    new_level = upgrade_levels[upgrade_id]

    log(
        f"{upgrade_id.replace('_', ' ').title()} "
        f"upgraded to level {new_level}."
    )

    if new_level == 1:
        log(config["first_message"])
    else:
        log(config["next_message"])

    return True


# ==========================================================
# AUTOMATION
# ==========================================================

def update_game(dt):

    # GameState updates all generators.
    # Generator output is already applied to
    # the resource manager.
    game.update(dt)

    # Track automatically generated Compute.
    # This initial prototype counts generator
    # production toward lifetime production.
    #
    # The resource delta is measured externally
    # to keep the generic engine independent.
    #
    # See the update loop below.


# ==========================================================
# UI COMPONENTS
# ==========================================================

screens = ScreenManager()

navigation = {}

upgrade_buttons = {}

scroll_area = ScrollArea(
    (285, 170, 780, 450),
    700
)


# ==========================================================
# SHARED HEADER
# ==========================================================

def draw_header(surface):

    width, height = surface.get_size()

    pygame.draw.rect(
        surface,
        COLORS["panel"],
        (0, 0, width, 80)
    )

    draw_text(
        surface,
        "A W A K E N I N G",
        25, 12, 26,
        COLORS["accent"],
        True
    )

    draw_text(
        surface,
        "AUTONOMOUS PROBE // INITIALIZATION",
        28, 48, 12,
        COLORS["muted"]
    )

    draw_text(
        surface,
        "COMPUTE",
        width - 190, 12, 12,
        COLORS["muted"]
    )

    draw_text(
        surface,
        f"{game.resources.get('compute'):.1f}",
        width - 190, 32, 24,
        COLORS["green"],
        True
    )


# ==========================================================
# EVENT LOG
# ==========================================================

def draw_event_log(surface):

    width, height = surface.get_size()

    rect = pygame.Rect(
        25,
        height - 155,
        width - 50,
        130
    )

    Panel(rect, "SYSTEM LOG").draw(surface)

    visible = log_messages[-4:]

    for i, message in enumerate(visible):

        draw_text(
            surface,
            "> " + message,
            rect.x + 15,
            rect.y + 40 + i * 21,
            13,
            COLORS["muted"]
        )


# ==========================================================
# MAIN SCREEN
# ==========================================================

def draw_main(surface):

    width, height = surface.get_size()

    draw_text(
        surface,
        "SYSTEM INITIALIZATION",
        285, 120, 25,
        COLORS["text"],
        True
    )

    draw_text(
        surface,
        "Unknown environment detected.",
        285, 155, 14,
        COLORS["muted"]
    )

    # Main production button
    generate_button.set_position(
        width // 2 - 140,
        300
    )

    generate_button.draw(surface)

    draw_text(
        surface,
        f"+{get_manual_production():.1f} COMPUTE",
        width // 2 - 70,
        360,
        15,
        COLORS["green"]
    )

    if upgrades_unlocked:

        navigation["upgrades"].set_position(
            width - 210, 100
        )

        navigation["upgrades"].draw(surface)

    draw_event_log(surface)


# ==========================================================
# UPGRADE SCREEN
# ==========================================================

def draw_upgrades(surface):

    width, height = surface.get_size()

    draw_text(
        surface,
        "UPGRADE DATABASE",
        285, 110, 25,
        COLORS["text"],
        True
    )

    draw_text(
        surface,
        "Recovered modules and installation protocols.",
        285, 145, 14,
        COLORS["muted"]
    )

    navigation["main"].set_position(
        width - 190, 100
    )

    navigation["main"].draw(surface)

    scroll_area.rect = pygame.Rect(
        280, 175, width - 310, height - 355
    )

    scroll_area.update_height(
        len(UPGRADE_LEVELS) * 120
    )

    scroll_area.begin(surface)

    for i, (upgrade_id, config) in enumerate(
        UPGRADE_LEVELS.items()
    ):

        level = upgrade_levels[upgrade_id]

        y = scroll_area.content_y(
            i * 120
        )

        rect = pygame.Rect(
            290, y,
            width - 340, 105
        )

        Panel(rect).draw(surface)

        definition = content.get(
            "upgrades", upgrade_id
        )

        draw_text(
            surface,
            definition.name,
            rect.x + 15,
            rect.y + 10,
            17,
            COLORS["accent"],
            True
        )

        draw_text(
            surface,
            definition.description,
            rect.x + 15,
            rect.y + 36,
            12,
            COLORS["muted"]
        )

        draw_text(
            surface,
            f"LEVEL {level}/{config['max_level']}",
            rect.x + 15,
            rect.y + 70,
            12,
            COLORS["yellow"]
        )

        if level < config["max_level"]:

            cost = config["costs"][level]

            label = f"INSTALL - {cost} COMPUTE"

            affordable = (
                game.resources.get("compute") >= cost
            )

        else:

            label = "MAX LEVEL"
            affordable = False

        button = upgrade_buttons[upgrade_id]

        button.text = label
        button.enabled = affordable

        button.set_position(
            rect.right - 225,
            rect.y + 35
        )

        button.draw(surface)

    scroll_area.end(surface)

    draw_event_log(surface)


# ==========================================================
# REGISTER SCREENS
# ==========================================================

generate_button = Button(
    "GENERATE COMPUTE",
    manual_generate,
    280, 55
)

screens.register("main", draw_main)
screens.register("upgrades", draw_upgrades)

for upgrade_id in UPGRADE_LEVELS:

    upgrade_buttons[upgrade_id] = Button(
        "INSTALL",
        lambda u=upgrade_id: buy_upgrade(u),
        205, 42
    )

navigation["main"] = Button(
    "BACK",
    lambda: screens.switch("main"),
    160, 42
)

navigation["upgrades"] = Button(
    "UPGRADES",
    lambda: screens.switch("upgrades"),
    180, 42
)


# ==========================================================
# INPUT HANDLING
# ==========================================================

def handle_event(event):

    if event.type == pygame.MOUSEBUTTONDOWN:

        # Main screen
        if screens.current == "main":

            generate_button.handle_event(event)

            if upgrades_unlocked:
                navigation["upgrades"].handle_event(event)

        # Upgrade screen
        elif screens.current == "upgrades":

            navigation["main"].handle_event(event)

            for button in upgrade_buttons.values():
                button.handle_event(event)

            if event.button == 4:
                scroll_area.scroll = max(
                    0, scroll_area.scroll - 40
                )

            elif event.button == 5:
                scroll_area.scroll = min(
                    scroll_area.max_scroll,
                    scroll_area.scroll + 40
                )


# ==========================================================
# MAIN LOOP
# ==========================================================

running = True

while running:

    dt = min(clock.tick(60) / 1000, 0.25)

    # Track Compute before and after automation.
    previous_compute = game.resources.get("compute")

    update_game(dt)

    current_compute = game.resources.get("compute")

    automatic_gain = current_compute - previous_compute

    if automatic_gain > 0:

        # Count automatic production toward lifetime.
        # Spending is not counted as production.
        lifetime_compute += automatic_gain

        check_progression()

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.VIDEORESIZE:

            screen = pygame.display.set_mode(
                event.size,
                pygame.RESIZABLE
            )

        else:
            handle_event(event)

    # Rendering
    screen.fill(COLORS["background"])

    draw_header(screen)

    screens.draw(screen)

    pygame.display.flip()


pygame.quit()
sys.exit()
