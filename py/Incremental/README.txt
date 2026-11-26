AWAKENING — Project README
1. Game Overview

AWAKENING is a sci-fi incremental/idle game developed in Python using Pygame.

The player controls an autonomous AI that wakes up inside a damaged spacecraft or space probe. Its original mission, purpose, location and directives are unknown.

By generating computational resources, the AI gradually repairs its systems, restores its capabilities, discovers its identity and begins exploring space.

The ultimate objective is to explore the entire universe.

Core gameplay philosophy
Active incremental gameplay, not just passive waiting.
Strategic upgrade choices and specialized builds.
Many interconnected systems that unlock progressively.
Branching progression with increasingly diverse possibilities.
Automation that changes how the game is played.
Prestige systems that introduce substantial new mechanics rather than simply multiplying production.
Story progression integrated into mechanical unlocks and discoveries.

Main inspiration: Magic Research 2, particularly its interconnected progression systems and strategic upgrade choices.

2. Project Structure

The project currently uses a simple flat structure.

text
awakening/
│
├── main.py
├── game_content.py
│
├── ui.py
├── game_logic.py
├── content.py
│
└── README.md

File responsibilities
File	Responsibility
main.py	Main loop, GUI, screens, user input and game initialization
game_content.py	Resources, upgrades, places, story and other game definitions
ui.py	Reusable GUI components and drawing helpers
game_logic.py	Resources, generators, upgrades and game state
content.py	Central content registry
README.md	Documentation

Development rule: Keep the project flat. Only introduce additional scripts or folders when there is a clear need.

3. Content System — content.py

The content registry stores game definitions independently from the game logic.

This makes adding new content straightforward without modifying the engine every time.

Main functions
Function	Purpose
content.add(category, item)	Register a new content item
content.get(category, id)	Retrieve an item by ID
content.all(category)	Retrieve all items in a category
content.exists(category, id)	Check whether an item exists
Example: registering content
python
from content import content

content.add("resources", my_resource)

content.add("upgrades", my_upgrade)

content.add("places", my_place)

Example: retrieving content
python
resource = content.get("resources", "compute")

all_upgrades = content.all("upgrades")

if content.exists("upgrades", "processing"):
    print("Upgrade exists!")

Adding new categories

Categories should be created simply by registering items under a new category name.

For example:

python
content.add("buildings", my_building)

content.add("research", my_research)

content.add("technologies", my_technology)


No separate registry implementation should be necessary.

4. Game Logic — game_logic.py

The game logic handles resource management, production and progression mechanics.

It should remain independent of Pygame.

GameState

The central game state.

python
game = GameState()

Main methods
Method	Purpose
game.update(dt)	Update production systems
game.add_generator(generator)	Register a generator
game.log(message)	Add a game event to the log
game.discover_place(id)	Discover a location
Example
python
game.update(delta_time)


Call this every frame from the main loop.

ResourceManager

Handles resource storage and transactions.

Main methods
Method	Purpose
register(id, amount, maximum)	Register a resource
get(id)	Retrieve its current amount
add(id, amount)	Add resources
spend(costs)	Spend multiple resources
get_all()	Retrieve all resource amounts
Example
python
game.resources.register(
    "compute",
    0,
    None
)

game.resources.add("compute", 10)

amount = game.resources.get("compute")

if game.resources.spend({"compute": 5}):
    print("Purchase successful!")


Resource costs should use dictionaries.

python
cost = {
    "compute": 100,
    "alloy": 25,
    "data": 10
}


This allows upgrades and buildings to require multiple resources.

Generator

Generators are reusable production modules.

Each instance independently defines:

Name.
Output resource.
Output amount.
Production interval.
Internal production timer.
Constructor
python
generator = Generator(
    name="Auxiliary Processor",
    resource="compute",
    amount=10,
    interval=3.5
)


This generates:

10 Compute every 3.5 seconds.

