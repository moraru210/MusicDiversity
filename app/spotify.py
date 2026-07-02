import time
from datetime import datetime, timedelta, timezone

import httpx

SPOTIFY_API_BASE = "https://api.spotify.com/v1"


async def get_recent_artists(access_token: str) -> list[str]:
    """Return unique artist names listened to in the past 30 days."""
    since = datetime.now(tz=timezone.utc) - timedelta(days=30)
    after_ms = int(since.timestamp() * 1000)

    artist_names: set[str] = set()
    url = f"{SPOTIFY_API_BASE}/me/player/recently-played"
    params = {"limit": 50, "after": after_ms}

    async with httpx.AsyncClient() as client:
        while url:
            resp = await client.get(
                url,
                headers={"Authorization": f"Bearer {access_token}"},
                params=params,
            )
            resp.raise_for_status()
            data = resp.json()

            for item in data.get("items", []):
                track = item.get("track", {})
                for artist in track.get("artists", []):
                    artist_names.add(artist["name"])

            # Spotify recently-played paginates via cursors; next page has no params
            url = data.get("next")
            params = {}

    return list(artist_names)
