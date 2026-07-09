"""Combat and progression calculations."""
import random

from game_data import MONSTERS, ITEMS, xp_to_next_level


def calc_max_hp(vit_stat: int) -> int:
    return 50 + vit_stat * 5


def calc_attack(str_stat: int, weapon_id: str | None) -> int:
    bonus = ITEMS[weapon_id]["bonus"] if weapon_id else 0
    return 5 + str_stat * 2 + bonus


def calc_defense(vit_stat: int, armor_id: str | None) -> int:
    bonus = ITEMS[armor_id]["bonus"] if armor_id else 0
    return vit_stat + bonus


def crit_chance(int_stat: int) -> float:
    return min(0.05 + int_stat * 0.01, 0.5)


def dodge_chance(agi_stat: int) -> float:
    return min(0.03 + agi_stat * 0.01, 0.4)


def pick_monster(player_level: int) -> dict:
    candidates = [m for m in MONSTERS if m["min_level"] <= player_level <= m["max_level"]]
    if not candidates:
        candidates = sorted(MONSTERS, key=lambda m: abs(m["min_level"] - player_level))[:1]
    return dict(random.choice(candidates))


def resolve_round(player: dict, monster: dict, monster_hp: int, player_hp: int) -> dict:
    """Resolve one combat round: player attacks, monster counters if still alive."""
    result = {"crit": False, "dodge": False, "player_dmg": 0, "monster_dmg": 0}

    atk = calc_attack(player["str_stat"], player["weapon"])
    dmg_to_monster = max(1, atk - monster["defense"])
    if random.random() < crit_chance(player["int_stat"]):
        dmg_to_monster = int(dmg_to_monster * 1.5)
        result["crit"] = True
    monster_hp = max(0, monster_hp - dmg_to_monster)
    result["player_dmg"] = dmg_to_monster
    result["monster_hp"] = monster_hp

    if monster_hp > 0:
        defense = calc_defense(player["vit_stat"], player["armor"])
        if random.random() < dodge_chance(player["agi_stat"]):
            result["dodge"] = True
        else:
            dmg_to_player = max(1, monster["attack"] - defense)
            player_hp = max(0, player_hp - dmg_to_player)
            result["monster_dmg"] = dmg_to_player
    result["player_hp"] = player_hp

    return result


def apply_level_ups(player: dict) -> tuple[dict, int]:
    """Apply any level-ups earned from current XP. Returns (updated_player, levels_gained)."""
    level = player["level"]
    xp = player["xp"]
    stat_points = player["stat_points"]
    levels_gained = 0

    needed = xp_to_next_level(level)
    while xp >= needed:
        xp -= needed
        level += 1
        stat_points += 3
        levels_gained += 1
        needed = xp_to_next_level(level)

    updated = dict(player)
    updated.update(level=level, xp=xp, stat_points=stat_points)
    return updated, levels_gained
