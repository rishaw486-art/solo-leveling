<b>Ascendant</b> — A Solo Dungeon-Crawler RPG for Telegram
Wake up as a low-level Hunter, fight your way through monsters in the /hunt
dungeon, gain XP and gold, allocate stat points, and gear up as you climb
the ranks from E to S.
<b>Features</b>
Turn-based combat via inline buttons (Attack / Flee)
Leveling with an XP curve, stat points, and E→S hunter ranks
Four stats: STR (damage), AGI (dodge chance), INT (crit chance), VIT (HP & defense)
11 monsters that scale with your level, with rare item drops
Shop and inventory system with equippable weapons and armor
Leaderboard across all players
<b>SQLite persistence</b> — progress is saved between sessions
Setup
Get a bot token. Message @BotFather on
Telegram, send /newbot, and follow the prompts. Copy the token it gives
you (it looks like 123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ).
<b>Install Python 3.10+ if you don't already have it.</b>
<b>Install dependencies:</b>
Code
Set your token — either:
environment variable: export BOT_TOKEN="your_token_here" (macOS/Linux)
or set BOT_TOKEN=your_token_here (Windows), or
paste it directly into config.py in place of PASTE_YOUR_TOKEN_HERE.
Run it:
Code
Open Telegram, find your bot by the username you gave it, and send /start.
Commands
Command
What it does
/start
Register and begin your journey
/hunt
Enter a dungeon and fight a monster
/profile
View your stats, rank, and equipment
/inventory
View and equip your items
/shop
Buy weapons and armor
/allocate
Spend unspent stat points
/leaderboard
See the top 10 Hunters
/help
List all commands
How it works
Each /hunt matches you against a monster scaled to your level. Combat is
resolved one round per button tap: you attack, then the monster counters if
it's still alive. STR increases your damage, VIT raises your max HP and
defense, AGI gives a chance to dodge, and INT gives a chance to land a
critical hit. Win, and you gain XP, gold, and a chance at a rare item drop;
level up enough times and you'll rank up. Lose, and you're sent back to
safety with a small gold penalty — no permanent setbacks, so it's always
worth trying again.
Extending it
This is a complete, working v1. Some natural next steps if you want to keep
building:
Persistent HP with regeneration over time, instead of full HP on every hunt
PvP duels between two players
Daily quests or login bonuses
More monsters, items, and a proper multi-floor dungeon structure
Swap sqlite3 for aiosqlite if you expect heavy concurrent traffic
Deploy with a webhook (e.g. on Railway, Fly.io, or a VPS) instead of
polling, so the bot doesn't need to stay running on your own machine
