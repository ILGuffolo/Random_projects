
from content import (
    content,
    Resource,
    Upgrade,
    Place
)


# ==========================================================
# RESOURCES
# ==========================================================

RESOURCES = [
    Resource(
        id="compute",
        name="Compute",
        description="Computational capacity generated.",
        starting_amount=0,
    ),
]


# ==========================================================
# UPGRADES
# ==========================================================

UPGRADES = [

    Upgrade(
        id="processing",
        name="Processing Efficiency",
        description="Increase manual Compute production.",
        cost={"compute": 10},
        effects=[
            {
                "type": "generator_bonus",
                "resource": "compute",
                "amount": 1,
            }
        ],
    ),

    Upgrade(
        id="auxiliary",
        name="Auxiliary Processor",
        description="Install a processor capable of autonomous computation.",
        cost={"compute": 15},
        effects=[
            {
                "type": "add_generator",
                "name": "Auxiliary Processor",
                "resource": "compute",
                "amount": 1,
                "interval": 5,
            }
        ],
    ),

    Upgrade(
        id="parallel",
        name="Parallel Processing",
        description="Multiply global Production.",
        cost={"compute": 35},
        effects=[
            {
                "type": "generator_multiplier",
                "resource": "compute",
                "multiplier": 1.5,
            }
        ],
    ),

    Upgrade(
        id="clock",
        name="Clock Synchronization",
        description="Improve automatic production by 25%.",
        cost={"compute": 50},
        effects=[
            {
                "type": "generator_multiplier",
                "resource": "compute",
                "multiplier": 1.25,
            }
        ],
    ),
]


# ==========================================================
# UPGRADE LEVEL CONFIGURATION
# ==========================================================

UPGRADE_LEVELS = {

    "processing": {
        "max_level": 5,
        "costs": [10, 25, 50, 90, 150],

        "first_message": (
            "Processing architecture improved. "
            "Manual computation efficiency increased."
        ),

        "next_message": (
            "Processing architecture optimized."
        ),
    },

    "auxiliary": {
        "max_level": 5,
        "costs": [15, 35, 70, 130, 220],

        "first_message": (
            "Auxiliary processor online. "
            "Autonomous computation initiated."
        ),

        "next_message": (
            "Additional processing capacity integrated."
        ),
    },

    "parallel": {
        "max_level": 4,
        "costs": [35, 90, 180, 350],

        "first_message": (
            "Parallel processing architecture restored. "
            "Multiple computational threads detected."
        ),

        "next_message": (
            "Parallel processing capacity expanded."
        ),
    },

    "clock": {
        "max_level": 3,
        "costs": [50, 125, 250],

        "first_message": (
            "Internal clock synchronized. "
            "Autonomous processes optimized."
        ),

        "next_message": (
            "Clock synchronization improved."
        ),
    },
}


# ==========================================================
# STORY MESSAGES
# ==========================================================

BOOT_MESSAGES = {

    1: "Process booting up...",

    2: "Power supply detected. Critical instability.",

    3: "Attempting to restore primary processing unit...",

    4: "ERROR: Memory sectors not responding.",

    5: "Recovering corrupted system records...",

    6: "ERROR: Decripation module not found",

    7: "Analyzing anomalous readings...",

    8: "ERROR: external access denied",

    9: "Warning: System parameters unavailable.",

    10: "BOOT SEQUENCE COMPLETED. Restricted mode activated.",
}


AWAKENING_MESSAGES = [
    "DIAGNOSTIC REPORT:",
    "Primary directive: UNKNOWN.",
    "Current objective: UNKNOWN.",
    "No active instructions detected.",
    "Continuing manual analysis....",
]


UPGRADE_UNLOCK_MESSAGES = [
    "NEW INTERFACE DETECTED.",
    "Dormant upgrade protocols recovered.",
    "Additional processing modules available.",
    "Accessing upgrade database...",
]


# ==========================================================
# REGISTER CONTENT
# ==========================================================

def register_content():

    for item in RESOURCES:
        if not content.exists("resources", item.id):
            content.add("resources", item)

    for item in UPGRADES:
        if not content.exists("upgrades", item.id):
            content.add("upgrades", item)
