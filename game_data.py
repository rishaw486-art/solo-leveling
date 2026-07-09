"""Static game data: ranks, XP curve, monsters, and items."""

# Level thresholds for each hunter rank, checked from highest to lowest.
RANK_THRESHOLDS = [
    (50, "S"),
    (40, "A"),
    (30, "B"),
    (20, "C"),
    (10, "D"),
    (1, "E"),
]


def get_rank(level: int) -> str:
    for threshold, rank in RANK_THRESHOLDS:
        if level >= threshold:
            return rank
    return "E"


def xp_to_next_level(level: int) -> int:
    """XP required to go from `level` to `level + 1`."""
    return 100 + (level - 1) * 60


ITEMS = {
    "rusty_dagger":     {"name": "Rusty Dagger",     "type": "weapon", "bonus": 3,  "price": 50},
    "iron_sword":       {"name": "Iron Sword",       "type": "weapon", "bonus": 8,  "price": 150},
    "steel_greatsword": {"name": "Steel Greatsword", "type": "weapon", "bonus": 15, "price": 400},
    "enchanted_blade":  {"name": "Enchanted Blade",  "type": "weapon", "bonus": 25, "price": 900},
    "cloth_robe":       {"name": "Cloth Robe",       "type": "armor",  "bonus": 3,  "price": 50},
    "leather_armor":    {"name": "Leather Armor",    "type": "armor",  "bonus": 7,  "price": 150},
    "chainmail":        {"name": "Chainmail",        "type": "armor",  "bonus": 14, "price": 400},
    "plate_armor":      {"name": "Plate Armor",      "type": "armor",  "bonus": 22, "price": 900},
}

# min_level/max_level define which player levels this monster can appear for.
# drop is either None or (item_id, drop_chance).
MONSTERS = [
    {"name": "Slime",          "min_level": 1,  "max_level": 5,   "hp": 20,  "attack": 4,  "defense": 0,  "xp": 15,  "gold": 8,   "drop": None},
    {"name": "Giant Rat",      "min_level": 1,  "max_level": 6,   "hp": 25,  "attack": 5,  "defense": 1,  "xp": 18,  "gold": 10,  "drop": None},
    {"name": "Goblin Scout",   "min_level": 3,  "max_level": 10,  "hp": 35,  "attack": 7,  "defense": 2,  "xp": 25,  "gold": 15,  "drop": ("rusty_dagger", 0.10)},
    {"name": "Wild Boar",      "min_level": 5,  "max_level": 12,  "hp": 45,  "attack": 9,  "defense": 3,  "xp": 32,  "gold": 20,  "drop": None},
    {"name": "Orc Grunt",      "min_level": 8,  "max_level": 18,  "hp": 65,  "attack": 13, "defense": 5,  "xp": 45,  "gold": 30,  "drop": ("iron_sword", 0.08)},
    {"name": "Shadow Wolf",    "min_level": 12, "max_level": 24,  "hp": 85,  "attack": 17, "defense": 6,  "xp": 60,  "gold": 40,  "drop": ("leather_armor", 0.08)},
    {"name": "Stone Golem",    "min_level": 18, "max_level": 30,  "hp": 130, "attack": 20, "defense": 12, "xp": 90,  "gold": 60,  "drop": ("chainmail", 0.08)},
    {"name": "Dungeon Wraith", "min_level": 24, "max_level": 38,  "hp": 160, "attack": 26, "defense": 10, "xp": 120, "gold": 80,  "drop": None},
    {"name": "Fallen Knight",  "min_level": 32, "max_level": 45,  "hp": 210, "attack": 32, "defense": 18, "xp": 160, "gold": 110, "drop": ("steel_greatsword", 0.06)},
    {"name": "Abyss Serpent",  "min_level": 40, "max_level": 60,  "hp": 280, "attack": 40, "defense": 20, "xp": 220, "gold": 150, "drop": ("plate_armor", 0.06)},
    {"name": "Ancient Wyrm",   "min_level": 48, "max_level": 999, "hp": 400, "attack": 50, "defense": 25, "xp": 350, "gold": 250, "drop": ("enchanted_blade", 0.05)},
]

STARTING_STATS = {
    "level": 1,
    "xp": 0,
    "gold": 100,
    "str_stat": 5,
    "agi_stat": 5,
    "int_stat": 5,
    "vit_stat": 5,
    "stat_points": 0,
}
