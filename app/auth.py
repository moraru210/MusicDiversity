import base64
import os
import secrets
import urllib.parse

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

router = APIRouter(prefix="/auth", tags=["auth"])

SPOTIFY_AUTH_URL = "https://accounts.spotify.com/authorize"
SPOTIFY_TOKEN_URL = "https://accounts.spotify.com/api/token"
SCOPES = "user-read-recently-played"

# In-memory token store (single-user; swap for a real session store in production)
_token_store: dict[str, str] = {}
_state_store: set[str] = set()


def get_access_token() -> str | None:
    return _token_store.get("access_token")


@router.get("/login")
def login():
    state = secrets.token_urlsafe(16)
    _state_store.add(state)

    params = {
        "response_type": "code",
        "client_id": os.environ["SPOTIFY_CLIENT_ID"],
        "scope": SCOPES,
        "redirect_uri": os.environ["SPOTIFY_REDIRECT_URI"],
        "state": state,
    }
    url = f"{SPOTIFY_AUTH_URL}?{urllib.parse.urlencode(params)}"
    return RedirectResponse(url)


@router.get("/callback")
async def callback(code: str, state: str):
    if state not in _state_store:
        raise HTTPException(status_code=400, detail="Invalid OAuth state")
    _state_store.discard(state)

    client_id = os.environ["SPOTIFY_CLIENT_ID"]
    client_secret = os.environ["SPOTIFY_CLIENT_SECRET"]
    redirect_uri = os.environ["SPOTIFY_REDIRECT_URI"]

    credentials = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            SPOTIFY_TOKEN_URL,
            headers={
                "Authorization": f"Basic {credentials}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
            },
        )
        resp.raise_for_status()
        tokens = resp.json()

    _token_store["access_token"] = tokens["access_token"]
    if "refresh_token" in tokens:
        _token_store["refresh_token"] = tokens["refresh_token"]

    return {"message": "Authenticated. You can now call GET /nationalities", "access_token": tokens["access_token"]}
