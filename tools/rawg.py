import os
import aiohttp

RAWG_BASE = "https://api.rawg.io/api"


async def fetch_game_info(
    session: aiohttp.ClientSession,
    game_name: str,
    *,
    api_key: str | None = None,
) -> dict | None:
    key = api_key or os.getenv("RAWG_API")
    if not key or not game_name.strip():
        return None

    params = {
        "key": key,
        "search": game_name.strip(),
        "page_size": 1,
    }
    timeout = aiohttp.ClientTimeout(total=10)

    try:
        async with session.get(f"{RAWG_BASE}/games", params=params, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            data = await resp.json()
    except (aiohttp.ClientError, TimeoutError):
        return None

    results = data.get("results") or []
    if not results:
        return None

    top = results[0]
    return {
        "id": top.get("id"),
        "name": top.get("name"),
        "slug": top.get("slug"),
        "released": top.get("released"),
        "rating": top.get("rating"),
        "metacritic": top.get("metacritic"),
        "genres": [g["name"] for g in (top.get("genres") or []) if g.get("name")],
        "background_image": top.get("background_image"),
    }