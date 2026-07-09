"""Ascendant — a solo dungeon-crawler RPG bot for Telegram."""
import logging
import random

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

from config import BOT_TOKEN
import database as db
from game_data import ITEMS, get_rank, xp_to_next_level
from game_logic import (
    calc_max_hp, calc_attack, calc_defense,
    pick_monster, resolve_round, apply_level_ups,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# user_id -> {"monster": dict, "monster_hp": int, "player_hp": int, "player_max_hp": int}
active_battles: dict[int, dict] = {}

NO_KEYBOARD = InlineKeyboardMarkup([])


def hp_bar(current: int, maximum: int, length: int = 10) -> str:
    current = max(0, current)
    filled = int(length * current / maximum) if maximum else 0
    return "█" * filled + "░" * (length - filled) + f"  {current}/{maximum}"


def battle_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("⚔️ Attack", callback_data="battle_attack"),
        InlineKeyboardButton("🏃 Flee", callback_data="battle_flee"),
    ]])


def allocate_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("STR +1", callback_data="alloc_str_stat"),
         InlineKeyboardButton("AGI +1", callback_data="alloc_agi_stat")],
        [InlineKeyboardButton("INT +1", callback_data="alloc_int_stat"),
         InlineKeyboardButton("VIT +1", callback_data="alloc_vit_stat")],
    ])


# ---------- Commands ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    player = db.get_player(user.id)
    if player is None:
        db.create_player(user.id, user.first_name)
        await update.message.reply_text(
            "You were an ordinary person until the Gates opened and monsters began "
            "pouring into the world. But you awoke with something rare — the power "
            "to grow stronger with every battle.\n\n"
            f"Welcome, Hunter {user.first_name}. Your journey starts now.\n\n"
            "Use /hunt to enter a dungeon, /profile to check your stats, "
            "and /help to see everything you can do."
        )
    else:
        await update.message.reply_text(
            f"Welcome back, Hunter {user.first_name}. Use /hunt to keep growing stronger."
        )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Commands:\n"
        "/hunt — enter a dungeon and fight a monster\n"
        "/profile — view your stats and progress\n"
        "/inventory — view and equip your items\n"
        "/shop — buy weapons and armor\n"
        "/allocate — spend stat points\n"
        "/leaderboard — see the top Hunters"
    )


async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    player = db.get_player(user.id)
    if not player:
        await update.message.reply_text("You haven't awakened yet. Send /start first.")
        return

    max_hp = calc_max_hp(player["vit_stat"])
    atk = calc_attack(player["str_stat"], player["weapon"])
    df = calc_defense(player["vit_stat"], player["armor"])
    needed = xp_to_next_level(player["level"])
    weapon_name = ITEMS[player["weapon"]]["name"] if player["weapon"] else "None"
    armor_name = ITEMS[player["armor"]]["name"] if player["armor"] else "None"

    text = (
        f"🗡️ {player['username']} — Rank {get_rank(player['level'])}, Level {player['level']}\n"
        f"XP: {player['xp']}/{needed}\n"
        f"Gold: {player['gold']}\n\n"
        f"STR {player['str_stat']} · AGI {player['agi_stat']} · "
        f"INT {player['int_stat']} · VIT {player['vit_stat']}\n"
        f"Unspent stat points: {player['stat_points']}\n\n"
        f"Max HP: {max_hp}  ·  Attack: {atk}  ·  Defense: {df}\n"
        f"Weapon: {weapon_name}\n"
        f"Armor: {armor_name}"
    )
    await update.message.reply_text(text)


async def hunt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    player = db.get_player(user.id)
    if not player:
        await update.message.reply_text("You haven't awakened yet. Send /start first.")
        return

    if user.id in active_battles:
        battle = active_battles[user.id]
        await update.message.reply_text(
            f"You're still fighting a {battle['monster']['name']}! Finish that battle first.",
            reply_markup=battle_keyboard(),
        )
        return

    monster = pick_monster(player["level"])
    max_hp = calc_max_hp(player["vit_stat"])
    active_battles[user.id] = {
        "monster": monster,
        "monster_hp": monster["hp"],
        "player_hp": max_hp,
        "player_max_hp": max_hp,
    }

    text = (
        f"A wild {monster['name']} blocks your path!\n\n"
        f"{monster['name']}: {hp_bar(monster['hp'], monster['hp'])}\n"
        f"You: {hp_bar(max_hp, max_hp)}"
    )
    await update.message.reply_text(text, reply_markup=battle_keyboard())


