import asyncio

import httpx
from fastapi import HTTPException

SPOTIFY_API_BASE = "https://api.spotify.com/v1"


async def _get(client: httpx.AsyncClient, url: str, **kwargs) -> httpx.Response:
    for attempt in range(3):
        resp = await client.get(url, **kwargs)
        if resp.status_code == 429:
            retry_after = int(resp.headers.get("Retry-After", 5))
            await asyncio.sleep(retry_after)
            continue
        if resp.status_code == 401:
            raise HTTPException(status_code=401, detail="Spotify token expired. Visit /auth/login to re-authenticate.")
        if resp.status_code == 403:
            raise HTTPException(status_code=403, detail="Spotify access denied. Make sure your account is added as a user in the Spotify developer dashboard, then re-authenticate at /auth/login.")
        resp.raise_for_status()
        return resp
    raise HTTPException(status_code=429, detail="Spotify rate limit hit. Please try again in a minute.")


async def get_recent_artists(access_token: str) -> list[str]:
    async with httpx.AsyncClient() as client:
        resp = await _get(
            client,
            f"{SPOTIFY_API_BASE}/me/player/recently-played",
            headers={"Authorization": f"Bearer {access_token}"},
            params={"limit": 10},
        )

    artist_names: set[str] = set()
    for item in resp.json().get("items", []):
        for artist in item.get("track", {}).get("artists", []):
            artist_names.add(artist["name"])

    return list(artist_names)