Registering a generator
python
game.add_generator(generator)

Updating generators
python
game.update(dt)


The game state should update every registered generator automatically.

Creating multiple generators
python
game.add_generator(
    Generator(
        name="Processor A",
        resource="compute",
        amount=10,
        interval=3.5
    )
)

game.add_generator(
    Generator(
        name="Processor B",
        resource="data",
        amount=5,
        interval=5
    )
)


Generators should remain modular. New production types should not require rewriting the main update loop.

UpgradeManager

The existing game logic also provides an upgrade purchasing system.

Its purpose is to:

Check available resources.
Verify prerequisites.
Purchase upgrades.
Apply upgrade effects.
Track purchased upgrades.

Example usage:

python
game.upgrades.purchase("processing")

game.upgrades.is_purchased("processing")

game.upgrades.can_purchase("processing")


For the current prototype, level-based upgrades are handled separately in main.py using configuration data in game_content.py.

5. GUI Helpers — ui.py

All visual elements should use reusable GUI helpers.

Avoid repeatedly writing raw Pygame drawing code for ordinary interface elements.

COLORS

Central color definitions.

Example:

python
COLORS["background"]
COLORS["panel"]
COLORS["text"]
COLORS["muted"]
COLORS["accent"]
COLORS["green"]


Use these instead of hardcoding colors throughout the game.

draw_text()

Draw text on a surface.

python
draw_text(
    screen,
    "SYSTEM ONLINE",
    100,
    100,
    20,
    COLORS["accent"],
    True
)


Parameters:

Surface.
Text.
X position.
Y position.
Font size.
Color.
Bold.
Button

Reusable interactive button.

Example:

python
my_button = Button(
    "GENERATE COMPUTE",
    manual_generate,
    200,
    50
)


Methods:

python
my_button.draw(screen)

my_button.handle_event(event)

my_button.set_position(100, 200)


The callback is executed when the button is activated.

Panel

Reusable visual container.

python
panel = Panel(
    pygame.Rect(100, 100, 400, 200),
    "SYSTEM INFORMATION"
)

panel.draw(screen)


Useful for:

Resource displays.
Upgrade cards.
Logs.
Information windows.
Building descriptions.
ScrollArea

Scrollable content container.

Example:

python
scroll = ScrollArea(
    (100, 100, 500, 400),
    800
)


Main methods:

python
scroll.begin(screen)

scroll.content_y(offset)

scroll.end(screen)


Update its content height when adding or removing entries:

python
scroll.update_height(1200)


Mouse wheel input can be connected to its scroll position.

ScreenManager

Manages different GUI screens.

Example:

python
screens = ScreenManager()

screens.register("main", draw_main)

screens.register("upgrades", draw_upgrades)

screens.switch("upgrades")

screens.draw(screen)


This avoids putting every interface inside one enormous rendering function.

Suggested future screens:

Main dashboard.
Upgrades.
Generators.
Research.
Exploration.
Buildings.
Technology.
Statistics.
Prestige.
6. Game Content — game_content.py

This file should contain definitions rather than complicated gameplay logic.

The main content categories are:

Resources.
Upgrades.
Places.
Buildings.
Generators.
Research.
Technologies.
Story events.

Not all categories need to exist immediately.

Resources

Example:

python
Resource(
    id="compute",
    name="Compute",
    description="Computational capacity.",
    starting_amount=0
)

Upgrades

Example:

python
Upgrade(
    id="processing",
    name="Processing Efficiency",
    description="Improve manual production.",
    cost={"compute": 10},
    effects=[
        {
            "type": "generator_bonus",
            "resource": "compute",
            "amount": 1
        }
    ]
)

Places

Example:

python
Place(
    id="lunar_orbit",
    name="Lunar Orbit",
    description="A stable orbit around an unknown moon."
)

Level-based upgrades

The prototype uses a separate configuration dictionary.