# ---------- Battle callback ----------

async def battle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    await query.answer()

    battle = active_battles.get(user.id)
    if not battle:
        await query.edit_message_text("No active battle. Use /hunt to start one.", reply_markup=NO_KEYBOARD)
        return

    if query.data == "battle_flee":
        del active_battles[user.id]
        await query.edit_message_text(
            f"You fled from the {battle['monster']['name']} and returned to safety.",
            reply_markup=NO_KEYBOARD,
        )
        return

    player = db.get_player(user.id)
    outcome = resolve_round(player, battle["monster"], battle["monster_hp"], battle["player_hp"])
    battle["monster_hp"] = outcome["monster_hp"]
    battle["player_hp"] = outcome["player_hp"]

    lines = []
    if outcome["crit"]:
        lines.append(f"💥 Critical hit! You deal {outcome['player_dmg']} damage.")
    else:
        lines.append(f"You deal {outcome['player_dmg']} damage.")

    if outcome["monster_hp"] <= 0:
        del active_battles[user.id]
        xp_gain = battle["monster"]["xp"]
        gold_gain = battle["monster"]["gold"]
        db.update_player(user.id, xp=player["xp"] + xp_gain, gold=player["gold"] + gold_gain)

        updated, levels_gained = apply_level_ups(db.get_player(user.id))
        if levels_gained:
            db.update_player(
                user.id, level=updated["level"], xp=updated["xp"], stat_points=updated["stat_points"]
            )

        drop_text = ""
        drop = battle["monster"]["drop"]
        if drop:
            item_id, chance = drop
            if random.random() < chance:
                db.add_item(user.id, item_id)
                drop_text = f"\n🎁 The {battle['monster']['name']} dropped a {ITEMS[item_id]['name']}!"

        lines.append(f"\nYou defeated the {battle['monster']['name']}!")
        lines.append(f"+{xp_gain} XP, +{gold_gain} gold{drop_text}")
        if levels_gained:
            lines.append(
                f"\n🎉 Level up! You're now level {updated['level']} "
                f"(Rank {get_rank(updated['level'])}). "
                f"+{levels_gained * 3} stat points to spend — try /allocate."
            )
        await query.edit_message_text("\n".join(lines), reply_markup=NO_KEYBOARD)
        return

    if outcome["dodge"]:
        lines.append("You dodged the counterattack!")
    else:
        lines.append(f"The {battle['monster']['name']} hits you for {outcome['monster_dmg']} damage.")

    if outcome["player_hp"] <= 0:
        del active_battles[user.id]
        penalty = max(0, int(player["gold"] * 0.1))
        db.update_player(user.id, gold=player["gold"] - penalty)
        lines.append(f"\nYou were defeated and dragged back to safety. You lost {penalty} gold.")
        await query.edit_message_text("\n".join(lines), reply_markup=NO_KEYBOARD)
        return

    lines.append(
        f"\n{battle['monster']['name']}: {hp_bar(battle['monster_hp'], battle['monster']['hp'])}\n"
        f"You: {hp_bar(battle['player_hp'], battle['player_max_hp'])}"
    )
    await query.edit_message_text("\n".join(lines), reply_markup=battle_keyboard())


# ---------- Shop ----------

async def shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    buttons = [
        [InlineKeyboardButton(f"{item['name']} ({item['type']}) — {item['price']}g",
                               callback_data=f"shop_buy_{item_id}")]
        for item_id, item in ITEMS.items()
    ]
    await update.message.reply_text("The Blacksmith's wares:", reply_markup=InlineKeyboardMarkup(buttons))


