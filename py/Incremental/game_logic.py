
from dataclasses import dataclass, field
from typing import Optional

from content import content


# ==================================================
# RESOURCE MANAGEMENT
# ==================================================

class ResourceManager:

    def __init__(self):
        self.amounts = {}
        self.maximums = {}

    def register(self, resource_id, amount=0, maximum=None):
        self.amounts[resource_id] = float(amount)
        self.maximums[resource_id] = maximum

    def get(self, resource_id):
        return self.amounts.get(resource_id, 0)

    def add(self, resource_id, amount):
        if resource_id not in self.amounts:
            raise ValueError(
                f"Unknown resource: {resource_id}"
            )

        maximum = self.maximums[resource_id]

        self.amounts[resource_id] += amount

        if maximum is not None:
            self.amounts[resource_id] = min(
                self.amounts[resource_id], maximum
            )

        return self.amounts[resource_id]

    def can_afford(self, costs):
        return all(
            self.get(resource) >= amount
            for resource, amount in costs.items()
        )

    def spend(self, costs):
        if not self.can_afford(costs):
            return False

        for resource, amount in costs.items():
            self.amounts[resource] -= amount

        return True

    def get_all(self):
        return self.amounts.copy()


# ==================================================
# GENERATOR SYSTEM
# ==================================================

@dataclass
class Generator:

    name: str
    resource: str
    amount: float
    interval: float

    enabled: bool = True
    timer: float = 0.0

    cycles_completed: int = 0

    def __post_init__(self):
        if self.interval <= 0:
            raise ValueError(
                "Generator interval must be positive"
            )

    def update(self, game, delta_time):

        if not self.enabled:
            return 0

        if delta_time < 0:
            raise ValueError(
                "delta_time cannot be negative"
            )

        self.timer += delta_time

        cycles = int(self.timer // self.interval)

        if cycles <= 0:
            return 0

        self.timer -= cycles * self.interval

        produced = cycles * self.amount

        game.resources.add(
            self.resource, produced
        )

        self.cycles_completed += cycles

        return produced


def update_generators(game, delta_time):
    """
    Updates every active generator.

    Returns a dictionary of total production
    grouped by resource.
    """

    production = {}

    for generator in game.generators:

        produced = generator.update(
            game, delta_time
        )

        if produced:
            resource = generator.resource

            production[resource] = (
                production.get(resource, 0) + produced
            )

    return production


# ==================================================
# UPGRADE SYSTEM
# ==================================================

class UpgradeManager:

    def __init__(self, game):
        self.game = game
        self.purchased = set()

    def is_purchased(self, upgrade_id):
        return upgrade_id in self.purchased

    def can_purchase(self, upgrade_id):

        if not content.exists("upgrades", upgrade_id):
            return False

        if self.is_purchased(upgrade_id):
            return False

        upgrade = content.get("upgrades", upgrade_id)

        # Check prerequisites
        for requirement in upgrade.prerequisites:
            if not self.is_purchased(requirement):
                return False

        return self.game.resources.can_afford(
            upgrade.cost
        )

    def purchase(self, upgrade_id):

        if not self.can_purchase(upgrade_id):
            return False

        upgrade = content.get(
            "upgrades", upgrade_id
        )

        if not self.game.resources.spend(upgrade.cost):
            return False

        self.purchased.add(upgrade_id)

        # Apply effects
        for effect in upgrade.effects:
            self.apply_effect(effect)

        self.game.log(
            f"Upgrade purchased: {upgrade.name}"
        )

        return True

    def apply_effect(self, effect):

        effect_type = effect["type"]

        # Add a generator
        if effect_type == "add_generator":

            generator = Generator(
                name=effect["name"],
                resource=effect["resource"],
                amount=effect["amount"],
                interval=effect["interval"]
            )

            self.game.generators.append(generator)

        # Increase generator production
        elif effect_type == "generator_multiplier":

            resource = effect["resource"]
            multiplier = effect["multiplier"]

            for generator in self.game.generators:
                if generator.resource == resource:
                    generator.amount *= multiplier

        # Increase existing resource
        elif effect_type == "add_resource":

            self.game.resources.add(
                effect["resource"],
                effect["amount"]
            )

        # Unlock a location
        elif effect_type == "discover_place":

            self.game.discover_place(
                effect["place"]
            )

        # Increase production amount globally
        elif effect_type == "generator_bonus":

            resource = effect["resource"]
            bonus = effect["amount"]

            for generator in self.game.generators:
                if generator.resource == resource:
                    generator.amount += bonus


# ==================================================
# PLACE MANAGEMENT
# ==================================================

class PlaceManager:

    def __init__(self, game):
        self.game = game
        self.discovered = set()

    def discover(self, place_id):

        if not content.exists("places", place_id):
            return False

        if place_id in self.discovered:
            return False

        place = content.get("places", place_id)

        # Check upgrade prerequisites
        for requirement in place.unlock_requirements:
            if not self.game.upgrades.is_purchased(
                requirement
            ):
                return False

        self.discovered.add(place_id)

        self.game.log(
            f"New location discovered: {place.name}"
        )

        return True

    def is_discovered(self, place_id):
        return place_id in self.discovered


# ==================================================
# CENTRAL GAME STATE
# ==================================================

class GameState:

    def __init__(self):

        self.resources = ResourceManager()

        self.generators = []

        self.log_messages = []

        self.upgrades = UpgradeManager(self)
        self.places = PlaceManager(self)

        self.elapsed_time = 0

    def log(self, message):
        self.log_messages.insert(0, message)
        self.log_messages = self.log_messages[:50]

    def update(self, delta_time):

        self.elapsed_time += delta_time

        return update_generators(
            self, delta_time
        )

    def add_generator(self, generator):
        self.generators.append(generator)

    def discover_place(self, place_id):
        return self.places.discover(place_id)

    def get_resource(self, resource):
        return self.resources.get(resource)
