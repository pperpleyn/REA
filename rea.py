from dotenv import load_dotenv
import asyncio
import os
import discord
from datetime import datetime, timezone
import aiohttp
from tools.rawg import fetch_game_info

http_session: aiohttp.ClientSession | None = None

loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)

load_dotenv() # load all the variables from the env file

intents = discord.Intents.default()
intents.presences = True
intents.members = True  # needed to cache members

bot = discord.Bot(
    intents=intents,
    max_messages=None,
    member_cache_flags=discord.MemberCacheFlags.from_intents(intents),
    enable_debug_events=True,  # only while debugging
)

def get_playing_game(member: discord.Member) -> str | None:
    if not member or not member.activities:
        return None
    game = next(
        (a for a in member.activities if a.type == discord.ActivityType.playing and a.name),
        None,
    )
    return game.name if game else None

@bot.event
async def on_ready():
    # Checks HTTP Session
    global http_session
    if http_session is None or http_session.closed:
        http_session = aiohttp.ClientSession()

    print(f"{bot.user} is ready and online!")

# ===== ===== ===== ===== =====
# Slash Commands
# ===== ===== ===== ===== =====
@bot.slash_command(name="hello", description="Say hello to the bot")
async def hello(ctx: discord.ApplicationContext):
    await ctx.respond("Hey!")

@bot.slash_command(name="game", description="Look up a game on RAWG")
async def game(ctx: discord.ApplicationContext, name: str):
    await ctx.defer()
    if http_session is None or http_session.closed:
        await ctx.respond("HTTP client is not ready yet.", ephemeral=True)
        return

    info = await fetch_game_info(http_session, name)
    if not info:
        await ctx.respond(f"No RAWG match found for **{name}**.", ephemeral=True)
        return

    genres = ", ".join(info["genres"]) or "Unknown"
    await ctx.respond(
        f"**{info['name']}** ({info['released'] or 'TBA'})\n"
        f"Genres: {genres} | Metacritic: {info['metacritic'] or 'N/A'}\n"
        f"*Data via RAWG*"
    )

# ===== ===== ===== ===== =====
# Events Functions
# ===== ===== ===== ===== =====
# @bot.event
# async def on_socket_raw_receive(msg):
#     if '"t":"PRESENCE_UPDATE"' in msg:
#         print("RAW PRESENCE_UPDATE RECEIVED")

@bot.event
async def on_presence_update(before: discord.Member, after: discord.Member):
    if not after.guild or after.bot:
        return

    game_name = get_playing_game(after)
    if not game_name:
        return

    info = await fetch_game_info(http_session, game_name)
    if not info:
        print(game_name, "is not a game...")
        return

    prev_game = get_playing_game(before) if before else None
    now = datetime.now(timezone.utc).isoformat()

    guild_id = str(after.guild.id)
    user_id = str(after.id)
    print(user_id, game_name)
    # cur = db.cursor()
    # row = cur.execute(
    #     "SELECT started_at FROM recent_games WHERE guild_id=? AND user_id=? AND game_name=?",
    #     (guild_id, user_id, game_name),
    # ).fetchone()

    # if row is None:
    #     cur.execute(
    #         """
    #         INSERT INTO recent_games (guild_id, user_id, game_name, started_at, last_seen_at)
    #         VALUES (?, ?, ?, ?, ?)
    #         """,
    #         (guild_id, user_id, game_name, now, now),
    #     )
    # elif prev_game != game_name:
    #     # Re-entered the game after playing something else/idle
    #     cur.execute(
    #         "UPDATE recent_games SET last_seen_at=? WHERE guild_id=? AND user_id=? AND game_name=?",
    #         (now, guild_id, user_id, game_name),
    #     )
    # else:
    #     cur.execute(
    #         "UPDATE recent_games SET last_seen_at=? WHERE guild_id=? AND user_id=? AND game_name=?",
    #         (now, guild_id, user_id, game_name),
    #     )
    # db.commit()


bot.run(os.getenv('TOKEN')) # run the bot with the token