async def shop_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    await query.answer()

    item_id = query.data.removeprefix("shop_buy_")
    item = ITEMS.get(item_id)
    player = db.get_player(user.id)

    if not item or not player:
        await query.edit_message_text("Item not found.")
        return
    if player["gold"] < item["price"]:
        await query.edit_message_text(
            f"You need {item['price']} gold for {item['name']} — you have {player['gold']}."
        )
        return

    owned = {row["item_id"] for row in db.get_inventory(user.id)}
    if item_id in owned:
        await query.edit_message_text(f"You already own {item['name']}.")
        return

    db.update_player(user.id, gold=player["gold"] - item["price"])
    db.add_item(user.id, item_id)
    await query.edit_message_text(
        f"You bought {item['name']} for {item['price']} gold. Equip it from /inventory."
    )


# ---------- Inventory ----------

async def inventory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    items = db.get_inventory(user.id)
    if not items:
        await update.message.reply_text("Your inventory is empty. Visit /shop or defeat monsters for loot.")
        return

    lines = ["Your inventory:"]
    buttons = []
    for entry in items:
        item = ITEMS[entry["item_id"]]
        lines.append(f"• {item['name']} ({item['type']}, +{item['bonus']})")
        buttons.append([InlineKeyboardButton(f"Equip {item['name']}", callback_data=f"equip_{entry['item_id']}")])

    await update.message.reply_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(buttons))


async def equip_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    await query.answer()

    item_id = query.data.removeprefix("equip_")
    item = ITEMS.get(item_id)
    if not item:
        return

    slot = "weapon" if item["type"] == "weapon" else "armor"
    db.update_player(user.id, **{slot: item_id})
    await query.edit_message_text(f"Equipped {item['name']}.")


# ---------- Stat allocation ----------

async def allocate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    player = db.get_player(user.id)
    if not player or player["stat_points"] <= 0:
        await update.message.reply_text("No stat points to spend. Go hunt more monsters!")
        return

    await update.message.reply_text(
        f"You have {player['stat_points']} stat points to spend. Choose one:",
        reply_markup=allocate_keyboard(),
    )


async def allocate_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    await query.answer()

    stat = query.data.removeprefix("alloc_")
    player = db.get_player(user.id)
    if not player or player["stat_points"] <= 0:
        await query.edit_message_text("No stat points left to spend.", reply_markup=NO_KEYBOARD)
        return

    db.update_player(user.id, **{stat: player[stat] + 1, "stat_points": player["stat_points"] - 1})
    updated = db.get_player(user.id)

    if updated["stat_points"] > 0:
        await query.edit_message_text(
            f"Points remaining: {updated['stat_points']}", reply_markup=allocate_keyboard()
        )
    else:
        await query.edit_message_text("All stat points allocated!", reply_markup=NO_KEYBOARD)


# ---------- Leaderboard ----------

async def leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    top = db.get_leaderboard(10)
    if not top:
        await update.message.reply_text("No Hunters have awakened yet.")
        return

    lines = ["🏆 Top Hunters:"]
    for i, row in enumerate(top, start=1):
        lines.append(f"{i}. {row['username']} — Lv.{row['level']} ({get_rank(row['level'])})")
    await update.message.reply_text("\n".join(lines))


def main():
    if not BOT_TOKEN or BOT_TOKEN == "PASTE_YOUR_TOKEN_HERE":
        raise SystemExit(
            "No bot token found. Set the BOT_TOKEN environment variable, "
            "or paste your token into config.py."
        )

    db.init_db()
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("profile", profile))
    app.add_handler(CommandHandler("hunt", hunt))
    app.add_handler(CommandHandler("shop", shop))
    app.add_handler(CommandHandler("inventory", inventory))
    app.add_handler(CommandHandler("allocate", allocate))
    app.add_handler(CommandHandler("leaderboard", leaderboard))

    app.add_handler(CallbackQueryHandler(battle_callback, pattern="^battle_"))
    app.add_handler(CallbackQueryHandler(shop_callback, pattern="^shop_buy_"))
    app.add_handler(CallbackQueryHandler(equip_callback, pattern="^equip_"))
    app.add_handler(CallbackQueryHandler(allocate_callback, pattern="^alloc_"))

    logger.info("Ascendant bot starting...")
    app.run_polling()


if __name__ == "__main__":
    main()
