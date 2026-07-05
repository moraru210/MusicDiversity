# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env  # fill in Spotify credentials
```

## Running the server

```bash
.venv/bin/uvicorn app.main:app --port 8000
```

Do NOT use `--reload` — it restarts the server on every file change, wiping the in-memory token store and forcing re-authentication.

## Authentication flow

The app uses Spotify OAuth and stores tokens **in memory only** (lost on restart). After starting the server:

1. `GET /auth/login` — redirects to Spotify, returns `access_token` in the callback response
2. `GET /debug/recent` — raw artist list from Spotify (no MusicBrainz), use this to verify Spotify connectivity first
3. `GET /nationalities` — full breakdown with MusicBrainz lookups

## Architecture

- `app/auth.py` — Spotify OAuth (login + callback), in-memory token store (`_token_store`)
- `app/spotify.py` — fetches recently-played artists from `GET /v1/me/player/recently-played`; handles 401/403/429 with retries
- `app/musicbrainz.py` — resolves artist names → (country\_name, country\_code) via MusicBrainz at 1 req/sec; runs blocking calls in a thread executor
- `app/main.py` — FastAPI app wiring; `/nationalities` aggregates both sources

## Known issues

- **Spotify rate limiting**: repeated auth attempts during the same session can trigger a multi-hour ban (429 with `retry-after` in the tens of thousands of seconds). If this happens, create a new Spotify app with fresh credentials.
- **MusicBrainz is slow**: `/nationalities` takes ~1 second per unique artist. For large listening histories, expect several minutes.
- The redirect URI registered in the Spotify developer dashboard must be `http://127.0.0.1:8000/auth/callback` (not `localhost`) — Spotify rejects the hostname form in newer dashboard versions.

## Nationality accuracy

MusicBrainz has known accuracy problems — it searches by artist name and takes the top result, which can match the wrong person (e.g. J. Cole returned as British). Wikidata (P27 "country of citizenship" via SPARQL at `https://query.wikidata.org/sparql`) is more accurate for well-known artists and has no API key requirement.

Spotify's artist API has no nationality or country field — only `name`, `genres`, `popularity`, `followers`, and `images`.

## Planned improvements

- **SQLite cache** (`artists_cache.db`): persist `artist_name → (country_name, country_code)` to disk so repeat lookups skip the MusicBrainz/Wikidata call entirely. Survives server restarts.
- **Wikidata backend**: replace or supplement MusicBrainz with Wikidata SPARQL for better accuracy.
