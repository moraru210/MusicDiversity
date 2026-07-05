import asyncio
import logging

import musicbrainzngs

logger = logging.getLogger(__name__)

musicbrainzngs.set_useragent(
    "spotify-nationality-api", "1.0", "alexandrucristianmoraru@gmail.com"
)

# MusicBrainz rate limit: 1 req/sec for anonymous access
_MB_DELAY = 1.1


async def get_artist_country(artist_name: str) -> tuple[str, str] | None:
    """
    Return (country_name, country_code) for an artist, or None if not found.
    Runs the blocking MusicBrainz call in a thread so it doesn't block the event loop.
    """

    def _fetch() -> tuple[str, str] | None:
        try:
            result = musicbrainzngs.search_artists(artist=artist_name, limit=1)
            artists = result.get("artist-list", [])
            if not artists:
                return None

            artist = artists[0]
            area = artist.get("area", {})
            country_code = artist.get("country") or area.get("iso-3166-1-code-list", [None])[0]
            country_name = area.get("name") or country_code

            if not country_code:
                return None

            return (country_name, country_code)
        except Exception:
            return None

    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, _fetch)
    # Respect rate limit after each call
    await asyncio.sleep(_MB_DELAY)
    return result


async def resolve_nationalities(
    artist_names: list[str],
) -> tuple[dict[str, tuple[str, str]], list[str]]:
    """
    Resolve a list of artist names to (country_name, country_code).
    Returns:
        resolved: {artist_name: (country_name, country_code)}
        unresolved: artist names with no match
    """
    resolved: dict[str, tuple[str, str]] = {}
    unresolved: list[str] = []

    total = len(artist_names)
    for i, name in enumerate(artist_names, 1):
        logger.info(f"[{i}/{total}] Looking up: {name}")
        result = await get_artist_country(name)
        if result:
            country_name, country_code = result
            logger.info(f"  → {country_name} ({country_code})")
            resolved[name] = result
        else:
            logger.info(f"  → not found")
            unresolved.append(name)

    return resolved, unresolved
