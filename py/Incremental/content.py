
from dataclasses import dataclass, field
from typing import Any


# --------------------------------------------------
# BASE CONTENT
# --------------------------------------------------

@dataclass
class Content:
    id: str
    name: str
    description: str


# --------------------------------------------------
# CONTENT CATEGORIES
# --------------------------------------------------

@dataclass
class Upgrade(Content):
    cost: dict[str, float] = field(default_factory=dict)
    effects: list[dict] = field(default_factory=list)
    prerequisites: list[str] = field(default_factory=list)


@dataclass
class Place(Content):
    # Places don't need a cost.
    discovered: bool = False
    location_type: str = "unknown"
    unlock_requirements: list[str] = field(default_factory=list)


@dataclass
class Resource(Content):
    starting_amount: float = 0
    maximum: float | None = None


@dataclass
class GeneratorDefinition(Content):
    resource: str = "energy"
    amount: float = 1
    interval: float = 1.0


# --------------------------------------------------
# CONTENT REGISTRY
# --------------------------------------------------

class ContentRegistry:

    def __init__(self):
        self.categories = {}

    def register_category(self, name, content_class):
        """
        Register a new category.

        Example:
        registry.register_category("buildings", Building)
        """
        self.categories[name] = {
            "class": content_class,
            "items": {}
        }

    def add(self, category, item):
        if category not in self.categories:
            raise ValueError(
                f"Unknown category: {category}"
            )

        if not isinstance(
            item, self.categories[category]["class"]
        ):
            raise TypeError(
                f"Invalid content type for {category}"
            )

        items = self.categories[category]["items"]

        if item.id in items:
            raise ValueError(
                f"Duplicate content ID: {item.id}"
            )

        items[item.id] = item

    def get(self, category, item_id):
        return self.categories[category]["items"][item_id]

    def all(self, category):
        return list(
            self.categories[category]["items"].values()
        )

    def exists(self, category, item_id):
        return (
            category in self.categories
            and item_id in self.categories[category]["items"]
        )

    def categories_list(self):
        return list(self.categories.keys())


# --------------------------------------------------
# DEFAULT REGISTRY
# --------------------------------------------------

content = ContentRegistry()

content.register_category("resources", Resource)
content.register_category("upgrades", Upgrade)
content.register_category("places", Place)
content.register_category("generators", GeneratorDefinition)


# --------------------------------------------------
# ADDING NEW CATEGORIES
# --------------------------------------------------

# Example of a completely new category:

@dataclass
class Building(Content):
    cost: dict[str, float] = field(default_factory=dict)
    production: dict[str, float] = field(default_factory=dict)
    unlocked: bool = False


content.register_category("buildings", Building)