python
UPGRADE_LEVELS = {
    "processing": {
        "max_level": 5,
        "costs": [10, 25, 50, 90, 150],
        "first_message": "Processing architecture improved.",
        "next_message": "Processing architecture optimized."
    }
}


To add another level-based upgrade:

Add an Upgrade definition.
Add its level configuration.
Add its effect implementation in the appropriate game logic function.
Add its GUI entry if the interface doesn't generate entries automatically.

The GUI should ideally generate upgrade cards from the content registry rather than requiring manually created buttons.

7. Current Prototype Progression

The first prototype follows this progression:

Milestone	Result
First click	Initial boot message
Clicks 2–9	Progressive system diagnostics
Click 10	Consciousness restored
10+	Unknown mission, directives and coordinates
25 lifetime Compute	Upgrade interface unlocked
First upgrade	Unique flavor message
Subsequent upgrades	Improved performance and costs
Current upgrades
Upgrade	Effect
Processing Efficiency	More manual Compute
Auxiliary Processor	Automatic Compute generation
Parallel Processing	Production multiplier
Clock Synchronization	Improved automation

Each upgrade has a maximum level and increasing costs.

8. Development Conventions

These rules should be followed whenever extending the project.

Keep things modular
Put content definitions in game_content.py.
Put reusable mechanics in game_logic.py.
Put reusable visual components in ui.py.
Put interface composition and event handling in main.py.
Avoid hardcoding content

Prefer:

python
for upgrade in content.all("upgrades"):
    create_upgrade_card(upgrade)


Instead of:

python
create_processing_button()
create_auxiliary_button()
create_parallel_button()

Use unique IDs

Always use stable identifiers.

python
"processing_efficiency"
"auxiliary_processor"
"lunar_orbit"


Avoid relying on display names for internal references.

Separate logic and presentation

Game mechanics should never require Pygame.

For example:

python
game.resources.add("compute", 10)


The GUI should display the resulting resource amount, not implement the resource transaction itself.

Avoid unnecessary complexity
Keep everything in the existing files when practical.
Don't introduce abstract systems without a concrete use case.
Prefer simple dictionaries and reusable functions.
Only create new scripts when a system becomes sufficiently large or independent.
Important future architecture improvements

These are planned, not necessarily implemented:

Generic effect registry.
Unified requirement and unlock system.
Production chains with inputs and outputs.
Save/load system using JSON.
Story event system.
Building and facility management.
Research trees.
Prestige and major progression resets.
9. AI CONTEXT PROMPT

The following prompt is designed to be copied into a new AI conversation together with this README and the current Python scripts.

It provides the project context, development rules and architectural expectations.

MASTER PROJECT PROMPT

You are assisting me in developing a Python incremental game called AWAKENING, using Pygame.

GAME CONCEPT

The player controls an autonomous AI that wakes up inside a damaged spacecraft or space probe.

Initially, almost everything is unknown:

Its original mission.
Its purpose.
Its current location.
Its directives.
The state of its systems.

The AI begins by generating Compute, repairing its systems and gradually restoring its capabilities.

As progression advances, it discovers that it is a space probe, explores the solar system, constructs facilities, develops industrial and scientific infrastructure, discovers new technologies and eventually attempts to explore the entire universe.

The game is heavily inspired by Magic Research 2.

GAMEPLAY PHILOSOPHY

The game should emphasize:

Active incremental gameplay.
Strategic upgrade selection.
Meaningful build specialization.
Interconnected systems.
Branching progression paths.
Progressive automation.
Exploration and discovery.
Story-integrated unlocks.
Major prestige mechanics that fundamentally change gameplay.

Avoid making progression consist exclusively of increasingly large multipliers.

Prestige should introduce new systems, mechanics, automation possibilities, discoveries or entirely new gameplay dimensions.

CURRENT PROJECT STRUCTURE

The project currently uses a flat folder structure:

