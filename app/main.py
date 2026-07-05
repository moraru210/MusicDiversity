from collections import defaultdict

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException

from .auth import get_access_token, router as auth_router
from .models import NationalityCount, NationalitySummary
from .musicbrainz import resolve_nationalities
from .spotify import get_recent_artists

load_dotenv()

app = FastAPI(
    title="Spotify Nationality API",
    description="Returns how many different nationalities you have listened to on Spotify in the past month.",
    version="1.0.0",
)

app.include_router(auth_router)


@app.get("/")
def root():
    return {
        "message": "Spotify Nationality API",
        "steps": [
            "1. GET /auth/login  →  authenticate with Spotify",
            "2. GET /nationalities  →  get your nationality breakdown",
        ],
    }


@app.get("/debug/recent")
async def debug_recent():
    token = get_access_token()
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated. Visit GET /auth/login first.")
    artist_names = await get_recent_artists(token)
    return {"artist_count": len(artist_names), "artists": sorted(artist_names)}


@app.get("/nationalities", response_model=NationalitySummary)
async def nationalities():
    token = get_access_token()
    if not token:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated. Visit GET /auth/login first.",
        )

    artist_names = await get_recent_artists(token)
    if not artist_names:
        return NationalitySummary(
            total_unique_nationalities=0,
            total_unique_artists=0,
            nationalities=[],
            unresolved_artists=[],
        )

    resolved, unresolved = await resolve_nationalities(artist_names)

    # Group artists by country
    country_artists: dict[tuple[str, str], list[str]] = defaultdict(list)
    for artist_name, (country_name, country_code) in resolved.items():
        country_artists[(country_name, country_code)].append(artist_name)

    nationality_counts = [
        NationalityCount(
            nationality=country_name,
            country_code=country_code,
            artist_count=len(artists),
            artists=sorted(artists),
        )
        for (country_name, country_code), artists in sorted(
            country_artists.items(), key=lambda x: -len(x[1])
        )
    ]

    return NationalitySummary(
        total_unique_nationalities=len(nationality_counts),
        total_unique_artists=len(artist_names),
        nationalities=nationality_counts,
        unresolved_artists=sorted(unresolved),
    )