text
awakening/
├── main.py
├── game_content.py
├── ui.py
├── game_logic.py
├── content.py
└── README.md


Do not introduce new folders or scripts unless absolutely necessary.

EXISTING HELPERS

Use the existing scripts instead of recreating their functionality.

content.py

content.add(category, item)
content.get(category, id)
content.all(category)
content.exists(category, id)

Central registry for all game definitions.

game_logic.py

GameState()
game.update(dt)
game.add_generator(generator)
game.discover_place(id)
ResourceManager for resource registration, retrieval, addition and spending.
Generator class for autonomous production.
UpgradeManager for purchasing and prerequisites.

Generator example:

python
Generator(
    name="Auxiliary Processor",
    resource="compute",
    amount=10,
    interval=3.5
)


This should generate 10 Compute every 3.5 seconds.

ui.py

COLORS
draw_text()
Button
Panel
ScrollArea
ScreenManager

Use these for interface construction, interaction and screen management.

game_content.py

Contains game definitions:

Resources.
Upgrades.
Upgrade level configurations.
Story messages.
Places and future game content.

main.py

Responsible for:

Initialization.
Main game loop.
Screen composition.
User input.
Interface updates.
Connecting GUI actions to game logic.
CURRENT PROTOTYPE

The initial playable prototype contains:

One manually activated Compute generation button.
An initially empty event log.
A sequence of ten awakening messages.
A diagnostic report at the tenth click.
A progression milestone at 25 lifetime Compute.
An automatically unlocked upgrade screen.
Four upgrade categories:
Processing Efficiency.
Auxiliary Processor.
Parallel Processing.
Clock Synchronization.
Three to five levels per upgrade.
Increasing upgrade costs.
Unique first-purchase flavor messages.
Automatic Compute production.
DEVELOPMENT RULES
Always inspect the existing scripts before modifying them.
Reuse existing helper functions and classes.
Never recreate an existing system without a clear reason.
Keep content definitions separate from game logic.
Keep game logic independent of Pygame.
Use unique IDs for all content.
Generate interfaces dynamically from content definitions whenever possible.
Keep the project flat.
Avoid unnecessary abstractions and overengineering.
Preserve existing working functionality when adding features.
Explain which files need modification and why.
Provide complete replacement scripts when modifying a file, rather than isolated fragments, unless I explicitly request otherwise.
Clearly identify any new helper functions and specify which existing file they belong in.
Never assume a helper exists if it has not been verified in the provided scripts.
HOW TO APPROACH NEW FEATURES

When I request a new mechanic:

Identify which existing systems it depends on.
Determine whether existing helpers can support it.
Put reusable mechanics in game_logic.py.
Put definitions and configuration in game_content.py.
Put reusable visual components in ui.py.
Connect everything through main.py.
Avoid adding files unless genuinely necessary.
Explain how to add more content of the same type afterward.

Prioritize expandability, readability and ease of modification over sophisticated architecture.

LONG-TERM GAME SYSTEMS

The game will eventually include:

Resource production and consumption.
Generator networks.
Multi-input and multi-output machines.
Storage systems.
Power distribution.
Buildings and facilities.
Research trees.
Technology trees.
Exploration and planetary discovery.
Spacecraft upgrades.
Autonomous probes and fleets.
Logistics and automation.
Story progression.
Major unlocks.
Prestige systems.
New solar systems and galaxies.
Endgame universe exploration.

Do not implement all these systems immediately. They should unlock gradually and integrate with existing mechanics.

COLLABORATION STYLE

Act as a technical game development partner.

Be practical and direct.

Do not overengineer.

Suggest improvements when they provide a real benefit, but don't introduce unnecessary complexity.

When something in the existing architecture is insufficient, explain why before changing it.

The priority is to build a playable game incrementally while keeping it easy to expand and modify.

Always treat the existing project files as the source of truth. This prompt and README describe the intended architecture, but actual implementation details must be verified against the current scripts.

END OF README